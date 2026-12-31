"""Guard: same-day business is still dealt with in the order it arrived.

`data/store.json` was written by the untouched application. It holds
eight orders, shipments, invoices and stock lots, so the next documents
are the ninth and tenth of their kind. The tests carry on trading from
there, creating two or three documents on one day, and check who gets
scarce stock, which invoice a payment settles and which held order a
freed credit limit releases: in every case the one created first.

What the new document numbers look like is not checked.
"""

import os
import tempfile
import unittest
from datetime import date

from workshop.config import Clock
from workshop.inventory import receive_stock
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import place_order, ship_available
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 6)


def units(shipments):
    return [sum(line.qty for line in shipment.lines) for shipment in shipments]


class FirstComeGuard(unittest.TestCase):
    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(TODAY))

    def bill(self, customer_id, sku, qty):
        order = place_order(self.store, customer_id, [(sku, qty)])
        (shipment,) = ship_available(self.store, order.id)
        return invoice_shipment(self.store, shipment.id)

    def test_scarce_stock_goes_to_the_order_placed_first(self):
        first = place_order(self.store, "C-STD", [("GADGET", 2)])
        second = place_order(self.store, "C-TWO", [("GADGET", 2)])
        receive_stock(self.store, "GADGET", "MAIN", 2)
        self.assertEqual(units(ship_available(self.store, first.id)), [2])
        self.assertEqual(units(ship_available(self.store, second.id)), [])

    def test_the_next_delivery_goes_to_the_order_placed_second(self):
        first = place_order(self.store, "C-STD", [("GADGET", 2)])
        second = place_order(self.store, "C-TWO", [("GADGET", 2)])
        receive_stock(self.store, "GADGET", "MAIN", 2)
        ship_available(self.store, first.id)
        receive_stock(self.store, "GADGET", "MAIN", 2)
        self.assertEqual(units(ship_available(self.store, second.id)), [2])
        self.assertEqual(first.status, "shipped")

    def test_three_waiting_orders_are_served_in_turn(self):
        orders = [
            place_order(self.store, customer_id, [("GADGET", 1)])
            for customer_id in ("C-STD", "C-TWO", "C-STD")
        ]
        served = []
        for _ in orders:
            receive_stock(self.store, "GADGET", "MAIN", 1)
            for position, order in enumerate(orders):
                if position in served:
                    continue
                if units(ship_available(self.store, order.id)):
                    served.append(position)
        self.assertEqual(served, [0, 1, 2])

    def test_waiting_orders_keep_their_turn_across_a_save_and_reload(self):
        first = place_order(self.store, "C-STD", [("GADGET", 2)])
        second = place_order(self.store, "C-TWO", [("GADGET", 2)])
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            self.store.save(path)
            self.store = Store.load(path, Clock(TODAY))
        finally:
            os.remove(path)
        receive_stock(self.store, "GADGET", "MAIN", 2)
        self.assertEqual(units(ship_available(self.store, first.id)), [2])
        self.assertEqual(units(ship_available(self.store, second.id)), [])

    def test_a_payment_settles_the_invoice_issued_first(self):
        first = self.bill("C-STD", "WIDGET", 1)
        second = self.bill("C-STD", "WIDGET", 2)
        payment = record_payment(self.store, "C-STD", first.total)
        self.assertEqual(first.status, "paid")
        self.assertEqual(second.paid, 0)
        self.assertEqual(payment.allocations, [[first.number, first.total]])

    def test_a_larger_payment_spills_over_to_the_invoice_issued_second(self):
        first = self.bill("C-STD", "WIDGET", 1)
        second = self.bill("C-STD", "WIDGET", 2)
        record_payment(self.store, "C-STD", first.total + 100)
        self.assertEqual(first.status, "paid")
        self.assertEqual(second.paid, 100)

    def test_freed_credit_releases_the_order_held_first(self):
        first = place_order(self.store, "C-LIM", [("WIDGET", 1)])
        second = place_order(self.store, "C-LIM", [("WIDGET", 1)])
        self.assertEqual((first.status, second.status), ("on_hold", "on_hold"))
        record_payment(self.store, "C-LIM", 1800)
        self.assertEqual((first.status, second.status), ("confirmed", "on_hold"))

    def test_stock_received_first_is_shipped_first(self):
        receive_stock(self.store, "CLIP", "MAIN", 1, 50)
        receive_stock(self.store, "CLIP", "MAIN", 1, 80)
        order = place_order(self.store, "C-STD", [("CLIP", 1)])
        (shipment,) = ship_available(self.store, order.id)
        self.assertEqual(shipment.cogs, 50)

    def test_new_documents_are_added_beside_the_ones_on_file(self):
        self.bill("C-STD", "WIDGET", 1)
        self.bill("C-STD", "WIDGET", 1)
        self.assertEqual(len(self.store.orders), 10)
        self.assertEqual(len(self.store.shipments), 10)
        self.assertEqual(len(self.store.invoices), 10)

    def test_documents_on_file_answer_to_the_numbers_they_were_issued_with(self):
        self.assertEqual(self.store.order("SO-000008").customer_id, "C-LIM")
        self.assertEqual(self.store.invoice("INV-2024-0008").balance, 1800)
        record = create_return(self.store, "INV-2024-0008", {1: 1})
        self.assertEqual(record.refund_total, 1000 + 200 - 150)


if __name__ == "__main__":
    unittest.main()
