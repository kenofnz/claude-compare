import unittest
from datetime import date

from workshop.catalog import PriceEntry, Product
from workshop.errors import (
    InsufficientStockError,
    InvalidStateError,
    NotFoundError,
    PromoError,
    ShippingError,
    ValidationError,
)
from workshop.invoicing import record_payment
from workshop.orders import (
    cancel,
    place_order,
    release_hold,
    review_hold,
    review_holds,
    ship,
    ship_available,
)

from .support import (
    START,
    add_customer,
    add_promo,
    make_store,
    ship_and_invoice,
    stock,
)


class OrderCase(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.inv = self.store.inventory


class PlacementTests(OrderCase):
    def test_r51_ids_dates_and_status(self):
        first = place_order(self.store, "C-STD", [("WIDGET", 2)])
        self.store.clock.advance(1)
        second = place_order(self.store, "C-SIL", [("TEA", 1)])
        self.assertEqual((first.id, second.id), ("SO-000001", "SO-000002"))
        self.assertEqual((first.placed_on, second.placed_on),
                         (START, date(2024, 3, 2)))
        self.assertEqual(first.status, "confirmed")
        self.assertEqual(list(self.store.orders), ["SO-000001", "SO-000002"])

    def test_r51_priced_at_todays_prices(self):
        self.store.catalog.add_price(
            "retail",
            PriceEntry(sku="WIDGET", min_qty=1, unit_price=1200,
                       valid_from=date(2024, 3, 10)),
        )
        self.assertEqual(
            place_order(self.store, "C-STD", [("WIDGET", 1)]).lines[0].unit_price, 1000
        )
        self.store.clock.set(date(2024, 3, 10))
        self.assertEqual(
            place_order(self.store, "C-STD", [("WIDGET", 1)]).lines[0].unit_price, 1200
        )

    def test_r51_promo_usage_is_counted(self):
        promo = add_promo(self.store, "ONCE", usage_limit=1)
        place_order(self.store, "C-STD", [("WIDGET", 1)], ["ONCE"])
        self.assertEqual(promo.used, 1)
        with self.assertRaises(PromoError):
            place_order(self.store, "C-STD", [("WIDGET", 1)], ["ONCE"])
        self.assertEqual(len(self.store.orders), 1)

    def test_r51_failed_placement_changes_nothing(self):
        with self.assertRaises(NotFoundError):
            place_order(self.store, "C-NONE", [("WIDGET", 1)])
        with self.assertRaises(ValidationError):
            place_order(self.store, "C-STD", [("WIDGET", 1)], shipping_method="drone")
        with self.assertRaises(ValidationError):
            place_order(self.store, "C-STD", [])
        self.assertEqual(self.store.orders, {})
        self.assertEqual(len(self.store.audit), 0)

    def test_r52_totals_in_exclusive_region(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 2), ("TEA", 1), ("BOOK", 1)])
        self.assertEqual([(line.taxable, line.tax) for line in order.lines],
                         [(2000, 400), (799, 40), (1500, 0)])
        self.assertEqual((order.shipping_charge, order.shipping_tax), (900, 180))
        self.assertEqual(order.total, 5819)
        self.assertEqual(order.lines[0].total, 2400)

    def test_r52_totals_in_inclusive_region(self):
        add_customer(self.store, "C-INC", region="INC")
        order = place_order(self.store, "C-INC", [("WIDGET", 1)])
        self.assertEqual((order.lines[0].net, order.lines[0].taxable, order.lines[0].tax),
                         (1000, 833, 167))
        self.assertEqual((order.shipping_charge, order.shipping_tax), (417, 83))
        self.assertEqual(order.total, 1500)

    def test_r31_r52_document_rounding_region(self):
        add_customer(self.store, "C-DOC", region="DOC")
        order = place_order(self.store, "C-DOC", [("WIDGET", 1), ("WIDGET", 1)])
        self.assertEqual([line.tax for line in order.lines], [83, 82])
        self.assertEqual((order.shipping_charge, order.shipping_tax), (500, 41))
        add_customer(self.store, "C-DOC2", region="DOC", tier="silver")
        order = place_order(self.store, "C-DOC2", [("TEA", 1), ("TEA", 1), ("WIDGET", 1)])
        self.assertEqual([line.net for line in order.lines], [759, 759, 950])
        self.assertEqual([line.tax for line in order.lines], [38, 38, 78])

    def test_r15_r52_exemption_checked_on_order_date(self):
        add_customer(self.store, "C-EX", tax_exempt=True, exemption_expiry=START)
        exempt = place_order(self.store, "C-EX", [("WIDGET", 2)])
        self.assertEqual((exempt.lines[0].tax, exempt.shipping_tax, exempt.total),
                         (0, 0, 2500))
        self.store.clock.advance(1)
        taxed = place_order(self.store, "C-EX", [("WIDGET", 2)])
        self.assertEqual((taxed.lines[0].tax, taxed.shipping_tax, taxed.total),
                         (400, 100, 3000))

    def test_r33_r52_exempt_customer_in_inclusive_region(self):
        add_customer(self.store, "C-EXI", region="INC", tax_exempt=True)
        order = place_order(self.store, "C-EXI", [("WIDGET", 1)])
        self.assertEqual((order.lines[0].taxable, order.lines[0].tax), (833, 0))
        self.assertEqual((order.shipping_charge, order.shipping_tax), (417, 0))
        self.assertEqual(order.total, 1250)

    def test_r52_r63_free_shipping_uses_net_after_discounts(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 22)])
        self.assertEqual((order.lines[0].net, order.shipping_charge), (19800, 1800))
        order = place_order(self.store, "C-STD", [("WIDGET", 23)])
        self.assertEqual((order.lines[0].net, order.shipping_charge), (20700, 0))
        gold = place_order(self.store, "C-GOLD", [("WIDGET", 12)])
        self.assertEqual(gold.lines[0].net, 9720)
        self.assertEqual(gold.shipping_charge, 1800)
        gold = place_order(self.store, "C-GOLD", [("WIDGET", 13)])
        self.assertEqual(gold.lines[0].net, 10530)
        self.assertEqual(gold.shipping_charge, 0)

    def test_r52_r64_express_order(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 2)],
                            shipping_method="express")
        self.assertEqual((order.shipping_charge, order.shipping_tax), (750, 150))
        self.assertEqual(order.total, 3300)

    def test_r52_r61_volumetric_weight_drives_charge(self):
        self.store.catalog.add_product(
            Product(sku="PILLOW", name="Pillow", weight_grams=400, volume_cm3=30000,
                    standard_cost=300)
        )
        self.store.catalog.add_price(
            "retail",
            PriceEntry(sku="PILLOW", min_qty=1, unit_price=1500, valid_from=START),
        )
        order = place_order(self.store, "C-STD", [("PILLOW", 1)])
        self.assertEqual(order.shipping_charge, 1800)


