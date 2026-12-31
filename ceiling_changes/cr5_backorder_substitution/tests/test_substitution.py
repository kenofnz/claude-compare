"""Back-order substitution: approval, line split, stock, invoices, reports."""

import json
import os
import tempfile
import unittest
from datetime import date

from workshop.catalog import Product, approve_substitute
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.errors import (
    DuplicateError,
    InsufficientStockError,
    InvalidStateError,
    NotFoundError,
    ValidationError,
)
from workshop.inventory import receive_stock
from workshop.invoicing import record_payment
from workshop.orders import cancel, place_order, ship, ship_available, substitute_backorder
from workshop.reports import stock_valuation, substitution_report
from workshop.returns import create_return
from workshop.store import SCHEMA_VERSION, Store

from .support import START, add_customer, add_promo, make_store, ship_and_invoice, stock

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "store_v2.json")
FIXTURE_DAY = date(2024, 3, 3)
RED = "WIDGET-RED"


def amounts(line):
    return (line.sku, line.qty, line.unit_price, line.gross, line.tier_discount,
            line.promo_discount, line.net, line.taxable, line.tax)


class SubstitutionCase(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.inv = self.store.inventory

    def approve(self, sku="WIDGET", substitute=RED):
        return approve_substitute(self.store, sku, substitute)

    def short_order(self, customer="C-STD", qty=5, in_stock=2, red=3, promo=()):
        """WIDGET order with ``in_stock`` widgets on hand and RED approved."""
        if in_stock:
            stock(self.store, "WIDGET", in_stock)
        if red:
            stock(self.store, RED, red)
        self.approve()
        return place_order(self.store, customer, [("WIDGET", qty)], promo)

    def dump(self):
        return json.dumps(self.store.to_dict(), sort_keys=True)


class ApprovalTests(SubstitutionCase):
    def test_r91_approval_returns_the_substitutes_in_order(self):
        self.assertEqual(self.approve(), [RED])
        self.assertEqual(self.approve("WIDGET", "GADGET"), [RED, "GADGET"])
        self.assertEqual(self.approve(RED, "WIDGET"), ["WIDGET"])
        self.assertEqual(self.approve("GADGET", RED), [RED])

    def test_r91_both_products_must_exist_and_differ(self):
        with self.assertRaises(NotFoundError):
            self.approve("NOPE", RED)
        with self.assertRaises(NotFoundError):
            self.approve("WIDGET", "NOPE")
        with self.assertRaises(ValidationError):
            self.approve("WIDGET", "WIDGET")

    def test_r91_substitute_must_share_the_tax_class(self):
        for substitute in ("TEA", "BOOK"):
            with self.assertRaises(ValidationError):
                self.approve("WIDGET", substitute)
        self.assertEqual(self.approve("WIDGET", "GIFT"), ["GIFT"])

    def test_r91_a_substitute_is_approved_once(self):
        self.approve()
        with self.assertRaises(DuplicateError):
            self.approve()
        self.assertEqual(self.approve("WIDGET", "GADGET"), [RED, "GADGET"])

    def test_r91_approval_works_in_one_direction_only(self):
        stock(self.store, "WIDGET", 5)
        self.approve()
        order = place_order(self.store, "C-STD", [(RED, 2)])
        with self.assertRaises(ValidationError):
            substitute_backorder(self.store, order.id, 1, "WIDGET")
        self.approve(RED, "WIDGET")
        line = substitute_backorder(self.store, order.id, 1, "WIDGET")
        self.assertEqual((line.line_no, line.sku, line.qty), (1, "WIDGET", 2))

    def test_r84_r91_approval_event_and_failed_approvals_change_nothing(self):
        self.approve()
        self.assertEqual(self.store.audit.kinds(ref="WIDGET"), ["substitute.approved"])
        before = self.dump()
        for sku, substitute, error in (("WIDGET", RED, DuplicateError),
                                       ("WIDGET", "TEA", ValidationError),
                                       ("WIDGET", "NOPE", NotFoundError)):
            with self.assertRaises(error):
                self.approve(sku, substitute)
        self.assertEqual(self.dump(), before)
        self.store.audit.verify()


class SplitTests(SubstitutionCase):
    def test_r92_back_ordered_quantity_moves_to_a_new_line(self):
        order = self.short_order()
        self.assertEqual((order.total, self.inv.backordered(order.id, 1)), (7080, 3))
        line = substitute_backorder(self.store, order.id, 1, RED)
        self.assertIs(order.lines[-1], line)
        self.assertEqual((line.line_no, line.tax_class), (2, "standard"))
        self.assertEqual([amounts(each) for each in order.lines],
                         [("WIDGET", 2, 1000, 2000, 0, 0, 2000, 2000, 400),
                          (RED, 3, 1000, 3000, 0, 0, 3000, 3000, 600)])
        self.assertEqual((order.total, order.status), (7080, "confirmed"))

    def test_r92_stock_moves_with_the_line(self):
        order = self.short_order()
        substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual(
            (self.inv.backordered(order.id), self.inv.reserved_for(order.id, 1, "MAIN"),
             self.inv.reserved_for(order.id, 2, "MAIN"),
             self.inv.available(RED, "MAIN", START)), (0, 2, 3, 0))
        self.assertEqual(self.inv.reservations[-1].sku, RED)
        self.assertEqual(self.inv.backorders, [])

    def test_r92_amounts_are_split_by_proration(self):
        add_promo(self.store, "FIVE", kind="fixed", value=500)
        order = self.short_order(qty=3, in_stock=2, red=1, promo=["FIVE"])
        self.assertEqual(amounts(order.lines[0]),
                         ("WIDGET", 3, 1000, 3000, 0, 500, 2500, 2500, 500))
        substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual([amounts(each) for each in order.lines],
                         [("WIDGET", 2, 1000, 2000, 0, 333, 1667, 1667, 333),
                          (RED, 1, 1000, 1000, 0, 167, 833, 833, 167)])
        self.assertEqual(order.total, 4080)

    def test_r92_split_the_other_way_round(self):
        add_promo(self.store, "FIVE", kind="fixed", value=500)
        order = self.short_order(qty=3, in_stock=1, red=2, promo=["FIVE"])
        substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual([amounts(each) for each in order.lines],
                         [("WIDGET", 1, 1000, 1000, 0, 167, 833, 833, 167),
                          (RED, 2, 1000, 2000, 0, 333, 1667, 1667, 333)])

    def test_r92_tier_discount_and_price_follow_the_original_line(self):
        stock(self.store, "GADGET", 1)
        stock(self.store, "WIDGET", 5)
        self.approve("GADGET", "WIDGET")
        order = place_order(self.store, "C-SIL", [("GADGET", 3)])
        line = substitute_backorder(self.store, order.id, 1, "WIDGET")
        self.assertEqual([amounts(each) for each in order.lines],
                         [("GADGET", 1, 2599, 2599, 130, 0, 2469, 2469, 494),
                          ("WIDGET", 2, 2599, 5198, 260, 0, 4938, 4938, 987)])
        self.assertEqual((line.line_no, order.total, order.shipping_charge),
                         (2, 9968, 900))

    def test_r92_new_line_takes_the_next_number_and_other_lines_stay(self):
        stock(self.store, "WIDGET", 1)
        stock(self.store, "TEA", 1)
        stock(self.store, RED, 2)
        self.approve()
        order = place_order(self.store, "C-STD", [("WIDGET", 3), ("TEA", 1)])
        self.assertEqual(order.total, 5519)
        line = substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual([(each.line_no,) + amounts(each) for each in order.lines],
                         [(1, "WIDGET", 1, 1000, 1000, 0, 0, 1000, 1000, 200),
                          (2, "TEA", 1, 799, 799, 0, 0, 799, 799, 40),
                          (3, RED, 2, 1000, 2000, 0, 0, 2000, 2000, 400)])
        self.assertEqual((line.line_no, order.total), (3, 5519))
        ship(self.store, order.id, "MAIN", {1: 1, 2: 1})
        self.assertEqual(order.status, "partially_shipped")
        with self.assertRaises(InsufficientStockError):
            ship(self.store, order.id, "MAIN", {3: 3})
        ship(self.store, order.id, "MAIN", {3: 2})
        self.assertEqual(order.status, "shipped")

    def test_r92_substitute_stock_limits_the_quantity_moved(self):
        order = self.short_order(red=2)
        line = substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual([(each.sku, each.qty, each.taxable) for each in order.lines],
                         [("WIDGET", 3, 3000), (RED, 2, 2000)])
        self.assertEqual((line.qty, self.inv.backordered(order.id, 1),
                          self.inv.reserved_for(order.id, 1)), (2, 1, 2))

    def test_r92_whole_line_changes_sku_in_place(self):
        order = self.short_order(qty=2, in_stock=0, red=2)
        before = amounts(order.lines[0])
        line = substitute_backorder(self.store, order.id, 1, RED)
        self.assertIs(line, order.lines[0])
        self.assertEqual(len(order.lines), 1)
        self.assertEqual(amounts(line), (RED,) + before[1:])
        self.assertEqual((line.line_no, self.inv.backordered(order.id),
                          self.inv.reserved_for(order.id, 1, "MAIN")), (1, 0, 2))

    def test_r92_whole_line_on_back_order_but_only_part_available(self):
        order = self.short_order(qty=2, in_stock=0, red=1)
        line = substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual([(each.line_no, each.sku, each.qty) for each in order.lines],
                         [(1, "WIDGET", 1), (2, RED, 1)])
        self.assertEqual((line.line_no, self.inv.backordered(order.id, 1)), (2, 1))

    def test_r37_r92_substitute_is_allocated_across_warehouses(self):
        stock(self.store, RED, 1)
        stock(self.store, RED, 2, "EAST")
        order = self.short_order(red=0)
        substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual((self.inv.reserved_for(order.id, 2, "MAIN"),
                          self.inv.reserved_for(order.id, 2, "EAST")), (1, 2))

    def test_r37_r92_one_warehouse_with_everything_supplies_it(self):
        stock(self.store, RED, 1)
        stock(self.store, RED, 3, "EAST")
        order = self.short_order(red=0)
        substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual((self.inv.reserved_for(order.id, 2, "MAIN"),
                          self.inv.reserved_for(order.id, 2, "EAST")), (0, 3))

    def test_r36_r92_only_free_stock_in_active_warehouses_counts(self):
        stock(self.store, RED, 3)
        stock(self.store, RED, 4, "EAST")
        self.inv.warehouse("EAST").active = False
        place_order(self.store, "C-SIL", [(RED, 2)])
        order = self.short_order(red=0)
        line = substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual((line.qty, self.inv.backordered(order.id, 1)), (1, 2))
        with self.assertRaises(InsufficientStockError):
            substitute_backorder(self.store, order.id, 1, RED)

    def test_r92_a_line_can_be_substituted_twice(self):
        stock(self.store, "GADGET", 2)
        order = self.short_order(red=1)
        self.approve("WIDGET", "GADGET")
        substitute_backorder(self.store, order.id, 1, RED)
        line = substitute_backorder(self.store, order.id, 1, "GADGET")
        self.assertEqual([amounts(each) for each in order.lines],
                         [("WIDGET", 2, 1000, 2000, 0, 0, 2000, 2000, 400),
                          (RED, 1, 1000, 1000, 0, 0, 1000, 1000, 200),
                          ("GADGET", 2, 1000, 2000, 0, 0, 2000, 2000, 400)])
        self.assertEqual((line.line_no, order.total, self.inv.backordered(order.id)),
                         (3, 7080, 0))

    def test_r39_r92_what_stays_on_back_order_still_fills(self):
        order = self.short_order(red=2)
        substitute_backorder(self.store, order.id, 1, RED)
        receive_stock(self.store, "WIDGET", "EAST", 4)
        self.assertEqual((self.inv.backordered(order.id),
                          self.inv.reserved_for(order.id, 1, "EAST")), (0, 1))

    def test_r84_r92_event(self):
        order = self.short_order()
        substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual(self.store.audit.kinds(ref=order.id),
                         ["order.placed", "order.substituted"])
        self.store.audit.verify()


class RefusalTests(SubstitutionCase):
    def refused(self, error, order_id, line_no=1, substitute=RED):
        before = self.dump()
        with self.assertRaises(error):
            substitute_backorder(self.store, order_id, line_no, substitute)
        self.assertEqual(self.dump(), before)

    def test_r92_substitute_must_be_approved_for_the_line(self):
        stock(self.store, "GADGET", 5)
        order = self.short_order()
        self.refused(ValidationError, order.id, substitute="GADGET")
        self.approve("GADGET", "WIDGET")
        self.refused(ValidationError, order.id, substitute="GADGET")

    def test_r92_line_needs_a_back_order(self):
        order = self.short_order(qty=2)
        self.refused(ValidationError, order.id)
        other = place_order(self.store, "C-STD", [("WIDGET", 4)])
        line = substitute_backorder(self.store, other.id, 1, RED)
        self.refused(ValidationError, other.id, line_no=line.line_no)

    def test_r92_no_free_substitute_stock(self):
        order = self.short_order(red=0)
        self.refused(InsufficientStockError, order.id)

    def test_r92_unknown_order_or_line(self):
        order = self.short_order()
        self.refused(NotFoundError, "SO-000099")
        self.refused(NotFoundError, order.id, line_no=7)

    def test_r92_only_confirmed_or_partially_shipped_orders(self):
        add_customer(self.store, "C-LOW", credit_limit=1000)
        self.approve()
        stock(self.store, RED, 9)
        held = place_order(self.store, "C-LOW", [("WIDGET", 5)])
        self.assertEqual(held.status, "on_hold")
        self.refused(InvalidStateError, held.id)
        cancelled = place_order(self.store, "C-STD", [("WIDGET", 2)])
        cancel(self.store, cancelled.id)
        self.refused(InvalidStateError, cancelled.id)

    def test_r92_partially_shipped_order_can_be_substituted(self):
        order = self.short_order()
        ship(self.store, order.id, "MAIN", {1: 2})
        self.assertEqual(order.status, "partially_shipped")
        line = substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual((line.qty, order.lines[0].qty, order.lines[0].qty_shipped,
                          order.status), (3, 2, 2, "partially_shipped"))

    def test_r27_r92_margin_floor_refuses_a_costly_substitute(self):
        stock(self.store, "WIDGET", 2)
        stock(self.store, "GADGET", 4)
        self.approve("WIDGET", "GADGET")
        gold = place_order(self.store, "C-GOLD", [("WIDGET", 3)])
        self.refused(ValidationError, gold.id, substitute="GADGET")
        standard = place_order(self.store, "C-STD", [("WIDGET", 3)])
        line = substitute_backorder(self.store, standard.id, 1, "GADGET")
        self.assertEqual((line.qty, line.net), (3, 3000))

    def test_r27_r92_margin_floor_uses_the_substitute_lot_cost(self):
        stock(self.store, "WIDGET", 1)
        stock(self.store, RED, 4, cost=850)
        self.approve()
        gold = place_order(self.store, "C-GOLD", [("WIDGET", 3)])
        silver = place_order(self.store, "C-SIL", [("WIDGET", 3)])
        self.assertEqual((self.inv.backordered(gold.id), self.inv.backordered(silver.id)),
                         (2, 3))
        self.refused(ValidationError, gold.id)
        line = substitute_backorder(self.store, silver.id, 1, RED)
        self.assertIs(line, silver.lines[0])
        self.assertEqual((line.qty, line.net, line.tier_discount), (3, 2850, 150))

    def test_r27_r92_a_net_exactly_at_the_floor_is_allowed(self):
        stock(self.store, "WIDGET", 1)
        stock(self.store, RED, 2, cost=818)
        stock(self.store, RED, 2, cost=819)
        self.approve()
        first = place_order(self.store, "C-GOLD", [("WIDGET", 3)])
        second = place_order(self.store, "C-GOLD", [("WIDGET", 2)])
        self.assertEqual((self.inv.backordered(first.id), self.inv.backordered(second.id)),
                         (2, 2))
        self.assertEqual(substitute_backorder(self.store, first.id, 1, RED).net, 1800)
        ship(self.store, first.id, "MAIN", {2: 2})
        self.refused(ValidationError, second.id)

    def test_r41_r92_cost_estimate_ignores_reservations(self):
        stock(self.store, RED, 1, cost=400)
        stock(self.store, RED, 2, cost=900)
        place_order(self.store, "C-STD", [(RED, 1)])
        stock(self.store, "WIDGET", 1)
        self.approve()
        gold = place_order(self.store, "C-GOLD", [("WIDGET", 3)])
        line = substitute_backorder(self.store, gold.id, 1, RED)
        self.assertEqual((line.qty, line.net), (2, 1800))


class FulfilmentTests(SubstitutionCase):
    def test_r40_r58_both_lines_ship_with_their_own_cost(self):
        stock(self.store, RED, 3, cost=420)
        order = self.short_order(red=0)
        substitute_backorder(self.store, order.id, 1, RED)
        shipments = ship_available(self.store, order.id)
        self.assertEqual(
            [[(line.line_no, line.qty, line.cogs) for line in shipment.lines]
             for shipment in shipments], [[(1, 2, 800), (2, 3, 1260)]])
        self.assertEqual((order.status, self.inv.on_hand("WIDGET"), self.inv.on_hand(RED)),
                         ("shipped", 0, 0))

    def test_r61_r65_charge_is_kept_but_parcels_use_what_is_shipped(self):
        stock(self.store, "WIDGET", 2)
        self.approve("GADGET", "WIDGET")
        order = place_order(self.store, "C-STD", [("GADGET", 2)])
        self.assertEqual((order.shipping_charge, order.total), (900, 7318))
        self.store.config.max_parcel_grams = 1100
        line = substitute_backorder(self.store, order.id, 1, "WIDGET")
        self.assertEqual((line.sku, line.unit_price, order.shipping_charge, order.total),
                         ("WIDGET", 2599, 900, 7318))
        self.assertEqual(ship(self.store, order.id, "MAIN", {1: 2}).parcels, 1)

    def test_r59_cancelling_releases_the_substitute_stock(self):
        order = self.short_order()
        substitute_backorder(self.store, order.id, 1, RED)
        cancel(self.store, order.id)
        self.assertEqual([(line.qty_cancelled, line.qty) for line in order.lines],
                         [(2, 2), (3, 3)])
        self.assertEqual((self.inv.available(RED, "MAIN", START),
                          self.inv.available("WIDGET", "MAIN", START)), (3, 2))


class InvoiceTests(SubstitutionCase):
    def setUp(self):
        super().setUp()
        add_promo(self.store, "FIVE", kind="fixed", value=500)

    def figures(self, invoice):
        return [(line.sku, line.qty, line.gross, line.discount, line.taxable, line.tax)
                for line in invoice.lines] + [invoice.shipping, invoice.shipping_tax,
                                              invoice.total]

    def test_r67_invoices_before_and_after_a_split_add_up_exactly(self):
        order = self.short_order(qty=3, in_stock=2, red=1, promo=["FIVE"])
        first = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual(self.figures(first),
                         [("WIDGET", 1, 1000, 167, 833, 167), 300, 60, 1360])
        substitute_backorder(self.store, order.id, 1, RED)
        second = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual(self.figures(second),
                         [("WIDGET", 1, 1000, 166, 834, 166), 300, 60, 1360])
        third = ship_and_invoice(self.store, order.id, {2: 1})
        self.assertEqual(self.figures(third),
                         [(RED, 1, 1000, 167, 833, 167), 300, 60, 1360])
        self.assertEqual(first.total + second.total + third.total, order.total)
        self.assertEqual(order.status, "shipped")

    def test_r16_exposure_is_unchanged_by_substitution_and_invoicing(self):
        order = self.short_order(qty=3, in_stock=2, red=1, promo=["FIVE"])
        seen = [credit_exposure(self.store, "C-STD")]
        ship_and_invoice(self.store, order.id, {1: 1})
        seen.append(credit_exposure(self.store, "C-STD"))
        substitute_backorder(self.store, order.id, 1, RED)
        seen.append(credit_exposure(self.store, "C-STD"))
        ship_and_invoice(self.store, order.id, {1: 1})
        seen.append(credit_exposure(self.store, "C-STD"))
        ship(self.store, order.id, "MAIN", {2: 1})
        seen.append(credit_exposure(self.store, "C-STD"))
        self.assertEqual(seen, [4080] * 5)

    def test_r67_split_before_any_invoice(self):
        order = self.short_order(qty=3, in_stock=2, red=1, promo=["FIVE"])
        substitute_backorder(self.store, order.id, 1, RED)
        first = ship_and_invoice(self.store, order.id, {1: 1})
        second = ship_and_invoice(self.store, order.id, {1: 1, 2: 1})
        self.assertEqual(self.figures(first),
                         [("WIDGET", 1, 1000, 167, 834, 167), 300, 60, 1361])
        self.assertEqual(self.figures(second),
                         [("WIDGET", 1, 1000, 166, 833, 166),
                          (RED, 1, 1000, 167, 833, 167), 600, 120, 2719])
        self.assertEqual(first.total + second.total, 4080)

    def test_r16_r59_exposure_after_closing_a_split_order(self):
        order = self.short_order(qty=3, in_stock=2, red=1, promo=["FIVE"])
        ship_and_invoice(self.store, order.id, {1: 1})
        substitute_backorder(self.store, order.id, 1, RED)
        ship(self.store, order.id, "MAIN", {2: 1})
        cancel(self.store, order.id)
        self.assertEqual((order.status, credit_exposure(self.store, "C-STD")),
                         ("closed", 2720))

    def test_r74_loyalty_is_earned_on_both_lines(self):
        stock(self.store, "WIDGET", 1)
        stock(self.store, RED, 2)
        self.approve()
        order = place_order(self.store, "C-GOLD", [("WIDGET", 3)])
        substitute_backorder(self.store, order.id, 1, RED)
        invoice = ship_and_invoice(self.store, order.id, {1: 1, 2: 2})
        self.assertEqual(invoice.total, 4320)
        record_payment(self.store, "C-GOLD", 4320)
        self.assertEqual(self.store.customers.get("C-GOLD").loyalty_credit, 54)

    def test_r79_r82_return_of_a_substitute_restocks_the_substitute(self):
        stock(self.store, RED, 3, cost=420)
        order = self.short_order(red=0)
        substitute_backorder(self.store, order.id, 1, RED)
        invoice = ship_and_invoice(self.store, order.id, {1: 2, 2: 3})
        self.assertEqual(invoice.total, 7080)
        record = create_return(self.store, invoice.number, {2: 1})
        self.assertEqual((record.lines[0].sku, record.lines[0].taxable, record.fee,
                          record.refund_total, record.restock_value),
                         (RED, 1000, 150, 1050, 420))
        self.assertEqual((self.inv.on_hand(RED), self.inv.on_hand("WIDGET"),
                          order.lines[1].qty_returned), (1, 0, 1))
        self.assertEqual(stock_valuation(self.store)["total"], 420)


class ReportTests(SubstitutionCase):
    def row(self, order, line_no, ordered_sku, sku, qty, net, qty_shipped=0, cogs=0):
        return {"order": order, "line_no": line_no, "ordered_sku": ordered_sku,
                "sku": sku, "qty": qty, "net": net, "qty_shipped": qty_shipped,
                "cogs": cogs}

    def test_r93_no_substitutions_no_rows(self):
        self.short_order()
        self.assertEqual(substitution_report(self.store), [])

    def test_r93_row_follows_the_line_through_shipping(self):
        stock(self.store, RED, 3, cost=420)
        order = self.short_order(red=0)
        substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual(substitution_report(self.store),
                         [self.row(order.id, 2, "WIDGET", RED, 3, 3000)])
        ship(self.store, order.id, "MAIN", {1: 2, 2: 2})
        self.assertEqual(substitution_report(self.store),
                         [self.row(order.id, 2, "WIDGET", RED, 3, 3000, 2, 840)])
        ship(self.store, order.id, "MAIN", {2: 1})
        self.assertEqual(substitution_report(self.store),
                         [self.row(order.id, 2, "WIDGET", RED, 3, 3000, 3, 1260)])

    def test_r93_rows_by_order_then_line_including_lines_replaced_in_place(self):
        stock(self.store, "GADGET", 2)
        first = self.short_order(red=1)
        self.approve("WIDGET", "GADGET")
        second = place_order(self.store, "C-STD", [("WIDGET", 1)])
        substitute_backorder(self.store, second.id, 1, "GADGET")
        substitute_backorder(self.store, first.id, 1, RED)
        substitute_backorder(self.store, first.id, 1, "GADGET")
        self.assertEqual(
            substitution_report(self.store),
            [self.row(first.id, 2, "WIDGET", RED, 1, 1000),
             self.row(first.id, 3, "WIDGET", "GADGET", 1, 1000),
             self.row(second.id, 1, "WIDGET", "GADGET", 1, 1000)],
        )


class PersistenceTests(SubstitutionCase):
    def setUp(self):
        super().setUp()
        add_promo(self.store, "FIVE", kind="fixed", value=500)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "store.json")

    def busy(self):
        order = self.short_order(qty=3, in_stock=2, red=1, promo=["FIVE"])
        ship_and_invoice(self.store, order.id, {1: 1})
        substitute_backorder(self.store, order.id, 1, RED)
        return order

    def test_r85_substitutions_survive_a_round_trip(self):
        order = self.busy()
        self.store.save(self.path)
        loaded = Store.load(self.path, Clock(self.store.today))
        self.assertEqual(loaded.to_dict(), self.store.to_dict())
        self.assertEqual(substitution_report(loaded), substitution_report(self.store))
        self.assertEqual([amounts(line) for line in loaded.order(order.id).lines],
                         [amounts(line) for line in order.lines])
        with self.assertRaises(DuplicateError):
            approve_substitute(loaded, "WIDGET", RED)
        self.assertEqual(approve_substitute(loaded, "WIDGET", "GADGET"), [RED, "GADGET"])

    def test_r85_loaded_store_carries_on_like_the_original(self):
        order = self.busy()
        self.store.save(self.path)
        loaded = Store.load(self.path, Clock(self.store.today))
        for each in (self.store, loaded):
            invoice = ship_and_invoice(each, order.id, {1: 1, 2: 1})
            self.assertEqual(([(line.taxable, line.tax) for line in invoice.lines],
                              invoice.total), ([(834, 166), (833, 167)], 2720))
            self.assertEqual(credit_exposure(each, "C-STD"), 4080)
        self.assertEqual(loaded.to_dict(), self.store.to_dict())

    def test_r85_saving_twice_is_byte_identical(self):
        self.busy()
        self.store.save(self.path)
        with open(self.path, encoding="utf-8") as handle:
            first = handle.read()
        Store.load(self.path, Clock(self.store.today)).save(self.path)
        with open(self.path, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), first)
        self.assertEqual(json.loads(first)["schema_version"], 3)


