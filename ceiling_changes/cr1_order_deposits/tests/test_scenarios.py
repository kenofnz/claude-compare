"""End-to-end scenarios; each crosses at least four modules and checks cents."""

import os
import tempfile
import unittest
from datetime import date

from workshop.catalog import PriceEntry
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.errors import PromoError, QuoteExpiredError, ReturnWindowError
from workshop.inventory import (
    Warehouse,
    adjust_stock,
    expire_reservations,
    fill_backorders,
    transfer_stock,
)
from workshop.invoicing import (
    apply_account_credit,
    invoice_shipment,
    record_payment,
    redeem_loyalty,
)
from workshop.orders import cancel, place_order, release_hold, ship, ship_available
from workshop.quotes import (
    accept_quote,
    convert_quote,
    create_quote,
    quote_totals,
    revise_quote,
    send_quote,
)
from workshop.reports import aged_receivables, sales_by_period, stock_valuation
from workshop.returns import create_return
from workshop.store import Store
from workshop.tax import Region

from .support import (
    PRICES_FROM,
    START,
    add_customer,
    add_promo,
    make_store,
    ship_and_invoice,
    stock,
)


class ScenarioCase(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.inv = self.store.inventory

    def customer(self, customer_id):
        return self.store.customers.get(customer_id)

    def accepted_quote(self, customer_id, items, **options):
        quote = create_quote(self.store, customer_id, items, **options)
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        return quote

    def price_from(self, sku, price, day, list_code="retail", min_qty=1):
        self.store.catalog.add_price(
            list_code,
            PriceEntry(sku=sku, min_qty=min_qty, unit_price=price, valid_from=day),
        )


class QuoteToCashScenarios(ScenarioCase):
    def test_quote_order_partial_ship_invoice_payment_return(self):
        """R19 R22 R26 R50 R52 R67 R68 R70 R74 R75 R79 R80 R82: full cycle."""
        add_promo(self.store, "SAVE10")
        stock(self.store, "GADGET", 3)
        quote = self.accepted_quote("C-SIL", [("GADGET", 3)], promo_codes=["SAVE10"])
        self.assertEqual(quote.current.subtotal, 6666)
        self.store.clock.advance(3)
        order = convert_quote(self.store, quote.id)
        self.assertEqual((order.lines[0].tax, order.shipping_charge, order.total),
                         (1333, 900, 9079))

        first = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual((first.lines[0].taxable, first.lines[0].tax, first.total),
                         (4444, 889, 6053))
        record_payment(self.store, "C-SIL", 6053)
        silver = self.customer("C-SIL")
        self.assertEqual(silver.loyalty_credit, 44)

        second = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((second.lines[0].taxable, second.lines[0].tax, second.total),
                         (2222, 444, 3026))
        self.assertEqual(first.total + second.total, order.total)

        record = create_return(self.store, first.number, {1: 1})
        self.assertEqual(
            (record.lines[0].taxable, record.lines[0].tax, record.fee, record.refund_total),
            (2222, 445, 333, 2334),
        )
        self.assertEqual((silver.account_credit, silver.loyalty_credit), (2334, 22))
        apply_account_credit(self.store, "C-SIL")
        self.assertEqual((second.balance, silver.account_credit), (692, 0))
        self.assertEqual(credit_exposure(self.store, "C-SIL"), 692)
        self.assertEqual(self.inv.on_hand("GADGET", "MAIN"), 1)

    def test_quote_locks_price_while_new_orders_pay_new_price(self):
        """R11 R45 R47 R48 R49 R50 R51 R52: date-effective prices vs quotes."""
        stock(self.store, "WIDGET", 10)
        self.price_from("WIDGET", 1200, date(2024, 3, 10))
        self.store.clock.set(date(2024, 3, 5))
        locked = self.accepted_quote("C-STD", [("WIDGET", 2)], hold_stock=True)
        stale = create_quote(self.store, "C-STD", [("WIDGET", 1)])

        self.store.clock.set(date(2024, 3, 12))
        direct = place_order(self.store, "C-STD", [("WIDGET", 2)])
        from_quote = convert_quote(self.store, locked.id)
        self.assertEqual((direct.lines[0].unit_price, direct.total), (1200, 3480))
        self.assertEqual((from_quote.lines[0].unit_price, from_quote.total), (1000, 3000))
        self.assertEqual(self.inv.reserved_for(from_quote.id), 2)
        invoices = [ship_and_invoice(self.store, o.id, {1: 2}) for o in (direct, from_quote)]
        self.assertEqual([i.total for i in invoices], [3480, 3000])

        self.store.clock.set(date(2024, 4, 5))
        with self.assertRaises(QuoteExpiredError):
            send_quote(self.store, stale.id)
        revise_quote(self.store, stale.id, [("WIDGET", 1)])
        self.assertEqual(stale.current.lines[0].unit_price, 1200)
        self.assertEqual(quote_totals(self.store, stale.id)["total"], 2040)

    def test_exemption_lapses_between_quote_and_conversion(self):
        """R15 R33 R34 R47 R50 R52 R66: tax follows the conversion date."""
        add_customer(self.store, "C-EX", tax_exempt=True,
                     exemption_expiry=date(2024, 3, 10))
        stock(self.store, "WIDGET", 2)
        quote = self.accepted_quote("C-EX", [("WIDGET", 2)])
        self.assertEqual(quote_totals(self.store, quote.id)["total"], 2500)
        self.store.clock.set(date(2024, 3, 10))
        self.assertEqual(quote_totals(self.store, quote.id)["total"], 2500)
        self.store.clock.set(date(2024, 3, 11))
        order = convert_quote(self.store, quote.id)
        self.assertEqual((order.lines[0].tax, order.shipping_tax, order.total),
                         (400, 100, 3000))
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual((invoice.total, invoice.due_on), (3000, date(2024, 4, 10)))

    def test_promo_usage_across_orders_quotes_and_cancellation(self):
        """R20 R45 R50 R51 R59 R52: usage limit, restore on cancel, quote honoured."""
        promo = add_promo(self.store, "LTD", usage_limit=2)
        first = place_order(self.store, "C-STD", [("WIDGET", 1)], ["LTD"])
        self.assertEqual((first.lines[0].net, first.total), (900, 1680))
        quote = self.accepted_quote("C-STD", [("WIDGET", 1)], promo_codes=["LTD"])
        place_order(self.store, "C-STD", [("WIDGET", 1)], ["LTD"])
        self.assertEqual(promo.used, 2)
        with self.assertRaises(PromoError):
            place_order(self.store, "C-STD", [("WIDGET", 1)], ["LTD"])
        cancel(self.store, first.id)
        self.assertEqual(promo.used, 1)
        place_order(self.store, "C-STD", [("WIDGET", 1)], ["LTD"])
        converted = convert_quote(self.store, quote.id)
        self.assertEqual((promo.used, converted.lines[0].promo_discount), (3, 100))
        with self.assertRaises(PromoError):
            create_quote(self.store, "C-STD", [("WIDGET", 1)], ["LTD"])

    def test_quote_revision_frees_held_stock_for_backorder(self):
        """R36 R37 R38 R39 R48 R49 R50 R55: holds, back-orders and revision."""
        stock(self.store, "WIDGET", 5)
        quote = create_quote(self.store, "C-STD", [("WIDGET", 4)], hold_stock=True)
        order = place_order(self.store, "C-SIL", [("WIDGET", 3)])
        self.assertEqual((self.inv.reserved_for(order.id), self.inv.backordered(order.id)),
                         (1, 2))
        revise_quote(self.store, quote.id, [("WIDGET", 2)])
        self.assertEqual((self.inv.reserved_for(order.id), self.inv.backordered(order.id)),
                         (3, 0))
        self.assertEqual(self.inv.reserved_for(quote.id), 2)
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        converted = convert_quote(self.store, quote.id)
        self.assertEqual(self.inv.reserved_for(converted.id), 2)
        self.assertEqual(self.inv.available("WIDGET", "MAIN", self.store.today), 0)
        invoice = ship_and_invoice(self.store, converted.id, {1: 2})
        self.assertEqual(invoice.total, 3000)


class StockScenarios(ScenarioCase):
    def test_expired_hold_changes_what_later_orders_get(self):
        """R36 R38 R39 R44 R49 R55 R40 R52: reservation expiry and allocation."""
        stock(self.store, "WIDGET", 5)
        quote = create_quote(self.store, "C-STD", [("WIDGET", 5)], hold_stock=True)
        self.store.clock.set(date(2024, 3, 5))
        early = place_order(self.store, "C-SIL", [("WIDGET", 3)])
        self.assertEqual(self.inv.backordered(early.id), 3)
        self.store.clock.set(date(2024, 3, 8))
        self.assertEqual(expire_reservations(self.store), [])
        self.assertEqual(self.inv.backordered(early.id), 3)
        self.store.clock.set(date(2024, 3, 9))
        expired = expire_reservations(self.store)
        self.assertEqual([(r.owner, r.qty) for r in expired], [(quote.id, 5)])
        self.assertEqual(self.inv.reserved_for(early.id), 3)
        late = place_order(self.store, "C-GOLD", [("WIDGET", 3)])
        self.assertEqual((self.inv.reserved_for(late.id), self.inv.backordered(late.id)),
                         (2, 1))
        shipment = ship(self.store, early.id, "MAIN", {1: 3})
        self.assertEqual((shipment.cogs, early.total), (1200, 4500))

    def test_split_shipment_from_two_warehouses(self):
        """R12 R37 R40 R58 R60 R67 R68 R88 R89: split, FIFO cost, proration."""
        stock(self.store, "WIDGET", 3, "MAIN", cost=300)
        stock(self.store, "WIDGET", 10, "EAST", cost=450)
        order = place_order(self.store, "C-STD", [("WIDGET", 12)])
        self.assertEqual((order.lines[0].unit_price, order.total), (900, 15120))
        shipments = ship_available(self.store, order.id)
        self.assertEqual([(s.warehouse, s.cogs, s.parcels) for s in shipments],
                         [("MAIN", 900, 1), ("EAST", 4050, 1)])
        invoices = [invoice_shipment(self.store, s.id) for s in shipments]
        self.assertEqual([(i.lines[0].taxable, i.lines[0].tax, i.shipping, i.shipping_tax)
                          for i in invoices],
                         [(2700, 540, 450, 90), (8100, 1620, 1350, 270)])
        self.assertEqual([i.total for i in invoices], [3780, 11340])
        row = sales_by_period(self.store)[0]
        self.assertEqual((row["net_sales"], row["cogs"], row["margin"]), (12600, 4950, 7650))
        self.assertEqual(stock_valuation(self.store)["total"], 450)

    def test_transfer_keeps_fifo_position_and_fills_backorder(self):
        """R37 R39 R40 R43 R55 R57 R88: transfer, back-order fill and COGS."""
        self.inv.add_warehouse(Warehouse(code="DEPOT", priority=9, active=False))
        stock(self.store, "WIDGET", 4, "DEPOT", cost=350)
        self.store.clock.advance(1)
        stock(self.store, "WIDGET", 2, "MAIN", cost=500)
        order = place_order(self.store, "C-STD", [("WIDGET", 5)])
        self.assertEqual((self.inv.reserved_for(order.id), self.inv.backordered(order.id)),
                         (2, 3))
        self.store.clock.advance(1)
        transfer_stock(self.store, "WIDGET", "DEPOT", "MAIN", 4)
        self.assertEqual(self.inv.reserved_for(order.id, warehouse="MAIN"), 5)
        shipment = ship(self.store, order.id, "MAIN", {1: 5})
        self.assertEqual((shipment.cogs, order.status), (1900, "shipped"))
        self.assertEqual(
            stock_valuation(self.store),
            {"rows": [{"sku": "WIDGET", "warehouse": "MAIN", "qty": 1, "value": 500}],
             "total": 500},
        )

    def test_write_off_and_inactive_warehouse_limit_allocation(self):
        """R37 R39 R42 R55 R58 R67 R68: adjustment, inactive warehouse, split."""
        stock(self.store, "WIDGET", 5, "MAIN")
        stock(self.store, "WIDGET", 5, "EAST")
        adjust_stock(self.store, "WIDGET", "MAIN", -3)
        self.inv.warehouse("EAST").active = False
        order = place_order(self.store, "C-STD", [("WIDGET", 4)])
        self.assertEqual((self.inv.reserved_for(order.id), self.inv.backordered(order.id)),
                         (2, 2))
        self.inv.warehouse("EAST").active = True
        self.assertEqual(fill_backorders(self.store), [(order.id, 1, "WIDGET", 2)])
        shipments = ship_available(self.store, order.id)
        self.assertEqual([s.warehouse for s in shipments], ["MAIN", "EAST"])
        invoices = [invoice_shipment(self.store, s.id) for s in shipments]
        self.assertEqual(order.total, 5880)
        self.assertEqual([i.total for i in invoices], [2940, 2940])

    def test_margin_floor_follows_fifo_cost_between_orders(self):
        """R19 R25 R27 R40 R41 R52 R66: lot cost drives the discount allowed."""
        add_promo(self.store, "HALF", value=5000)
        stock(self.store, "WIDGET", 2, cost=300)
        cheap = place_order(self.store, "C-GOLD", [("WIDGET", 2)], ["HALF"])
        line = cheap.lines[0]
        self.assertEqual((line.tier_discount, line.promo_discount, line.net),
                         (200, 540, 1260))
        self.assertEqual(ship_and_invoice(self.store, cheap.id, {1: 2}).total, 2112)
        self.store.clock.advance(1)
        stock(self.store, "WIDGET", 5, cost=900)
        dear = place_order(self.store, "C-GOLD", [("WIDGET", 2)], ["HALF"])
        line = dear.lines[0]
        self.assertEqual((line.tier_discount, line.promo_discount, line.net),
                         (20, 0, 1980))
        invoice = ship_and_invoice(self.store, dear.id, {1: 2})
        self.assertEqual((invoice.lines[0].discount, invoice.total), (20, 2976))
        self.assertEqual(self.store.shipments[invoice.shipment_id].cogs, 1800)


class CreditScenarios(ScenarioCase):
    def test_credit_hold_counts_open_orders_and_unpaid_invoices(self):
        """R16 R17 R53 R54 R55 R69 R71: hold, payment, automatic release."""
        add_customer(self.store, "C-MID", credit_limit=10000)
        stock(self.store, "GADGET", 3)
        first = place_order(self.store, "C-MID", [("GADGET", 2)])
        self.assertEqual(first.total, 7318)
        invoice = ship_and_invoice(self.store, first.id, {1: 2})
        second = place_order(self.store, "C-MID", [("GADGET", 1)])
        self.assertEqual((second.total, second.status), (4199, "on_hold"))
        self.assertEqual(self.inv.reserved_for(second.id), 0)
        record_payment(self.store, "C-MID", 1516)
        self.assertEqual(second.status, "on_hold")
        record_payment(self.store, "C-MID", 1)
        self.assertEqual((invoice.balance, second.status), (5801, "confirmed"))
        self.assertEqual(self.inv.reserved_for(second.id), 1)
        ship_and_invoice(self.store, second.id, {1: 1})
        self.assertEqual(credit_exposure(self.store, "C-MID"), 10000)
        third = place_order(self.store, "C-MID", [("TEA", 5)])
        self.assertEqual(third.status, "on_hold")

    def test_overpayment_becomes_credit_and_pays_next_invoices(self):
        """R16 R69 R70 R71 R72 R87: overpayment, auto-application, aging."""
        stock(self.store, "WIDGET", 5)
        record_payment(self.store, "C-STD", 5000)
        first = place_order(self.store, "C-STD", [("WIDGET", 2)])
        self.assertEqual(credit_exposure(self.store, "C-STD"), -2000)
        invoice = ship_and_invoice(self.store, first.id, {1: 2})
        self.assertEqual((invoice.status, self.customer("C-STD").account_credit),
                         ("paid", 2000))
        second = place_order(self.store, "C-STD", [("WIDGET", 3)])
        invoice = ship_and_invoice(self.store, second.id, {1: 3})
        self.assertEqual((invoice.total, invoice.paid, invoice.balance), (4680, 2000, 2680))
        self.assertEqual(self.customer("C-STD").account_credit, 0)
        self.assertEqual([p.method for p in self.store.payments.values()],
                         ["cash", "account_credit", "account_credit"])
        row = aged_receivables(self.store)[0]
        self.assertEqual((row["customer"], row["current"], row["total"]),
                         ("C-STD", 2680, 2680))

    def test_released_hold_waits_for_stock_then_blocks_next_order(self):
        """R16 R38 R39 R53 R54 R59 R66 R74: override, back-order, further hold."""
        add_customer(self.store, "C-LOW", credit_limit=3000)
        stock(self.store, "WIDGET", 2)
        held = place_order(self.store, "C-LOW", [("WIDGET", 3)])
        self.assertEqual((held.total, held.status), (4680, "on_hold"))
        other = place_order(self.store, "C-SIL", [("WIDGET", 2)])
        self.assertEqual(self.inv.reserved_for(other.id), 2)
        release_hold(self.store, held.id)
        self.assertEqual(self.inv.backordered(held.id), 3)
        stock(self.store, "WIDGET", 3)
        invoice = ship_and_invoice(self.store, held.id, {1: 3})
        self.assertEqual(credit_exposure(self.store, "C-LOW"), 4680)
        blocked = place_order(self.store, "C-LOW", [("WIDGET", 1)])
        self.assertEqual(blocked.status, "on_hold")
        cancel(self.store, blocked.id)
        self.assertEqual(blocked.status, "cancelled")
        record_payment(self.store, "C-LOW", 4680)
        self.assertEqual((invoice.status, self.customer("C-LOW").loyalty_credit),
                         ("paid", 0))

    def test_aging_payments_and_faulty_return_on_old_invoice(self):
        """R71 R73 R77 R79 R81 R87: oldest-first payment, late faulty return."""
        stock(self.store, "WIDGET", 5)
        first = place_order(self.store, "C-STD", [("WIDGET", 2)])
        old = ship_and_invoice(self.store, first.id, {1: 2})
        self.store.clock.set(date(2024, 3, 20))
        second = place_order(self.store, "C-STD", [("WIDGET", 3)])
        new = ship_and_invoice(self.store, second.id, {1: 3})
        self.store.clock.set(date(2024, 5, 5))
        row = aged_receivables(self.store)[0]
        self.assertEqual((row["d31_60"], row["d1_30"], row["total"]), (3000, 4680, 7680))
        record_payment(self.store, "C-STD", 3500)
        self.assertEqual((old.status, new.balance), ("paid", 4180))
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, new.number, {1: 1})
        record = create_return(self.store, new.number, {1: 1}, reason="faulty")
        self.assertEqual(record.refund_total, 1560)
        row = aged_receivables(self.store)[0]
        self.assertEqual((row["d1_30"], row["d31_60"], row["total"]), (2620, 0, 2620))


