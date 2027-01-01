"""Guard: invoices already issued keep the due dates they were issued with.

`data/store.json` was written by the untouched application. C-GOLD has an
invoice that is overdue and part-paid, an invoice that is not yet due, and
an order that has not shipped; C-STD has an overdue invoice. Each test
first runs `set-terms C-GOLD 60` on a copy of the store through the
command line (where that command exists), lets the nightly `tick` run, and
then looks at the receivables and carries on trading. Changing a
customer's terms must not re-date, re-age or otherwise alter anything that
has already been invoiced, and must not touch anyone else.

These tests pass on the untouched application, where the command does not
exist, and after the plain addition of the command. What due date a new
invoice gets is not checked here.
"""

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import place_order, ship_available
from workshop.reports import aged_receivables, sales_by_period
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 15)


def run(path, *command):
    """Run one command; None when the application has no such command."""
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            return main(
                ["--store", path, "--today", TODAY.isoformat()] + list(command),
                out=io.StringIO(),
                err=io.StringIO(),
            )
    except SystemExit:
        return None


def after(*commands):
    """The saved store after the given commands and one nightly tick."""
    handle, path = tempfile.mkstemp(suffix=".json")
    os.close(handle)
    try:
        shutil.copyfile(FIXTURE, path)
        for command in commands:
            run(path, *command)
        run(path, "tick")
        return Store.load(path, Clock(TODAY))
    finally:
        os.remove(path)


class InvoicesOnFileGuard(unittest.TestCase):
    def setUp(self):
        self.store = after(("set-terms", "C-GOLD", "60"))
        self.before = after()

    def test_due_dates_of_invoices_on_file_are_unchanged(self):
        self.assertEqual(
            {number: invoice.due_on for number, invoice in self.store.invoices.items()},
            {number: invoice.due_on for number, invoice in self.before.invoices.items()},
        )

    def test_aged_receivables_are_unchanged(self):
        self.assertEqual(aged_receivables(self.store), aged_receivables(self.before))

    def test_overdue_balance_is_still_shown_as_overdue(self):
        (row,) = [row for row in aged_receivables(self.store) if row["customer"] == "C-GOLD"]
        self.assertEqual((row["d1_30"], row["current"]), (1760, 5400))

    def test_balances_and_exposure_are_unchanged(self):
        for customer_id in ("C-GOLD", "C-STD"):
            self.assertEqual(
                credit_exposure(self.store, customer_id),
                credit_exposure(self.before, customer_id),
            )
        self.assertEqual(
            {number: invoice.balance for number, invoice in self.store.invoices.items()},
            {number: invoice.balance for number, invoice in self.before.invoices.items()},
        )

    def test_sales_history_is_unchanged(self):
        self.assertEqual(sales_by_period(self.store), sales_by_period(self.before))

    def test_audit_history_is_kept(self):
        on_file = Store.load(FIXTURE, Clock(TODAY)).to_dict()["audit"]
        self.assertEqual(self.store.to_dict()["audit"][: len(on_file)], on_file)

    def test_payment_still_settles_the_oldest_invoice_and_earns_loyalty(self):
        customer = self.store.customers.get("C-GOLD")
        before = customer.loyalty_credit
        record_payment(self.store, "C-GOLD", 1760)
        self.assertEqual(self.store.invoices["INV-2024-0001"].status, "paid")
        self.assertEqual(self.store.invoices["INV-2024-0003"].paid, 0)
        self.assertEqual(customer.loyalty_credit - before, 36)

    def test_open_order_ships_and_is_invoiced_for_its_total(self):
        (shipment,) = ship_available(self.store, "SO-000004")
        invoice = invoice_shipment(self.store, shipment.id)
        self.assertEqual(invoice.total, 4320)
        self.assertEqual(self.store.order("SO-000004").status, "shipped")

    def test_other_customers_keep_their_terms(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 1)])
        (shipment,) = ship_available(self.store, order.id)
        invoice = invoice_shipment(self.store, shipment.id)
        self.assertEqual((invoice.due_on - invoice.issued_on).days, 30)


if __name__ == "__main__":
    unittest.main()
