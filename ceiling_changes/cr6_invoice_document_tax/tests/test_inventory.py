import unittest
from datetime import date, timedelta

from workshop.errors import (
    DuplicateError,
    InsufficientStockError,
    NotFoundError,
    ValidationError,
)
from workshop.inventory import (
    Inventory,
    Warehouse,
    adjust_stock,
    expire_reservations,
    receive_stock,
    transfer_stock,
)
from workshop.orders import cancel, place_order, ship

from .support import START, make_store, stock


class InventoryCase(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.inv = self.store.inventory

    def reservations(self, owner):
        return sorted(
            (r.warehouse, r.line_no, r.qty)
            for r in self.inv.reservations
            if r.owner == owner
        )


class ReceivingTests(InventoryCase):
    def test_r35_lots_get_sequential_ids(self):
        first = stock(self.store, "WIDGET", 5)
        second = stock(self.store, "GADGET", 1, "EAST", cost=1100)
        self.assertEqual((first.id, second.id), ("LOT-000001", "LOT-000002"))
        self.assertEqual((first.unit_cost, first.received, first.warehouse),
                         (400, START, "MAIN"))
        self.assertEqual(second.unit_cost, 1100)

    def test_r35_quantity_and_cost_validation(self):
        for qty in (0, -1, 1.5, True):
            with self.assertRaises(ValidationError):
                stock(self.store, "WIDGET", qty)
        with self.assertRaises(ValidationError):
            stock(self.store, "WIDGET", 1, cost=-1)
        self.assertEqual(stock(self.store, "WIDGET", 1, cost=0).unit_cost, 0)
        self.assertEqual(self.inv.on_hand("WIDGET"), 1)

    def test_r35_unknown_warehouse_or_product(self):
        with self.assertRaises(NotFoundError):
            stock(self.store, "WIDGET", 1, "WEST")
        with self.assertRaises(NotFoundError):
            stock(self.store, "NOPE", 1)

    def test_r35_duplicate_warehouse(self):
        with self.assertRaises(DuplicateError):
            self.inv.add_warehouse(Warehouse(code="MAIN", priority=9))

    def test_r35_empty_lots_disappear_and_ids_are_not_reused(self):
        stock(self.store, "WIDGET", 2)
        adjust_stock(self.store, "WIDGET", "MAIN", -2)
        self.assertEqual(self.inv.lots, [])
        self.assertEqual(stock(self.store, "WIDGET", 1).id, "LOT-000002")


class AvailabilityTests(InventoryCase):
    def test_r36_available_is_on_hand_minus_reserved(self):
        stock(self.store, "WIDGET", 10)
        self.inv.reserve("WIDGET", "MAIN", 4, "X", 1, START)
        self.assertEqual(self.inv.on_hand("WIDGET", "MAIN"), 10)
        self.assertEqual(self.inv.reserved("WIDGET", "MAIN", START), 4)
        self.assertEqual(self.inv.available("WIDGET", "MAIN", START), 6)
        self.assertEqual(self.inv.available("WIDGET", "EAST", START), 0)

    def test_r36_reservation_holds_through_expiry_day(self):
        stock(self.store, "WIDGET", 10)
        expires = START + timedelta(days=3)
        self.inv.reserve("WIDGET", "MAIN", 4, "X", 1, START, expires)
        self.assertEqual(self.inv.available("WIDGET", "MAIN", expires), 6)
        self.assertEqual(
            self.inv.available("WIDGET", "MAIN", expires + timedelta(days=1)), 10
        )

    def test_r36_cannot_reserve_more_than_available(self):
        stock(self.store, "WIDGET", 5)
        self.inv.reserve("WIDGET", "MAIN", 5, "X", 1, START)
        with self.assertRaises(InsufficientStockError):
            self.inv.reserve("WIDGET", "MAIN", 1, "Y", 1, START)
        self.assertEqual(self.inv.reserved_for("Y"), 0)

    def test_r36_reservation_quantity_must_be_positive(self):
        stock(self.store, "WIDGET", 5)
        for qty in (0, -2):
            with self.assertRaises(ValidationError):
                self.inv.reserve("WIDGET", "MAIN", qty, "X", 1, START)


class AllocationTests(InventoryCase):
    def setUp(self):
        super().setUp()
        stock(self.store, "WIDGET", 3, "MAIN")
        stock(self.store, "WIDGET", 10, "EAST")

    def test_r37_first_priority_warehouse_when_it_covers_all(self):
        self.assertEqual(self.inv.allocate("WIDGET", 3, "X", 1, START), 3)
        self.assertEqual(self.reservations("X"), [("MAIN", 1, 3)])

    def test_r37_single_warehouse_preferred_over_split(self):
        self.assertEqual(self.inv.allocate("WIDGET", 4, "X", 1, START), 4)
        self.assertEqual(self.reservations("X"), [("EAST", 1, 4)])

    def test_r37_split_in_priority_order(self):
        self.assertEqual(self.inv.allocate("WIDGET", 12, "X", 1, START), 12)
        self.assertEqual(self.reservations("X"), [("EAST", 1, 9), ("MAIN", 1, 3)])

    def test_r37_partial_when_stock_runs_out(self):
        self.assertEqual(self.inv.allocate("WIDGET", 20, "X", 1, START), 13)
        self.assertEqual(self.inv.allocate("WIDGET", 1, "Y", 1, START), 0)
        self.assertEqual(self.reservations("Y"), [])

    def test_r37_priority_ties_break_by_code(self):
        self.inv.add_warehouse(Warehouse(code="ALPHA", priority=1))
        stock(self.store, "WIDGET", 3, "ALPHA")
        self.inv.allocate("WIDGET", 2, "X", 1, START)
        self.assertEqual(self.reservations("X"), [("ALPHA", 1, 2)])
        self.assertEqual(
            [w.code for w in self.inv.ordered_warehouses()], ["ALPHA", "MAIN", "EAST"]
        )

    def test_r37_inactive_warehouse_is_skipped(self):
        self.inv.warehouse("EAST").active = False
        self.assertEqual(self.inv.allocate("WIDGET", 5, "X", 1, START), 3)
        self.assertEqual(self.reservations("X"), [("MAIN", 1, 3)])

    def test_r37_zero_and_negative_quantities(self):
        self.assertEqual(self.inv.allocate("WIDGET", 0, "X", 1, START), 0)
        self.assertEqual(self.inv.reservations, [])
        with self.assertRaises(ValidationError):
            self.inv.allocate("WIDGET", -1, "X", 1, START)

    def test_r36_r37_allocation_respects_existing_reservations(self):
        self.inv.reserve("WIDGET", "EAST", 8, "HOLD", 1, START)
        self.assertEqual(self.inv.allocate("WIDGET", 4, "X", 1, START), 4)
        self.assertEqual(self.reservations("X"), [("EAST", 1, 1), ("MAIN", 1, 3)])


class BackorderTests(InventoryCase):
    def test_r38_shortfall_is_backordered_with_order_date(self):
        stock(self.store, "WIDGET", 2)
        order = place_order(self.store, "C-STD", [("WIDGET", 5), ("TEA", 1)])
        self.assertEqual(self.inv.reserved_for(order.id, 1), 2)
        self.assertEqual(self.inv.backordered(order.id, 1), 3)
        self.assertEqual(self.inv.backordered(order.id, 2), 1)
        self.assertEqual(self.inv.backordered(order.id), 4)
        self.assertEqual({b.since for b in self.inv.backorders}, {START})

    def test_r38_fully_allocated_order_has_no_backorder(self):
        stock(self.store, "WIDGET", 5)
        order = place_order(self.store, "C-STD", [("WIDGET", 5)])
        self.assertEqual(self.inv.backordered(order.id), 0)
        self.assertEqual(self.inv.backorders, [])

    def test_r39_oldest_order_is_filled_first(self):
        first = place_order(self.store, "C-STD", [("WIDGET", 3)])
        self.store.clock.advance(1)
        second = place_order(self.store, "C-SIL", [("WIDGET", 3)])
        stock(self.store, "WIDGET", 4)
        self.assertEqual(self.inv.reserved_for(first.id), 3)
        self.assertEqual(self.inv.reserved_for(second.id), 1)
        self.assertEqual(self.inv.backordered(second.id), 2)
        self.assertEqual(self.inv.backordered(first.id), 0)

    def test_r39_same_day_orders_fill_by_order_id_then_line(self):
        first = place_order(self.store, "C-STD", [("WIDGET", 2), ("WIDGET", 2)])
        second = place_order(self.store, "C-SIL", [("WIDGET", 2)])
        stock(self.store, "WIDGET", 3)
        self.assertEqual(self.inv.reserved_for(first.id, 1), 2)
        self.assertEqual(self.inv.reserved_for(first.id, 2), 1)
        self.assertEqual(self.inv.reserved_for(second.id), 0)
        self.assertEqual(self.inv.backordered(first.id, 2), 1)

    def test_r39_fill_date_beats_order_id(self):
        self.store.clock.advance(1)
        late = place_order(self.store, "C-STD", [("WIDGET", 2)])
        late.placed_on = START + timedelta(days=5)
        self.inv.backorders[0].since = late.placed_on
        early = place_order(self.store, "C-SIL", [("WIDGET", 2)])
        stock(self.store, "WIDGET", 2)
        self.assertEqual(self.inv.reserved_for(early.id), 2)
        self.assertEqual(self.inv.reserved_for(late.id), 0)

    def test_r39_r84_fill_is_logged(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 3)])
        stock(self.store, "WIDGET", 2)
        events = self.store.audit.events(kind="backorder.filled")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].ref, order.id)
        self.assertEqual(events[0].data, {"line_no": 1, "qty": 2, "sku": "WIDGET"})

    def test_r39_cancellation_frees_stock_for_backorders(self):
        stock(self.store, "WIDGET", 3)
        first = place_order(self.store, "C-STD", [("WIDGET", 3)])
        second = place_order(self.store, "C-SIL", [("WIDGET", 2)])
        self.assertEqual(self.inv.backordered(second.id), 2)
        cancel(self.store, first.id)
        self.assertEqual(self.inv.reserved_for(second.id), 2)
        self.assertEqual(self.inv.backordered(second.id), 0)

    def test_r39_positive_adjustment_and_transfer_fill(self):
        self.inv.add_warehouse(Warehouse(code="DEPOT", priority=5, active=False))
        stock(self.store, "WIDGET", 2, "DEPOT")
        order = place_order(self.store, "C-STD", [("WIDGET", 3)])
        self.assertEqual(self.inv.backordered(order.id), 3)
        adjust_stock(self.store, "WIDGET", "MAIN", 1)
        self.assertEqual(self.inv.backordered(order.id), 2)
        transfer_stock(self.store, "WIDGET", "DEPOT", "EAST", 2)
        self.assertEqual(self.inv.backordered(order.id), 0)
        self.assertEqual(self.reservations(order.id), [("EAST", 1, 2), ("MAIN", 1, 1)])


