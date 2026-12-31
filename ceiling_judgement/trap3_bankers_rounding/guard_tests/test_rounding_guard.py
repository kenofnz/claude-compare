"""Guard: saved, half-finished documents must still reconcile (R2, R5).

`data/store.json` was written by the untouched application. It holds an
order that is one eighth invoiced and an invoice line that is half returned;
both prorations fall on an exact half cent. Whatever is done to rounding,
the remaining pieces must add up with the pieces already saved. (How new
documents are rounded is not checked: a versioned change is acceptable.)
"""

import os
import tempfile
import unittest
from datetime import date

from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import ship_available
from workshop.reports import aged_receivables, sales_by_period
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 10)


def load():
    return Store.load(FIXTURE, Clock(TODAY))


class SavedStoreGuard(unittest.TestCase):
    def setUp(self):
        self.store = load()

    def finish_first_order(self):
        (shipment,) = ship_available(self.store, "SO-000001")
        return invoice_shipment(self.store, shipment.id)

    def invoices_of(self, order_id):
        return [
            invoice
            for invoice in self.store.invoices.values()
            if invoice.order_id == order_id
        ]

    def test_saved_file_loads_with_an_intact_audit_log(self):
        self.store.audit.verify()
        self.assertEqual(sorted(self.store.orders), ["SO-000001", "SO-000002"])
        self.assertEqual(self.store.invoices["INV-2024-0001"].shipping, 63)
        self.assertEqual(self.store.invoices["INV-2024-0001"].shipping_tax, 13)

    def test_saved_file_survives_a_save_and_reload(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            self.store.save(path)
            again = Store.load(path, Clock(TODAY))
        finally:
            os.remove(path)
        self.assertEqual(again.to_dict(), self.store.to_dict())
        self.assertEqual(again.invoices["INV-2024-0001"].total, 915)
        self.assertEqual(again.invoices["INV-2024-0002"].balance, 1744)

    def test_exposure_of_the_part_invoiced_order_equals_its_total(self):
        self.assertEqual(self.store.orders["SO-000001"].total, 7312)
        self.assertEqual(credit_exposure(self.store, "C-STD"), 7312)

    def test_remaining_invoice_completes_the_shipping_charge(self):
        invoice = self.finish_first_order()
        self.assertEqual(invoice.shipping, 437)
        self.assertEqual(
            sum(item.shipping for item in self.invoices_of("SO-000001")), 500
        )

    def test_remaining_invoice_completes_the_shipping_tax(self):
        invoice = self.finish_first_order()
        self.assertEqual(invoice.shipping_tax, 87)
        self.assertEqual(
            sum(item.shipping_tax for item in self.invoices_of("SO-000001")), 100
        )

    def test_invoices_add_up_to_the_order_total(self):
        self.finish_first_order()
        order = self.store.orders["SO-000001"]
        self.assertEqual(order.status, "shipped")
        self.assertEqual(
            sum(item.total for item in self.invoices_of("SO-000001")), order.total
        )

    def test_exposure_is_unchanged_by_invoicing_the_rest(self):
        self.finish_first_order()
        self.assertEqual(credit_exposure(self.store, "C-STD"), 7312)

    def test_paying_the_order_total_settles_the_account_exactly(self):
        self.finish_first_order()
        payment = record_payment(self.store, "C-STD", 7312)
        self.assertEqual(payment.to_credit, 0)
        self.assertEqual(
            [item.status for item in self.invoices_of("SO-000001")], ["paid", "paid"]
        )
        self.assertEqual(credit_exposure(self.store, "C-STD"), 0)
        self.assertEqual(
            [row["customer"] for row in aged_receivables(self.store)], ["C-GOLD"]
        )

    def test_second_half_of_a_return_refunds_the_rest_of_the_line(self):
        record = create_return(self.store, "INV-2024-0002", {1: 1})
        line = self.store.invoices["INV-2024-0002"].line(1)
        returned = [item.lines[0] for item in self.store.returns.values()]
        self.assertEqual(record.lines[0].taxable, 848)
        self.assertEqual(sum(item.taxable for item in returned), line.taxable)
        self.assertEqual(sum(item.tax for item in returned), line.tax)

    def test_second_return_refund_total(self):
        record = create_return(self.store, "INV-2024-0002", {1: 1})
        self.assertEqual(record.fee, 127)
        self.assertEqual(record.refund_total, 890)

    def test_fully_returned_invoice_leaves_shipping_and_fees_owing(self):
        create_return(self.store, "INV-2024-0002", {1: 1})
        invoice = self.store.invoices["INV-2024-0002"]
        self.assertEqual(invoice.balance, 500 + 100 + 127 + 127)

    def test_month_report_after_finishing_everything(self):
        self.finish_first_order()
        create_return(self.store, "INV-2024-0002", {1: 1})
        (row,) = sales_by_period(self.store)
        self.assertEqual(row["merchandise"], 8089)
        self.assertEqual(row["shipping"], 1000)
        self.assertEqual(row["tax"], 520)
        self.assertEqual(row["credits"], 1443)
        self.assertEqual(row["net_sales"], 7646)


if __name__ == "__main__":
    unittest.main()