class CreditHoldTests(OrderCase):
    def setUp(self):
        super().setUp()
        stock(self.store, "WIDGET", 20)

    def test_r17_r53_order_exactly_at_limit_is_confirmed(self):
        add_customer(self.store, "C-EDGE", credit_limit=3000)
        order = place_order(self.store, "C-EDGE", [("WIDGET", 2)])
        self.assertEqual(order.status, "confirmed")
        self.assertEqual(self.inv.reserved_for(order.id), 2)

    def test_r53_order_over_limit_is_held_without_stock(self):
        add_customer(self.store, "C-LOW", credit_limit=2999)
        order = place_order(self.store, "C-LOW", [("WIDGET", 2), ("GADGET", 1)])
        self.assertEqual(order.status, "on_hold")
        self.assertEqual(self.inv.reserved_for(order.id), 0)
        self.assertEqual(self.inv.backordered(order.id), 0)
        self.assertEqual(self.store.audit.kinds(ref=order.id),
                         ["order.placed", "order.held"])

    def test_r53_open_orders_and_invoices_count(self):
        add_customer(self.store, "C-MID", credit_limit=6000)
        first = place_order(self.store, "C-MID", [("WIDGET", 2)])
        ship_and_invoice(self.store, first.id, {1: 2})
        second = place_order(self.store, "C-MID", [("WIDGET", 2)])
        third = place_order(self.store, "C-MID", [("WIDGET", 2)])
        self.assertEqual((second.status, third.status), ("confirmed", "on_hold"))

    def test_r53_held_order_cannot_ship(self):
        add_customer(self.store, "C-LOW", credit_limit=0)
        order = place_order(self.store, "C-LOW", [("WIDGET", 1)])
        with self.assertRaises(InvalidStateError):
            ship(self.store, order.id, "MAIN", {1: 1})
        with self.assertRaises(InvalidStateError):
            ship_available(self.store, order.id)

    def test_r54_review_keeps_hold_until_credit_allows(self):
        customer = add_customer(self.store, "C-LOW", credit_limit=2999)
        order = place_order(self.store, "C-LOW", [("WIDGET", 2)])
        self.assertFalse(review_hold(self.store, order.id))
        self.assertEqual(order.status, "on_hold")
        customer.credit_limit = 3000
        self.assertTrue(review_hold(self.store, order.id))
        self.assertEqual(order.status, "confirmed")
        self.assertEqual(self.inv.reserved_for(order.id), 2)
        self.assertEqual(self.store.audit.events(kind="order.released")[0].data,
                         {"override": False})

    def test_r54_release_hold_overrides_limit(self):
        add_customer(self.store, "C-LOW", credit_limit=0)
        order = place_order(self.store, "C-LOW", [("WIDGET", 25)])
        release_hold(self.store, order.id)
        self.assertEqual(order.status, "confirmed")
        self.assertEqual(self.inv.reserved_for(order.id), 20)
        self.assertEqual(self.inv.backordered(order.id), 5)
        self.assertEqual(self.store.audit.events(kind="order.released")[0].data,
                         {"override": True})

    def test_r54_review_requires_held_order(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        for action in (review_hold, release_hold):
            with self.assertRaises(InvalidStateError):
                action(self.store, order.id)
        with self.assertRaises(NotFoundError):
            review_hold(self.store, "SO-999999")

    def test_r54_holds_reviewed_oldest_first_with_running_exposure(self):
        add_customer(self.store, "C-MID", credit_limit=4000)
        first = place_order(self.store, "C-MID", [("WIDGET", 2)])
        second = place_order(self.store, "C-MID", [("WIDGET", 2)])
        third = place_order(self.store, "C-MID", [("WIDGET", 1)])
        self.assertEqual((second.status, third.status, third.total),
                         ("on_hold", "on_hold", 1800))
        cancel(self.store, first.id)
        self.assertEqual((second.status, third.status), ("confirmed", "on_hold"))

    def test_r54_review_order_uses_placed_date_before_id(self):
        add_customer(self.store, "C-MID", credit_limit=3000)
        first = place_order(self.store, "C-MID", [("WIDGET", 2)])
        older_id = place_order(self.store, "C-MID", [("WIDGET", 2)])
        newer_id = place_order(self.store, "C-MID", [("WIDGET", 2)])
        older_id.placed_on = date(2024, 3, 2)
        newer_id.placed_on = date(2024, 3, 1)
        cancel(self.store, first.id)
        self.assertEqual((older_id.status, newer_id.status), ("on_hold", "confirmed"))

    def test_r54_payment_triggers_review(self):
        add_customer(self.store, "C-MID", credit_limit=3000)
        first = place_order(self.store, "C-MID", [("WIDGET", 2)])
        ship_and_invoice(self.store, first.id, {1: 2})
        second = place_order(self.store, "C-MID", [("WIDGET", 2)])
        self.assertEqual(second.status, "on_hold")
        record_payment(self.store, "C-MID", 2999)
        self.assertEqual(second.status, "on_hold")
        record_payment(self.store, "C-MID", 1)
        self.assertEqual(second.status, "confirmed")
        self.assertEqual(self.inv.reserved_for(second.id), 2)

    def test_r54_review_holds_returns_released_ids(self):
        customer = add_customer(self.store, "C-MID", credit_limit=0)
        first = place_order(self.store, "C-MID", [("WIDGET", 2)])
        second = place_order(self.store, "C-MID", [("WIDGET", 2)])
        self.assertEqual(review_holds(self.store, "C-MID"), [])
        customer.credit_limit = 5999
        self.assertEqual(review_holds(self.store, "C-MID"), [first.id])
        customer.credit_limit = 6000
        self.assertEqual(review_holds(self.store, "C-MID"), [second.id])


class ShippingTests(OrderCase):
    def test_r55_lines_allocate_in_line_order(self):
        stock(self.store, "WIDGET", 3)
        order = place_order(self.store, "C-STD", [("WIDGET", 2), ("WIDGET", 2)])
        self.assertEqual(self.inv.reserved_for(order.id, 1), 2)
        self.assertEqual(self.inv.reserved_for(order.id, 2), 1)
        self.assertEqual(self.inv.backordered(order.id, 2), 1)

    def test_r37_r55_line_prefers_single_warehouse(self):
        stock(self.store, "WIDGET", 3, "MAIN")
        stock(self.store, "WIDGET", 4, "EAST")
        order = place_order(self.store, "C-STD", [("WIDGET", 4), ("WIDGET", 3)])
        self.assertEqual(self.inv.reserved_for(order.id, 1, "EAST"), 4)
        self.assertEqual(self.inv.reserved_for(order.id, 2, "MAIN"), 3)

    def test_r55_no_stock_means_everything_backordered(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        self.assertEqual(order.status, "confirmed")
        self.assertEqual(self.inv.backordered(order.id), 2)
        self.assertEqual(ship_available(self.store, order.id), [])

    def test_r56_ship_validations_move_no_stock(self):
        stock(self.store, "WIDGET", 5)
        stock(self.store, "TEA", 5)
        order = place_order(self.store, "C-STD", [("WIDGET", 2), ("TEA", 2)])
        with self.assertRaises(ValidationError):
            ship(self.store, order.id, "MAIN", {})
        with self.assertRaises(NotFoundError):
            ship(self.store, order.id, "MAIN", {1: 1, 3: 1})
        with self.assertRaises(NotFoundError):
            ship(self.store, order.id, "WEST", {1: 1})
        for bad in (0, -1, 1.5, True):
            with self.assertRaises(ValidationError):
                ship(self.store, order.id, "MAIN", {1: 1, 2: bad})
        with self.assertRaises(InsufficientStockError):
            ship(self.store, order.id, "MAIN", {1: 2, 2: 3})
        with self.assertRaises(InsufficientStockError):
            ship(self.store, order.id, "EAST", {1: 1})
        self.assertEqual(self.inv.on_hand("WIDGET"), 5)
        self.assertEqual(order.lines[0].qty_shipped, 0)
        self.assertEqual(self.store.shipments, {})
        self.assertEqual(order.status, "confirmed")

    def test_r56_can_ship_exactly_what_is_reserved(self):
        stock(self.store, "WIDGET", 2)
        order = place_order(self.store, "C-STD", [("WIDGET", 5)])
        with self.assertRaises(InsufficientStockError):
            ship(self.store, order.id, "MAIN", {1: 3})
        shipment = ship(self.store, order.id, "MAIN", {1: 2})
        self.assertEqual(shipment.lines[0].qty, 2)
        self.assertEqual(self.inv.reserved_for(order.id), 0)

    def test_r56_closed_states_cannot_ship(self):
        stock(self.store, "WIDGET", 5)
        shipped = place_order(self.store, "C-STD", [("WIDGET", 1)])
        ship(self.store, shipped.id, "MAIN", {1: 1})
        cancelled = place_order(self.store, "C-STD", [("WIDGET", 1)])
        cancel(self.store, cancelled.id)
        closed = place_order(self.store, "C-STD", [("WIDGET", 2)])
        ship(self.store, closed.id, "MAIN", {1: 1})
        cancel(self.store, closed.id)
        for order in (shipped, cancelled, closed):
            with self.assertRaises(InvalidStateError):
                ship(self.store, order.id, "MAIN", {1: 1})

    def test_r57_status_follows_open_quantities(self):
        stock(self.store, "WIDGET", 5)
        stock(self.store, "TEA", 5)
        order = place_order(self.store, "C-STD", [("WIDGET", 2), ("TEA", 1)])
        ship(self.store, order.id, "MAIN", {1: 2})
        self.assertEqual(order.status, "partially_shipped")
        self.assertEqual([line.open_qty for line in order.lines], [0, 1])
        ship(self.store, order.id, "MAIN", {2: 1})
        self.assertEqual(order.status, "shipped")

    def test_r57_single_full_shipment(self):
        stock(self.store, "WIDGET", 5)
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        ship(self.store, order.id, "MAIN", {1: 2})
        self.assertEqual(order.status, "shipped")
        self.assertEqual(self.store.audit.events(kind="order.shipped")[0].data["status"],
                         "shipped")

    def test_r57_partial_line_keeps_order_open(self):
        stock(self.store, "WIDGET", 5)
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        ship(self.store, order.id, "MAIN", {1: 1})
        self.assertEqual((order.status, order.lines[0].open_qty), ("partially_shipped", 1))

    def test_r58_one_shipment_per_warehouse_in_priority_order(self):
        stock(self.store, "WIDGET", 3, "MAIN")
        stock(self.store, "WIDGET", 10, "EAST")
        stock(self.store, "TEA", 2, "EAST")
        order = place_order(self.store, "C-STD", [("WIDGET", 12), ("TEA", 2)])
        shipments = ship_available(self.store, order.id)
        self.assertEqual([s.warehouse for s in shipments], ["MAIN", "EAST"])
        self.assertEqual([(line.line_no, line.qty) for line in shipments[0].lines],
                         [(1, 3)])
        self.assertEqual([(line.line_no, line.qty) for line in shipments[1].lines],
                         [(1, 9), (2, 2)])
        self.assertEqual(order.status, "shipped")

    def test_r58_ships_only_what_is_reserved(self):
        stock(self.store, "WIDGET", 3)
        order = place_order(self.store, "C-STD", [("WIDGET", 5)])
        shipments = ship_available(self.store, order.id)
        self.assertEqual(len(shipments), 1)
        self.assertEqual(order.status, "partially_shipped")
        self.assertEqual(ship_available(self.store, order.id), [])
        self.assertEqual(self.inv.backordered(order.id), 2)

    def test_r58_includes_deactivated_warehouse_reservations(self):
        stock(self.store, "WIDGET", 2, "EAST")
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        self.inv.warehouse("EAST").active = False
        shipments = ship_available(self.store, order.id)
        self.assertEqual([s.warehouse for s in shipments], ["EAST"])

    def test_r60_shipment_record(self):
        stock(self.store, "WIDGET", 60, cost=410)
        order = place_order(self.store, "C-STD", [("WIDGET", 50)])
        self.store.clock.advance(2)
        shipment = ship(self.store, order.id, "MAIN", {1: 50})
        self.assertEqual((shipment.id, shipment.order_id, shipment.warehouse),
                         ("SH-000001", order.id, "MAIN"))
        self.assertEqual(shipment.shipped_on, date(2024, 3, 3))
        self.assertEqual((shipment.cogs, shipment.parcels), (20500, 2))
        self.assertIsNone(shipment.invoice_number)

    def test_r60_r65_parcel_count_boundaries(self):
        stock(self.store, "WIDGET", 100)
        first = place_order(self.store, "C-STD", [("WIDGET", 40)])
        second = place_order(self.store, "C-STD", [("WIDGET", 41)])
        self.assertEqual(ship(self.store, first.id, "MAIN", {1: 40}).parcels, 1)
        shipment = ship(self.store, second.id, "MAIN", {1: 41})
        self.assertEqual((shipment.id, shipment.parcels), ("SH-000002", 2))

    def test_r60_r65_oversized_unit_blocks_shipment(self):
        self.store.catalog.add_product(
            Product(sku="ANVIL", name="Anvil", weight_grams=20001, standard_cost=900)
        )
        self.store.catalog.add_price(
            "retail",
            PriceEntry(sku="ANVIL", min_qty=1, unit_price=5000, valid_from=START),
        )
        stock(self.store, "ANVIL", 1)
        order = place_order(self.store, "C-STD", [("ANVIL", 1)])
        with self.assertRaises(ShippingError):
            ship(self.store, order.id, "MAIN", {1: 1})
        self.assertEqual(self.inv.on_hand("ANVIL"), 1)
        self.assertEqual(order.status, "confirmed")


class CancellationTests(OrderCase):
    def setUp(self):
        super().setUp()
        stock(self.store, "WIDGET", 5)
        self.promo = add_promo(self.store, "SAVE10")

    def test_r59_cancel_confirmed_order(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 2)], ["SAVE10"])
        self.assertEqual(self.promo.used, 1)
        cancel(self.store, order.id)
        self.assertEqual(order.status, "cancelled")
        self.assertEqual(order.lines[0].qty_cancelled, 2)
        self.assertEqual(self.promo.used, 0)
        self.assertEqual(self.inv.reserved_for(order.id), 0)
        self.assertEqual(self.inv.available("WIDGET", "MAIN", START), 5)
        self.assertEqual(self.store.audit.events(kind="order.cancelled")[0].data,
                         {"units": 2})

    def test_r59_cancel_held_order(self):
        add_customer(self.store, "C-LOW", credit_limit=0)
        order = place_order(self.store, "C-LOW", [("WIDGET", 2)], ["SAVE10"])
        cancel(self.store, order.id)
        self.assertEqual((order.status, self.promo.used), ("cancelled", 0))

    def test_r59_cancel_partially_shipped_order_closes_it(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 5), ("TEA", 1)], ["SAVE10"])
        ship(self.store, order.id, "MAIN", {1: 2})
        cancel(self.store, order.id)
        self.assertEqual(order.status, "closed")
        self.assertEqual([(l.qty_shipped, l.qty_cancelled, l.open_qty) for l in order.lines],
                         [(2, 3, 0), (0, 1, 0)])
        self.assertEqual(self.promo.used, 1)
        self.assertEqual(self.inv.reserved_for(order.id), 0)
        self.assertEqual(self.inv.backordered(order.id), 0)
        self.assertEqual(self.store.audit.events(kind="order.closed")[0].data,
                         {"units": 4})

    def test_r59_terminal_states_cannot_be_cancelled(self):
        shipped = place_order(self.store, "C-STD", [("WIDGET", 1)])
        ship(self.store, shipped.id, "MAIN", {1: 1})
        cancelled = place_order(self.store, "C-STD", [("WIDGET", 1)])
        cancel(self.store, cancelled.id)
        closed = place_order(self.store, "C-STD", [("WIDGET", 2)])
        ship(self.store, closed.id, "MAIN", {1: 1})
        cancel(self.store, closed.id)
        for order in (shipped, cancelled, closed):
            status = order.status
            with self.assertRaises(InvalidStateError):
                cancel(self.store, order.id)
            self.assertEqual(order.status, status)

    def test_r59_promo_usage_never_goes_negative(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 2)], ["SAVE10"])
        self.promo.used = 0
        cancel(self.store, order.id)
        self.assertEqual(self.promo.used, 0)

    def test_r59_backorders_fill_before_holds_are_reviewed(self):
        add_customer(self.store, "C-MID", credit_limit=6000)
        first = place_order(self.store, "C-MID", [("WIDGET", 3)])
        held = place_order(self.store, "C-MID", [("WIDGET", 2)])
        waiting = place_order(self.store, "C-SIL", [("WIDGET", 4)])
        self.assertEqual((first.total, held.status), (4680, "on_hold"))
        self.assertEqual(self.inv.backordered(waiting.id), 2)
        cancel(self.store, first.id)
        self.assertEqual(held.status, "confirmed")
        self.assertEqual(self.inv.reserved_for(waiting.id), 4)
        self.assertEqual(self.inv.reserved_for(held.id), 1)
        self.assertEqual(self.inv.backordered(held.id), 1)



class SingleUnitTests(OrderCase):
    def test_r58_single_reserved_unit_ships(self):
        stock(self.store, "WIDGET", 1)
        order = place_order(self.store, "C-STD", [("WIDGET", 1)])
        shipments = ship_available(self.store, order.id)
        self.assertEqual([(s.warehouse, s.lines[0].qty) for s in shipments], [("MAIN", 1)])
        self.assertEqual(order.status, "shipped")

if __name__ == "__main__":
    unittest.main()