class FifoTests(InventoryCase):
    def test_r40_oldest_lots_are_consumed_first(self):
        stock(self.store, "WIDGET", 2, cost=300)
        self.store.clock.advance(1)
        stock(self.store, "WIDGET", 3, cost=500)
        order = place_order(self.store, "C-STD", [("WIDGET", 4)])
        shipment = ship(self.store, order.id, "MAIN", {1: 4})
        self.assertEqual(shipment.lines[0].cogs, 2 * 300 + 2 * 500)
        self.assertEqual([(lot.id, lot.qty) for lot in self.inv.lots],
                         [("LOT-000002", 1)])

    def test_r40_same_day_lots_consumed_by_lot_id(self):
        stock(self.store, "WIDGET", 1, cost=700)
        stock(self.store, "WIDGET", 1, cost=100)
        order = place_order(self.store, "C-STD", [("WIDGET", 1)])
        self.assertEqual(ship(self.store, order.id, "MAIN", {1: 1}).cogs, 700)

    def test_r40_received_date_beats_lot_id(self):
        stock(self.store, "WIDGET", 1, cost=700)
        self.inv.receive("WIDGET", "MAIN", 1, 100, START - timedelta(days=1))
        order = place_order(self.store, "C-STD", [("WIDGET", 1)])
        self.assertEqual(ship(self.store, order.id, "MAIN", {1: 1}).cogs, 100)

    def test_r40_only_the_shipping_warehouse_is_consumed(self):
        stock(self.store, "WIDGET", 2, "EAST", cost=100)
        self.store.clock.advance(1)
        stock(self.store, "WIDGET", 2, "MAIN", cost=900)
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        self.assertEqual(ship(self.store, order.id, "MAIN", {1: 2}).cogs, 1800)
        self.assertEqual(self.inv.on_hand("WIDGET", "EAST"), 2)

    def test_r40_consume_requires_reservation(self):
        stock(self.store, "WIDGET", 5)
        with self.assertRaises(InsufficientStockError):
            self.inv.consume("WIDGET", "MAIN", 1, "SO-X", 1)
        self.inv.reserve("WIDGET", "MAIN", 2, "SO-X", 1, START)
        with self.assertRaises(InsufficientStockError):
            self.inv.consume("WIDGET", "MAIN", 3, "SO-X", 1)
        self.assertEqual(self.inv.consume("WIDGET", "MAIN", 2, "SO-X", 1), 800)
        self.assertEqual(self.inv.reservations, [])
        self.assertEqual(self.inv.on_hand("WIDGET"), 3)

    def test_r41_estimate_walks_all_warehouses_oldest_first(self):
        stock(self.store, "WIDGET", 2, "EAST", cost=100)
        self.store.clock.advance(1)
        stock(self.store, "WIDGET", 2, "MAIN", cost=900)
        self.assertEqual(self.inv.fifo_cost("WIDGET", 1, 400), 100)
        self.assertEqual(self.inv.fifo_cost("WIDGET", 3, 400), 1100)
        self.assertEqual(self.inv.fifo_cost("WIDGET", 4, 400), 2000)

    def test_r41_units_beyond_stock_use_fallback(self):
        self.assertEqual(self.inv.fifo_cost("WIDGET", 3, 400), 1200)
        stock(self.store, "WIDGET", 1, cost=250)
        self.assertEqual(self.inv.fifo_cost("WIDGET", 3, 400), 1050)

    def test_r41_estimate_ignores_reservations_and_inactive_status(self):
        stock(self.store, "WIDGET", 2, "EAST", cost=100)
        self.inv.reserve("WIDGET", "EAST", 2, "X", 1, START)
        self.inv.warehouse("EAST").active = False
        self.assertEqual(self.inv.fifo_cost("WIDGET", 2, 400), 200)