class Version2FileTests(unittest.TestCase):
    """A file saved by the previous version: see fixtures/store_v2.json.

    Saved on 2024-03-03. SO-000002 (C-GOLD, total 5455): line 1 TEA x 5 at
    799 (tier discount 400, net 3595, tax 180) with 2 reserved in EAST and
    3 back-ordered, line 2 WIDGET x 1. SO-000003 (C-STD, GADGET x 3, total
    10436): one unit invoiced for 3479, two reserved in MAIN. SO-000005
    (C-SIL, GADGET x 3 at 2599, tier discount 390, promo discount 300, net
    7107, tax 1421, total 9608): one unit invoiced as INV-2024-0003 (discount
    230, taxable 2369, tax 474, total 3203, balance 2205), two units
    back-ordered. WIDGET has 17 units free in MAIN in lots costing 390.
    """

    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(FIXTURE_DAY))

    def test_r86_version_2_file_loads_as_version_3(self):
        with open(FIXTURE, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["schema_version"], 2)
        self.assertEqual(SCHEMA_VERSION, 3)
        self.assertEqual(self.store.to_dict()["schema_version"], 3)
        self.assertEqual(substitution_report(self.store), [])
        self.assertEqual([credit_exposure(self.store, customer)
                          for customer in ("C-STD", "C-GOLD")], [10436, 5455])
        self.store.audit.verify()

    def test_r86_migrated_products_have_no_substitutes(self):
        with self.assertRaises(ValidationError):
            substitute_backorder(self.store, "SO-000002", 1, "WIDGET")
        self.assertEqual(approve_substitute(self.store, "WIDGET", "GADGET"), ["GADGET"])

    def test_r67_r86_partly_invoiced_migrated_order_bills_the_rest_as_before(self):
        second = ship_and_invoice(self.store, "SO-000003", {1: 1})
        self.assertEqual((second.lines[0].taxable, second.lines[0].tax, second.total),
                         (2599, 519, 3478))
        self.assertEqual(credit_exposure(self.store, "C-STD"), 10436)
        third = ship_and_invoice(self.store, "SO-000003", {1: 1})
        self.assertEqual((third.total, credit_exposure(self.store, "C-STD")),
                         (3479, 10436))

    def test_r67_r86_discounted_migrated_line_bills_the_rest_as_before(self):
        self.assertEqual(credit_exposure(self.store, "C-SIL"), 8610)
        receive_stock(self.store, "GADGET", "MAIN", 2)
        invoice = ship_and_invoice(self.store, "SO-000005", {1: 2})
        line = invoice.lines[0]
        self.assertEqual((line.discount, line.taxable, line.tax, invoice.total),
                         (460, 4738, 947, 6405))
        self.assertEqual(credit_exposure(self.store, "C-SIL"), 8610)

    def test_r86_r92_substitution_on_a_partly_invoiced_migrated_line(self):
        approve_substitute(self.store, "GADGET", "WIDGET")
        line = substitute_backorder(self.store, "SO-000005", 1, "WIDGET")
        order = self.store.order("SO-000005")
        self.assertEqual([amounts(each) for each in order.lines],
                         [("GADGET", 1, 2599, 2599, 130, 100, 2369, 2369, 474),
                          ("WIDGET", 2, 2599, 5198, 260, 200, 4738, 4738, 947)])
        self.assertEqual((order.total, credit_exposure(self.store, "C-SIL")),
                         (9608, 8610))
        invoice = ship_and_invoice(self.store, "SO-000005", {line.line_no: 2})
        self.assertEqual((invoice.lines[0].discount, invoice.total, order.status),
                         (460, 6405, "shipped"))
        self.assertEqual(credit_exposure(self.store, "C-SIL"), 8610)
        self.assertEqual(substitution_report(self.store),
                         [{"order": "SO-000005", "line_no": 2, "ordered_sku": "GADGET",
                           "sku": "WIDGET", "qty": 2, "net": 4738, "qty_shipped": 2,
                           "cogs": 780}])

    def test_r86_r92_substitution_on_a_migrated_back_order(self):
        self.store.catalog.add_product(
            Product(sku="TEA-GREEN", name="Green tea", tax_class="reduced",
                    weight_grams=100, volume_cm3=400, standard_cost=300))
        receive_stock(self.store, "TEA-GREEN", "MAIN", 3)
        approve_substitute(self.store, "TEA", "TEA-GREEN")
        line = substitute_backorder(self.store, "SO-000002", 1, "TEA-GREEN")
        order = self.store.order("SO-000002")
        self.assertEqual(amounts(line),
                         ("TEA-GREEN", 3, 799, 2397, 240, 0, 2157, 2157, 108))
        self.assertEqual((line.line_no, amounts(order.lines[0])),
                         (3, ("TEA", 2, 799, 1598, 160, 0, 1438, 1438, 72)))
        self.assertEqual((order.total, credit_exposure(self.store, "C-GOLD")),
                         (5455, 5455))
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "store.json")
        self.store.save(path)
        loaded = Store.load(path, Clock(FIXTURE_DAY))
        self.assertEqual(loaded.to_dict(), self.store.to_dict())
        self.assertEqual(loaded.inventory.reserved_for("SO-000002", 3, "MAIN"), 3)


if __name__ == "__main__":
    unittest.main()