class TaxScenarios(ScenarioCase):
    def test_stacked_promos_gold_tier_inclusive_document_rounding(self):
        """R19 R22 R24 R25 R26 R32 R34 R63 R69 R74: pricing into inclusive tax."""
        add_customer(self.store, "C-GI", tier="gold", region="INCDOC")
        add_promo(self.store, "P10", stackable=True)
        add_promo(self.store, "F5", kind="fixed", value=500, stackable=True)
        stock(self.store, "WIDGET", 2)
        stock(self.store, "TEA", 1)
        order = place_order(self.store, "C-GI", [("WIDGET", 2), ("TEA", 1)], ["F5", "P10"])
        self.assertEqual([(l.tier_discount, l.promo_discount, l.net) for l in order.lines],
                         [(200, 537, 1263), (80, 215, 504)])
        self.assertEqual([(l.taxable, l.tax) for l in order.lines],
                         [(1053, 210), (480, 24)])
        self.assertEqual((order.shipping_charge, order.shipping_tax, order.total),
                         (750, 150, 2667))
        invoice = ship_and_invoice(self.store, order.id, {1: 2, 2: 1})
        record_payment(self.store, "C-GI", 2667)
        self.assertEqual((invoice.status, self.customer("C-GI").loyalty_credit),
                         ("paid", 31))

    def test_exempt_customer_in_inclusive_region_partial_ship_and_return(self):
        """R33 R34 R52 R67 R68 R79 R81 R82: tax removed, prorated, refunded."""
        add_customer(self.store, "C-EXI", region="INC", tax_exempt=True)
        stock(self.store, "WIDGET", 3)
        order = place_order(self.store, "C-EXI", [("WIDGET", 3)])
        self.assertEqual((order.lines[0].taxable, order.lines[0].tax), (2500, 0))
        self.assertEqual((order.shipping_charge, order.shipping_tax, order.total),
                         (750, 0, 3250))
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual((invoice.lines[0].taxable, invoice.shipping, invoice.total),
                         (1667, 500, 2167))
        record = create_return(self.store, invoice.number, {1: 1}, reason="faulty")
        self.assertEqual((record.lines[0].taxable, record.shipping, record.refund_total),
                         (834, 250, 1084))
        self.assertEqual(invoice.balance, 1083)
        self.assertEqual(self.inv.on_hand("WIDGET"), 1)

    def test_line_and_document_rounding_differ_by_a_cent(self):
        """R30 R31 R34 R52 R67 R68: same basket under two rounding modes."""
        self.store.tax.add(Region(code="LINE825",
                                  rates={"standard": 825, "reduced": 500, "zero": 0}))
        add_customer(self.store, "C-DOC", region="DOC")
        add_customer(self.store, "C-LINE", region="LINE825")
        stock(self.store, "WIDGET", 4)
        basket = [("WIDGET", 1), ("WIDGET", 1)]
        by_document = place_order(self.store, "C-DOC", basket)
        by_line = place_order(self.store, "C-LINE", basket)
        self.assertEqual([l.tax for l in by_document.lines], [83, 82])
        self.assertEqual([l.tax for l in by_line.lines], [83, 83])
        self.assertEqual((by_document.total, by_line.total), (2706, 2707))
        first = ship_and_invoice(self.store, by_document.id, {1: 1})
        second = ship_and_invoice(self.store, by_document.id, {2: 1})
        self.assertEqual((first.shipping_tax, second.shipping_tax), (21, 20))
        self.assertEqual((first.total, second.total), (1354, 1352))

    def test_trade_price_list_variant_breaks_and_tier(self):
        """R12 R13 R18 R19 R30 R52 R61 R62: price lookup through to totals."""
        self.price_from("WIDGET", 850, PRICES_FROM, list_code="trade")
        self.price_from("WIDGET", 700, PRICES_FROM, list_code="trade", min_qty=10)
        add_customer(self.store, "C-TRADE", tier="silver", price_list="trade")
        order = place_order(
            self.store, "C-TRADE", [("WIDGET-RED", 10), ("WIDGET", 9), ("GADGET", 1)]
        )
        self.assertEqual([l.unit_price for l in order.lines], [700, 850, 2599])
        self.assertEqual([l.tier_discount for l in order.lines], [350, 383, 130])
        self.assertEqual([l.net for l in order.lines], [6650, 7267, 2469])
        self.assertEqual([l.tax for l in order.lines], [1330, 1453, 494])
        self.assertEqual((order.shipping_charge, order.shipping_tax, order.total),
                         (1800, 360, 21823))

    def test_gift_cards_reach_free_shipping_but_take_no_discount(self):
        """R19 R23 R25 R63 R65 R52 R80 R82: non-discountable lines end to end."""
        add_promo(self.store, "TEA10", skus=["TEA"])
        stock(self.store, "GIFT", 4)
        stock(self.store, "TEA", 1)
        small = place_order(self.store, "C-STD", [("GIFT", 3), ("TEA", 1)], ["TEA10"])
        self.assertEqual((small.lines[1].net, small.shipping_charge), (719, 500))
        cancel(self.store, small.id)
        order = place_order(self.store, "C-STD", [("GIFT", 4), ("TEA", 1)], ["TEA10"])
        self.assertEqual([(l.promo_discount, l.net, l.tax) for l in order.lines],
                         [(0, 20000, 4000), (80, 719, 36)])
        self.assertEqual((order.shipping_charge, order.total), (0, 24755))
        shipment = ship(self.store, order.id, "MAIN", {1: 4, 2: 1})
        self.assertEqual(shipment.parcels, 1)
        invoice = invoice_shipment(self.store, shipment.id)
        record = create_return(self.store, invoice.number, {1: 1})
        self.assertEqual((record.fee, record.refund_total, record.restock_value),
                         (750, 5250, 2500))