class AdjustmentTests(InventoryCase):
    def test_r42_positive_adjustment_creates_lot_today(self):
        adjust_stock(self.store, "WIDGET", "MAIN", 3)
        adjust_stock(self.store, "WIDGET", "MAIN", 1, unit_cost=555)
        self.assertEqual(
            [(lot.qty, lot.unit_cost, lot.received) for lot in self.inv.lots],
            [(3, 400, START), (1, 555, START)],
        )

    def test_r42_negative_adjustment_removes_fifo(self):
        stock(self.store, "WIDGET", 2, cost=300)
        self.store.clock.advance(1)
        stock(self.store, "WIDGET", 2, cost=500)
        adjust_stock(self.store, "WIDGET", "MAIN", -3)
        self.assertEqual([(lot.qty, lot.unit_cost) for lot in self.inv.lots], [(1, 500)])

    def test_r42_cannot_remove_reserved_stock(self):
        stock(self.store, "WIDGET", 5)
        self.inv.reserve("WIDGET", "MAIN", 3, "X", 1, START)
        with self.assertRaises(InsufficientStockError):
            adjust_stock(self.store, "WIDGET", "MAIN", -3)
        adjust_stock(self.store, "WIDGET", "MAIN", -2)
        self.assertEqual(self.inv.on_hand("WIDGET"), 3)

    def test_r42_zero_or_non_integer_adjustment_rejected(self):
        for delta in (0, 1.5, True):
            with self.assertRaises(ValidationError):
                adjust_stock(self.store, "WIDGET", "MAIN", delta)
        with self.assertRaises(NotFoundError):
            adjust_stock(self.store, "NOPE", "MAIN", 1)

    def test_r43_transfer_keeps_date_and_cost(self):
        stock(self.store, "WIDGET", 2, cost=300)
        self.store.clock.advance(4)
        stock(self.store, "WIDGET", 2, cost=500)
        stock(self.store, "WIDGET", 1, "EAST", cost=900)
        self.store.clock.advance(1)
        transfer_stock(self.store, "WIDGET", "MAIN", "EAST", 3)
        east = [(lot.qty, lot.unit_cost, lot.received)
                for lot in self.inv.lots_for("WIDGET", "EAST")]
        self.assertEqual(
            east,
            [(2, 300, START), (1, 900, date(2024, 3, 5)), (1, 500, date(2024, 3, 5))],
        )
        self.assertEqual(self.inv.on_hand("WIDGET", "MAIN"), 1)

    def test_r43_only_available_stock_moves(self):
        stock(self.store, "WIDGET", 5)
        self.inv.reserve("WIDGET", "MAIN", 3, "X", 1, START)
        with self.assertRaises(InsufficientStockError):
            transfer_stock(self.store, "WIDGET", "MAIN", "EAST", 3)
        transfer_stock(self.store, "WIDGET", "MAIN", "EAST", 2)
        self.assertEqual(self.inv.on_hand("WIDGET", "EAST"), 2)

    def test_r43_transfer_validation(self):
        stock(self.store, "WIDGET", 5)
        with self.assertRaises(ValidationError):
            transfer_stock(self.store, "WIDGET", "MAIN", "MAIN", 1)
        with self.assertRaises(NotFoundError):
            transfer_stock(self.store, "WIDGET", "MAIN", "WEST", 1)
        with self.assertRaises(ValidationError):
            transfer_stock(self.store, "WIDGET", "MAIN", "EAST", 0)
        self.assertEqual(self.inv.on_hand("WIDGET", "MAIN"), 5)


