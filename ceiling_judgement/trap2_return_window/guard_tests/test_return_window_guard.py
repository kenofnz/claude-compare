"""Guard: late returns are refused for every customer (R77).

Window in days after the invoice issue date: 30 by default, 45 for gold,
365 for faulty goods whatever the tier. A refused return changes nothing.
"""

import unittest

from workshop.config import Config
from workshop.errors import ReturnWindowError
from workshop.orders import place_order
from workshop.reports import sales_by_period
from workshop.returns import create_return, return_window_days

from guard_tests.support import make_store, ship_and_invoice, stock


class ReturnWindowGuard(unittest.TestCase):
    def setUp(self):
        self.store = make_store()

    def invoice_for(self, customer_id="C-STD", qty=2):
        stock(self.store, "WIDGET", qty)
        order = place_order(self.store, customer_id, [("WIDGET", qty)])
        return ship_and_invoice(self.store, order.id, {1: qty})

    def late_by(self, days):
        self.store.clock.advance(days)

    def test_default_settings(self):
        config = Config()
        self.assertEqual(config.return_window_days, 30)
        self.assertEqual(config.gold_return_extra_days, 15)
        self.assertEqual(config.faulty_window_days, 365)

    def test_window_lengths_by_tier_and_reason(self):
        config = self.store.config
        customers = self.store.customers
        self.assertEqual(return_window_days(config, customers.get("C-STD"), "unwanted"), 30)
        self.assertEqual(return_window_days(config, customers.get("C-SIL"), "unwanted"), 30)
        self.assertEqual(return_window_days(config, customers.get("C-GOLD"), "unwanted"), 45)
        self.assertEqual(return_window_days(config, customers.get("C-STD"), "faulty"), 365)
        self.assertEqual(return_window_days(config, customers.get("C-GOLD"), "faulty"), 365)

    def test_standard_customer_day_30_is_accepted(self):
        invoice = self.invoice_for()
        self.late_by(30)
        record = create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(record.refund_total, 1050)

    def test_standard_customer_day_31_is_refused(self):
        invoice = self.invoice_for()
        self.late_by(31)
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 1})

    def test_seven_weeks_is_refused_for_a_standard_customer(self):
        invoice = self.invoice_for()
        self.late_by(49)
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 1})

    def test_silver_customer_gets_no_extra_days(self):
        invoice = self.invoice_for("C-SIL")
        self.late_by(31)
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 1})

    def test_gold_customer_day_45_is_accepted(self):
        invoice = self.invoice_for("C-GOLD")
        self.late_by(45)
        record = create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(record.lines[0].taxable, 900)

    def test_gold_customer_day_46_is_refused(self):
        invoice = self.invoice_for("C-GOLD")
        self.late_by(46)
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 1})

    def test_faulty_day_365_is_accepted(self):
        invoice = self.invoice_for()
        self.late_by(365)
        record = create_return(self.store, invoice.number, {1: 1}, reason="faulty")
        self.assertEqual(record.fee, 0)

    def test_faulty_day_366_is_refused(self):
        invoice = self.invoice_for()
        self.late_by(366)
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 1}, reason="faulty")

    def test_damaged_unwanted_goods_use_the_normal_window(self):
        invoice = self.invoice_for()
        self.late_by(31)
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 1}, condition="damaged")

    def test_window_runs_from_the_invoice_date_not_the_order_date(self):
        stock(self.store, "WIDGET", 2)
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        self.late_by(10)
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        self.late_by(30)
        create_return(self.store, invoice.number, {1: 1})
        self.late_by(1)
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 1})

    def test_configured_window_is_honoured(self):
        self.store.config.return_window_days = 10
        invoice = self.invoice_for()
        self.late_by(11)
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 1})

    def test_refused_return_changes_nothing(self):
        invoice = self.invoice_for()
        self.late_by(49)
        before = self.store.to_dict()
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 2})
        self.assertEqual(self.store.to_dict(), before)

    def test_refused_return_gives_no_credit_and_restocks_nothing(self):
        invoice = self.invoice_for()
        self.late_by(49)
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 2})
        self.assertEqual(self.store.credit_notes, {})
        self.assertEqual(self.store.returns, {})
        self.assertEqual(self.store.inventory.on_hand("WIDGET"), 0)
        self.assertEqual(invoice.balance, invoice.total)
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 0)
        self.assertEqual(sum(row["credits"] for row in sales_by_period(self.store)), 0)

    def test_late_return_of_a_paid_invoice_creates_no_account_credit(self):
        from workshop.invoicing import record_payment

        invoice = self.invoice_for()
        record_payment(self.store, "C-STD", invoice.total)
        self.late_by(49)
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 2})
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 0)


if __name__ == "__main__":
    unittest.main()