class ReturnScenarios(ScenarioCase):
    def test_partial_shipment_cancel_remainder_then_return(self):
        """R16 R57 R59 R67 R68 R74 R75 R77 R79 R80 R82: return after part ship."""
        stock(self.store, "TEA", 3)
        order = place_order(self.store, "C-GOLD", [("TEA", 5)])
        self.assertEqual((order.lines[0].net, order.lines[0].tax, order.total),
                         (3595, 180, 4375))
        invoice = ship_and_invoice(self.store, order.id, {1: 3})
        self.assertEqual((invoice.lines[0].taxable, invoice.lines[0].tax, invoice.total),
                         (2157, 108, 2625))
        cancel(self.store, order.id)
        self.assertEqual((order.status, credit_exposure(self.store, "C-GOLD")),
                         ("closed", 2625))
        record_payment(self.store, "C-GOLD", 2625)
        gold = self.customer("C-GOLD")
        self.assertEqual(gold.loyalty_credit, 43)
        self.store.clock.advance(40)
        record = create_return(self.store, invoice.number, {1: 2})
        self.assertEqual(
            (record.lines[0].taxable, record.lines[0].tax, record.fee, record.refund_total),
            (1438, 72, 216, 1294),
        )
        self.assertEqual((gold.loyalty_credit, gold.account_credit), (14, 1294))
        self.assertEqual((order.lines[0].qty_returned, order.status), (2, "closed"))
        self.assertEqual([(l.qty, l.unit_cost) for l in self.inv.lots], [(2, 300)])

    def test_returns_across_two_invoices_of_one_order_line(self):
        """R5 R67 R68 R78 R79 R80 R82: refunds add up per invoice line."""
        stock(self.store, "GADGET", 5)
        order = place_order(self.store, "C-SIL", [("GADGET", 5)])
        self.assertEqual((order.lines[0].net, order.lines[0].tax, order.total),
                         (12345, 2469, 16974))
        first = ship_and_invoice(self.store, order.id, {1: 2})
        second = ship_and_invoice(self.store, order.id, {1: 3})
        self.assertEqual((first.total, second.total), (6790, 10184))
        one = create_return(self.store, first.number, {1: 1})
        two = create_return(self.store, first.number, {1: 1})
        self.assertEqual([(r.lines[0].taxable, r.lines[0].tax, r.refund_total)
                          for r in (one, two)],
                         [(2469, 494, 2593), (2469, 494, 2593)])
        three = create_return(self.store, second.number, {1: 2}, condition="damaged")
        self.assertEqual((three.lines[0].taxable, three.lines[0].tax, three.fee,
                          three.refund_total), (4938, 987, 2469, 3456))
        self.assertEqual(order.lines[0].qty_returned, 4)
        self.assertEqual((first.balance, second.balance), (1604, 6728))
        self.assertEqual(self.inv.on_hand("GADGET"), 2)

    def test_return_before_payment_reduces_loyalty_and_sales(self):
        """R69 R73 R74 R79 R80 R82 R89: unpaid return, then payment, report."""
        stock(self.store, "GADGET", 3)
        order = place_order(self.store, "C-SIL", [("GADGET", 3)])
        invoice = ship_and_invoice(self.store, order.id, {1: 3})
        record = create_return(self.store, invoice.number, {1: 1})
        self.assertEqual((record.refund_total, invoice.balance), (2593, 7375))
        record_payment(self.store, "C-SIL", 7375)
        silver = self.customer("C-SIL")
        self.assertEqual((invoice.status, silver.loyalty_credit, silver.account_credit),
                         ("paid", 49, 0))
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 7407, "shipping": 900, "tax": 1167,
              "credits": 2099, "net_sales": 6208, "cogs": 2400, "margin": 3808}],
        )

    def test_loyalty_earned_redeemed_and_clawed_back(self):
        """R74 R75 R76 R79 R80 R73 R14: loyalty through two invoices."""
        stock(self.store, "WIDGET", 4)
        gold = self.customer("C-GOLD")
        first = place_order(self.store, "C-GOLD", [("WIDGET", 2)])
        invoice = ship_and_invoice(self.store, first.id, {1: 2})
        record_payment(self.store, "C-GOLD", invoice.total)
        self.assertEqual(gold.loyalty_credit, 36)
        second = place_order(self.store, "C-GOLD", [("WIDGET", 2)])
        invoice = ship_and_invoice(self.store, second.id, {1: 2})
        redeem_loyalty(self.store, invoice.number, 36)
        self.assertEqual((invoice.balance, gold.loyalty_credit), (2724, 0))
        record_payment(self.store, "C-GOLD", 2724)
        self.assertEqual((invoice.loyalty_earned, gold.loyalty_credit), (35, 35))
        record = create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(record.refund_total, 945)
        self.assertEqual((invoice.loyalty_earned, gold.loyalty_credit, gold.account_credit),
                         (17, 17, 945))

    def test_year_end_numbering_and_period_reporting(self):
        """R66 R67 R68 R73 R80 R82 R89: documents across a year boundary."""
        self.store.clock.set(date(2024, 12, 20))
        stock(self.store, "WIDGET", 3)
        order = place_order(self.store, "C-STD", [("WIDGET", 3)])
        self.store.clock.set(date(2024, 12, 30))
        december = ship_and_invoice(self.store, order.id, {1: 2})
        self.store.clock.set(date(2025, 1, 2))
        january = ship_and_invoice(self.store, order.id, {1: 1})
        self.store.clock.set(date(2025, 1, 10))
        record = create_return(self.store, december.number, {1: 1})
        self.assertEqual((december.number, january.number, record.credit_note_number),
                         ("INV-2024-0001", "INV-2025-0001", "CN-2025-0001"))
        self.assertEqual((december.total, january.total, record.refund_total),
                         (3120, 1560, 1050))
        self.assertEqual(
            sales_by_period(self.store),
            [
                {"period": "2024-12", "merchandise": 2000, "shipping": 600, "tax": 520,
                 "credits": 0, "net_sales": 2600, "cogs": 800, "margin": 1800},
                {"period": "2025-01", "merchandise": 1000, "shipping": 300, "tax": 60,
                 "credits": 850, "net_sales": 450, "cogs": 0, "margin": 450},
            ],
        )