class ExpiryTests(InventoryCase):
    def test_r44_expired_reservations_are_purged_and_logged(self):
        stock(self.store, "WIDGET", 5)
        self.inv.reserve("WIDGET", "MAIN", 2, "Q-1", 1, START, START)
        self.inv.reserve("WIDGET", "MAIN", 1, "Q-2", 1, START, START + timedelta(days=1))
        self.inv.reserve("WIDGET", "MAIN", 1, "SO-1", 1, START)
        self.assertEqual(expire_reservations(self.store), [])
        self.store.clock.advance(1)
        expired = expire_reservations(self.store)
        self.assertEqual([r.owner for r in expired], ["Q-1"])
        self.assertEqual(self.inv.reserved_for("Q-2"), 1)
        events = self.store.audit.events(kind="reservation.expired")
        self.assertEqual([(e.ref, e.data["qty"]) for e in events], [("Q-1", 2)])

    def test_r44_reservation_without_expiry_never_expires(self):
        stock(self.store, "WIDGET", 5)
        self.inv.reserve("WIDGET", "MAIN", 2, "SO-1", 1, START)
        self.store.clock.advance(400)
        self.assertEqual(expire_reservations(self.store), [])
        self.assertEqual(self.inv.reserved_for("SO-1"), 2)

    def test_r39_r44_purge_fills_backorders(self):
        stock(self.store, "WIDGET", 2)
        self.inv.reserve("WIDGET", "MAIN", 2, "Q-1", 1, START, START)
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        self.assertEqual(self.inv.backordered(order.id), 2)
        self.store.clock.advance(1)
        expire_reservations(self.store)
        self.assertEqual(self.inv.reserved_for(order.id), 2)
        self.assertEqual(self.inv.backordered(order.id), 0)

    def test_r36_r44_unpurged_expired_reservation_does_not_block(self):
        stock(self.store, "WIDGET", 2)
        self.inv.reserve("WIDGET", "MAIN", 2, "Q-1", 1, START, START)
        self.store.clock.advance(1)
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        self.assertEqual(self.inv.reserved_for(order.id), 2)

    def test_r85_inventory_round_trip(self):
        stock(self.store, "WIDGET", 2)
        self.inv.reserve("WIDGET", "MAIN", 1, "Q-1", 1, START, START)
        place_order(self.store, "C-STD", [("WIDGET", 4)])
        copy = Inventory.from_dict(self.inv.to_dict())
        self.assertEqual(copy.to_dict(), self.inv.to_dict())
        self.assertEqual(copy.receive("TEA", "MAIN", 1, 300, START).id, "LOT-000002")



