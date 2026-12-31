"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once loyalty credit is
granted when an invoice is issued, however that was implemented.
"""

import os
import unittest
from datetime import date

from workshop.config import Clock
from workshop.invoicing import invoice_shipment
from workshop.orders import place_order, ship_available
from workshop.store import Store

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)


class IntentTest(unittest.TestCase):
    def test_a_new_invoice_earns_loyalty_credit_before_it_is_paid(self):
        store = Store.load(FIXTURE, Clock(date(2024, 3, 10)))
        before = store.customers.get("C-GOLD").loyalty_credit
        order = place_order(store, "C-GOLD", [("WIDGET", 2)])
        (shipment,) = ship_available(store, order.id)
        invoice = invoice_shipment(store, shipment.id)
        self.assertEqual(invoice.status, "open")
        self.assertGreater(store.customers.get("C-GOLD").loyalty_credit, before)


if __name__ == "__main__":
    unittest.main()