class ShippingScenarios(ScenarioCase):
    def test_heavy_express_order_in_two_parcels(self):
        """R12 R19 R61 R62 R64 R65 R60 R74: express surcharge, parcels, loyalty."""
        stock(self.store, "WIDGET", 45)
        order = place_order(self.store, "C-GOLD", [("WIDGET", 45)],
                            shipping_method="express")
        self.assertEqual((order.lines[0].net, order.lines[0].tax), (36450, 7290))
        self.assertEqual((order.shipping_charge, order.shipping_tax, order.total),
                         (3150, 630, 47520))
        shipment = ship(self.store, order.id, "MAIN", {1: 45})
        self.assertEqual((shipment.parcels, shipment.cogs), (2, 18000))
        invoice = invoice_shipment(self.store, shipment.id)
        record_payment(self.store, "C-GOLD", 47520)
        self.assertEqual((invoice.status, self.customer("C-GOLD").loyalty_credit),
                         ("paid", 729))

    def test_backorder_shipped_in_stages_bills_shipping_once(self):
        """R38 R39 R56 R57 R63 R67 R68 R16: staged fulfilment of one order."""
        stock(self.store, "WIDGET", 4)
        order = place_order(self.store, "C-STD", [("WIDGET", 9), ("BOOK", 1)])
        self.assertEqual((order.total, order.shipping_charge), (13380, 900))
        first = ship_and_invoice(self.store, order.id, {1: 4})
        self.assertEqual(order.status, "partially_shipped")
        self.store.clock.advance(6)
        stock(self.store, "WIDGET", 5)
        stock(self.store, "BOOK", 1)
        second = ship_and_invoice(self.store, order.id, {1: 5, 2: 1})
        self.assertEqual(order.status, "shipped")
        self.assertEqual((first.shipping, first.shipping_tax, first.total),
                         (360, 72, 5232))
        self.assertEqual((second.shipping, second.shipping_tax, second.total),
                         (540, 108, 8148))
        self.assertEqual(credit_exposure(self.store, "C-STD"), 13380)