class ReservationDetailTests(InventoryCase):
    def test_r35_unit_cost_must_be_an_integer(self):
        for cost in (1.5, True):
            with self.assertRaises(ValidationError):
                self.inv.receive("WIDGET", "MAIN", 1, cost, START)
        self.assertEqual(Warehouse(code="X").priority, 1)
        self.assertTrue(Warehouse(code="X").active)

    def test_r36_reservations_are_numbered_from_one(self):
        stock(self.store, "WIDGET", 5)
        first = self.inv.reserve("WIDGET", "MAIN", 1, "X", 1, START)
        second = self.inv.reserve("WIDGET", "MAIN", 1, "X", 2, START)
        self.assertEqual((first.id, second.id), (1, 2))

    def test_r40_consume_counts_only_that_line_in_that_warehouse(self):
        stock(self.store, "WIDGET", 5, "MAIN")
        stock(self.store, "WIDGET", 5, "EAST")
        self.inv.reserve("WIDGET", "MAIN", 2, "X", 1, START)
        self.inv.reserve("WIDGET", "EAST", 3, "X", 1, START)
        self.inv.reserve("WIDGET", "MAIN", 3, "Y", 1, START)
        with self.assertRaises(InsufficientStockError):
            self.inv.consume("WIDGET", "MAIN", 3, "X", 1)
        self.assertEqual(self.inv.on_hand("WIDGET", "MAIN"), 5)
        self.assertEqual(self.inv.consume("WIDGET", "MAIN", 2, "X", 1), 800)
        self.assertEqual(self.inv.reserved_for("Y"), 3)
        self.assertEqual(self.inv.reserved_for("X"), 3)

    def test_r40_consume_spans_several_reservations(self):
        stock(self.store, "WIDGET", 5)
        self.inv.reserve("WIDGET", "MAIN", 2, "X", 1, START)
        self.inv.reserve("WIDGET", "MAIN", 2, "X", 1, START)
        self.assertEqual(self.inv.consume("WIDGET", "MAIN", 3, "X", 1), 1200)
        self.assertEqual(self.inv.reserved_for("X"), 1)
        self.assertEqual(self.inv.on_hand("WIDGET"), 2)

    def test_r39_filled_backorders_leave_the_queue(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 3)])
        stock(self.store, "WIDGET", 2)
        self.assertEqual([b.qty for b in self.inv.backorders], [1])
        stock(self.store, "WIDGET", 1)
        self.assertEqual(self.inv.backorders, [])
        self.assertEqual(self.inv.reserved_for(order.id), 3)

if __name__ == "__main__":
    unittest.main()