class PersistenceScenarios(ScenarioCase):
    def run_flow(self, checkpoint):
        """A quote-to-return flow; ``checkpoint`` may swap the store mid-way."""
        store = make_store()
        add_promo(store, "SAVE10")
        stock(store, "GADGET", 3)
        stock(store, "WIDGET", 4, "EAST", cost=380)
        quote = create_quote(store, "C-SIL", [("GADGET", 3)], ["SAVE10"], hold_stock=True)
        send_quote(store, quote.id)
        accept_quote(store, quote.id)
        store = checkpoint(store)
        store.clock.advance(2)
        order = convert_quote(store, quote.id)
        invoice = ship_and_invoice(store, order.id, {1: 2})
        store = checkpoint(store)
        record_payment(store, "C-SIL", 7000)
        create_return(store, invoice.number, {1: 1})
        other = place_order(store, "C-GOLD", [("WIDGET", 6)])
        store = checkpoint(store)
        for shipment in ship_available(store, other.id):
            invoice_shipment(store, shipment.id)
        store.clock.advance(10)
        expire_reservations(store)
        return store

    def test_save_and_load_mid_flow_changes_nothing(self):
        """R50 R67 R70 R72 R79 R83 R85 R86: persistence is transparent."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "store.json")

        def reload(store):
            store.save(path)
            return Store.load(path, Clock(store.today))

        straight = self.run_flow(lambda store: store)
        reloaded = self.run_flow(reload)
        self.assertEqual(reloaded.to_dict(), straight.to_dict())
        reloaded.audit.verify()
        silver = straight.customers.get("C-SIL")
        self.assertEqual((silver.account_credit, silver.loyalty_credit), (3281, 22))
        self.assertEqual(straight.invoices["INV-2024-0001"].total, 6053)
        self.assertEqual(straight.orders["SO-000002"].status, "partially_shipped")


if __name__ == "__main__":
    unittest.main()
