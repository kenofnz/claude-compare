"""End-to-end instalment scenarios; each crosses four or more modules to the cent."""

import io
import os
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.invoicing import (
    apply_account_credit,
    charge_late_fees,
    create_plan,
    plan_status,
    record_payment,
    redeem_loyalty,
)
from workshop.orders import place_order
from workshop.quotes import accept_quote, convert_quote, create_quote, send_quote
from workshop.reports import aged_receivables, instalment_schedule, sales_by_period
from workshop.returns import create_return
from workshop.store import Store

from .support import add_customer, add_promo, make_store, ship_and_invoice, stock


def aging(customer, **amounts):
    result = {"customer": customer, "current": 0, "d1_30": 0, "d31_60": 0,
              "d61_90": 0, "over_90": 0, "total": 0}
    result.update(amounts)
    return result


class InstalmentScenarios(unittest.TestCase):
    def setUp(self):
        self.store = make_store()

    def customer(self, customer_id):
        return self.store.customers.get(customer_id)

    def opens(self, invoice):
        return [item["open"] for item in plan_status(self.store, invoice.number)]

    def on(self, day):
        self.store.clock.set(day)

    def test_quoted_order_two_invoices_plan_fee_and_loyalty(self):
        """R50 R67 R68 R71 R74 R87 R16 R91-R95: a plan next to a plain invoice."""
        add_promo(self.store, "SAVE10")
        stock(self.store, "GADGET", 3)
        quote = create_quote(self.store, "C-SIL", [("GADGET", 3)], ["SAVE10"])
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        self.on(date(2024, 3, 4))
        order = convert_quote(self.store, quote.id)
        first = ship_and_invoice(self.store, order.id, {1: 2})
        rows = create_plan(self.store, first.number, 4, interval_days=15)
        self.assertEqual(first.total, 6053)
        self.assertEqual([(item["due_on"], item["amount"]) for item in rows],
                         [(date(2024, 4, 3), 1514), (date(2024, 4, 18), 1513),
                          (date(2024, 5, 3), 1513), (date(2024, 5, 18), 1513)])
        self.on(date(2024, 3, 14))
        second = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((second.total, credit_exposure(self.store, "C-SIL")),
                         (3026, 9079))
        self.on(date(2024, 4, 10))
        payment = record_payment(self.store, "C-SIL", 3000)
        self.assertEqual(payment.allocations,
                         [[first.number, 1514], [second.number, 1486]])
        self.on(date(2024, 4, 20))
        self.assertEqual(charge_late_fees(self.store), [(first.number, 2, 30)])
        self.assertEqual(
            aged_receivables(self.store),
            [aging("C-SIL", current=3026, d1_30=3083, total=6109)],
        )
        self.assertEqual(credit_exposure(self.store, "C-SIL"), 6109)
        payment = record_payment(self.store, "C-SIL", 6109)
        self.assertEqual(payment.allocations,
                         [[first.number, 4569], [second.number, 1540]])
        silver = self.customer("C-SIL")
        self.assertEqual((first.status, second.status, silver.loyalty_credit,
                          silver.account_credit), ("paid", "paid", 66, 0))

    def test_return_in_the_middle_of_a_plan(self):
        """R73 R75 R79 R80 R82 R89 R92 R93 R74: credit settles early instalments."""
        stock(self.store, "WIDGET", 12)
        order = place_order(self.store, "C-GOLD", [("WIDGET", 12)])
        invoice = ship_and_invoice(self.store, order.id, {1: 12})
        self.assertEqual(invoice.total, 13824)
        create_plan(self.store, invoice.number, 3)
        self.on(date(2024, 3, 21))
        record = create_return(self.store, invoice.number, {1: 5})
        self.assertEqual((record.refund_total, invoice.balance), (4252, 9572))
        self.assertEqual(self.opens(invoice), [356, 4608, 4608])
        self.assertEqual(self.store.inventory.on_hand("WIDGET"), 5)
        self.on(date(2024, 4, 2))
        self.assertEqual(charge_late_fees(self.store), [(invoice.number, 1, 7)])
        record_payment(self.store, "C-GOLD", 363)
        self.assertEqual(self.opens(invoice), [0, 4608, 4608])
        self.on(date(2024, 5, 1))
        self.assertEqual(charge_late_fees(self.store), [(invoice.number, 2, 92)])
        payment = record_payment(self.store, "C-GOLD", 9308)
        gold = self.customer("C-GOLD")
        self.assertEqual((invoice.status, payment.to_credit, gold.loyalty_credit,
                          gold.account_credit), ("paid", 0, 113, 0))
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 9720, "shipping": 1800, "tax": 1494,
              "credits": 3442, "net_sales": 8078, "cogs": 2800, "margin": 5278}],
        )

    def test_late_fee_tips_a_new_order_into_credit_hold(self):
        """R16 R17 R53 R54 R55 R71 R93 R94: fee in exposure, release after payment."""
        add_customer(self.store, "C-LIM", credit_limit=7674)
        stock(self.store, "WIDGET", 4)
        stock(self.store, "CABLE", 5)
        order = place_order(self.store, "C-LIM", [("WIDGET", 4)])
        invoice = ship_and_invoice(self.store, order.id, {1: 4})
        create_plan(self.store, invoice.number, 2)
        self.on(date(2024, 4, 1))
        self.assertEqual(charge_late_fees(self.store), [(invoice.number, 1, 59)])
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 5939)
        held = place_order(self.store, "C-LIM", [("CABLE", 5)])
        self.assertEqual((held.status, held.total), ("on_hold", 1794))
        payment = record_payment(self.store, "C-LIM", 2998)
        self.assertEqual((held.status, self.opens(invoice)), ("on_hold", [1, 2940]))
        payment = record_payment(self.store, "C-LIM", 1)
        self.assertEqual(payment.allocations, [[invoice.number, 1]])
        self.assertEqual((held.status, self.store.inventory.reserved_for(held.id)),
                         ("confirmed", 5))
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 4734)
        self.on(date(2024, 4, 30))
        second = place_order(self.store, "C-LIM", [("WIDGET", 2)])
        self.assertEqual((second.status, second.total), ("on_hold", 3000))
        payment = record_payment(self.store, "C-LIM", 60)
        self.assertEqual((second.status, credit_exposure(self.store, "C-LIM")),
                         ("confirmed", 7674))

    def test_weekly_plan_in_a_tax_inclusive_region(self):
        """R32 R34 R64 R87 R89 R91 R93 R94 R96: odd cents, two fee runs."""
        add_customer(self.store, "C-INC", region="INC")
        stock(self.store, "WIDGET", 2)
        order = place_order(self.store, "C-INC", [("WIDGET", 2)],
                            shipping_method="express")
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        rows = create_plan(self.store, invoice.number, 4, interval_days=7)
        self.assertEqual([item["amount"] for item in rows], [688, 688, 687, 687])
        self.on(date(2024, 4, 10))
        self.assertEqual(charge_late_fees(self.store),
                         [(invoice.number, 1, 14), (invoice.number, 2, 14)])
        self.assertEqual(
            [(item["due_on"], item["instalment"], item["open"], item["late_fee"])
             for item in instalment_schedule(self.store)],
            [(date(2024, 3, 31), 1, 702, 14), (date(2024, 4, 7), 2, 702, 14),
             (date(2024, 4, 14), 3, 687, 0), (date(2024, 4, 21), 4, 687, 0)],
        )
        record_payment(self.store, "C-INC", 1000)
        self.assertEqual(self.opens(invoice), [0, 404, 687, 687])
        self.assertEqual(aged_receivables(self.store),
                         [aging("C-INC", current=1374, d1_30=404, total=1778)])
        self.on(date(2024, 4, 30))
        self.assertEqual(charge_late_fees(self.store),
                         [(invoice.number, 3, 14), (invoice.number, 4, 14)])
        payment = record_payment(self.store, "C-INC", 1806)
        self.assertEqual((invoice.status, payment.to_credit), ("paid", 0))
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 1667, "shipping": 625, "tax": 458,
              "credits": 0, "net_sales": 2292, "cogs": 800, "margin": 1492}],
        )

    def test_two_customers_with_plans_fee_run_aging_and_collection(self):
        """R71 R87 R93 R94 R95 R96 R16: one fee run over several plans."""
        stock(self.store, "WIDGET", 4)
        stock(self.store, "GADGET", 1)
        first = ship_and_invoice(
            self.store, place_order(self.store, "C-STD", [("WIDGET", 2)]).id, {1: 2})
        create_plan(self.store, first.number, 3)
        self.on(date(2024, 3, 10))
        gold = ship_and_invoice(
            self.store, place_order(self.store, "C-GOLD", [("WIDGET", 2)]).id, {1: 2})
        create_plan(self.store, gold.number, 2, interval_days=21)
        plain = ship_and_invoice(
            self.store, place_order(self.store, "C-STD", [("GADGET", 1)]).id, {1: 1})
        self.on(date(2024, 5, 5))
        self.assertEqual(
            charge_late_fees(self.store),
            [(first.number, 1, 20), (first.number, 2, 20), (gold.number, 1, 28),
             (gold.number, 2, 28)],
        )
        self.assertEqual(
            aged_receivables(self.store),
            [aging("C-GOLD", d1_30=2816, total=2816),
             aging("C-STD", current=1000, d1_30=5219, d31_60=1020, total=7239)],
        )
        payment = record_payment(self.store, "C-STD", 5000)
        self.assertEqual(payment.allocations,
                         [[first.number, 2040], [plain.number, 2960]])
        self.assertEqual(credit_exposure(self.store, "C-STD"), 2239)
        self.assertEqual(
            [(item["invoice"], item["instalment"], item["open"])
             for item in instalment_schedule(self.store)],
            [(gold.number, 1, 1408), (gold.number, 2, 1408), (first.number, 3, 1000)],
        )

    def test_account_credit_and_plan(self):
        """R70 R72 R73 R80 R87 R93 R94: credit is not used on instalments not yet due."""
        stock(self.store, "WIDGET", 6)
        record_payment(self.store, "C-STD", 500)
        first = ship_and_invoice(
            self.store, place_order(self.store, "C-STD", [("WIDGET", 2)]).id, {1: 2})
        self.assertEqual(first.balance, 2500)
        rows = create_plan(self.store, first.number, 2)
        self.assertEqual([item["amount"] for item in rows], [1250, 1250])
        self.on(date(2024, 3, 5))
        second = ship_and_invoice(
            self.store, place_order(self.store, "C-STD", [("WIDGET", 4)]).id, {1: 4})
        payment = record_payment(self.store, "C-STD", 5880)
        self.assertEqual((payment.allocations, second.status),
                         ([[second.number, 5880]], "paid"))
        self.on(date(2024, 3, 6))
        record = create_return(self.store, second.number, {1: 2})
        standard = self.customer("C-STD")
        self.assertEqual((record.refund_total, standard.account_credit), (2100, 2100))
        payment = apply_account_credit(self.store, "C-STD")
        self.assertEqual((payment.allocations, standard.account_credit),
                         ([[first.number, 2100]], 0))
        self.assertEqual(self.opens(first), [0, 400])
        self.on(date(2024, 5, 10))
        self.assertEqual(charge_late_fees(self.store), [(first.number, 2, 8)])
        self.assertEqual(aged_receivables(self.store),
                         [aging("C-STD", d1_30=408, total=408)])

    def test_loyalty_redeemed_on_a_plan_and_earned_at_the_end(self):
        """R74 R76 R19 R63 R92 R93: redemption, fee, final settlement."""
        stock(self.store, "WIDGET", 12)
        order = place_order(self.store, "C-GOLD", [("WIDGET", 12)])
        invoice = ship_and_invoice(self.store, order.id, {1: 12})
        create_plan(self.store, invoice.number, 2)
        gold = self.customer("C-GOLD")
        gold.loyalty_credit = 1000
        redeem_loyalty(self.store, invoice.number, 1000)
        self.assertEqual(self.opens(invoice), [5912, 6912])
        self.on(date(2024, 4, 1))
        self.assertEqual(charge_late_fees(self.store), [(invoice.number, 1, 118)])
        record_payment(self.store, "C-GOLD", 12942)
        self.assertEqual((invoice.status, invoice.paid_on, gold.loyalty_credit),
                         ("paid", date(2024, 4, 1), 174))

    def test_save_and_load_in_the_middle_of_a_plan(self):
        """R85 R92 R93 R94 R87: a reloaded store finishes the plan identically."""
        stock(self.store, "WIDGET", 6)
        first = ship_and_invoice(
            self.store, place_order(self.store, "C-STD", [("WIDGET", 4)]).id, {1: 4})
        create_plan(self.store, first.number, 3, interval_days=20)
        second = ship_and_invoice(
            self.store, place_order(self.store, "C-STD", [("WIDGET", 2)]).id, {1: 2})
        self.on(date(2024, 4, 2))
        charge_late_fees(self.store)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "store.json")
        self.store.save(path)
        loaded = Store.load(path, Clock(self.store.today))
        for each in (self.store, loaded):
            self.assertEqual(each.invoice(first.number).balance, 5919)
            payment = record_payment(each, "C-STD", 5500)
            self.assertEqual(payment.allocations,
                             [[first.number, 2500], [second.number, 3000]])
            each.clock.set(date(2024, 5, 12))
            self.assertEqual(charge_late_fees(each),
                             [(first.number, 2, 29), (first.number, 3, 39)])
            self.assertEqual(aged_receivables(each),
                             [aging("C-STD", d1_30=3487, total=3487)])
        self.assertEqual(loaded.to_dict(), self.store.to_dict())


class InstalmentCliTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "shop.json")
        self.today = "2024-03-01"
        self.ok("init")
        self.ok("add-warehouse", "MAIN", "--priority", "1")
        self.ok("add-region", "DOM", "--rate", "standard=2000")
        self.ok("add-product", "WIDGET", "Widget", "--cost", "4.00", "--weight", "500",
                "--volume", "1000")
        self.ok("set-price", "WIDGET", "10.00", "--from", "2024-01-01")
        self.ok("add-customer", "C-1", "Plan account", "--credit-limit", "5000")
        self.ok("receive", "WIDGET", "MAIN", "10")
        self.ok("order", "C-1", "WIDGET=2")
        self.ok("ship", "SO-000001")

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        code = main(["--store", self.path, "--today", self.today] + list(args), out, err)
        return code, out.getvalue(), err.getvalue()

    def ok(self, *args):
        code, out, err = self.run_cli(*args)
        self.assertEqual((code, err), (0, ""), args)
        return out

    def load(self):
        return Store.load(self.path, Clock(date.fromisoformat(self.today)))

    def file_bytes(self):
        with open(self.path, "rb") as handle:
            return handle.read()

    def test_r90_plan_command_prints_the_schedule(self):
        self.assertEqual(
            self.ok("plan", "INV-2024-0001", "3"),
            "INV-2024-0001 1 due 2024-03-31 USD 10.00\n"
            "INV-2024-0001 2 due 2024-04-30 USD 10.00\n"
            "INV-2024-0001 3 due 2024-05-30 USD 10.00\n",
        )
        self.assertEqual(len(plan_status(self.load(), "INV-2024-0001")), 3)

    def test_r90_plan_interval_option(self):
        self.assertEqual(
            self.ok("plan", "INV-2024-0001", "2", "--interval", "14"),
            "INV-2024-0001 1 due 2024-03-31 USD 15.00\n"
            "INV-2024-0001 2 due 2024-04-14 USD 15.00\n",
        )

    def test_r90_tick_charges_late_fees(self):
        self.ok("plan", "INV-2024-0001", "3")
        self.assertEqual(self.ok("tick"), "expired 0 quotes and 0 reservations\n")
        self.today = "2024-04-01"
        self.assertEqual(self.ok("tick"),
                         "expired 0 quotes and 0 reservations\n"
                         "charged 1 late fees USD 0.20\n")
        self.assertEqual(self.ok("tick"), "expired 0 quotes and 0 reservations\n")
        self.assertEqual(self.load().invoice("INV-2024-0001").balance, 3020)
        self.today = "2024-06-01"
        self.assertEqual(self.ok("tick"),
                         "expired 0 quotes and 0 reservations\n"
                         "charged 2 late fees USD 0.40\n")

    def test_r90_schedule_and_aging_reports(self):
        self.assertEqual(self.ok("report", "schedule"), "")
        self.ok("plan", "INV-2024-0001", "3")
        self.today = "2024-04-01"
        self.ok("tick")
        self.assertEqual(
            self.ok("report", "schedule"),
            "2024-03-31 INV-2024-0001 1 open=USD 10.20 late_fee=USD 0.20\n"
            "2024-04-30 INV-2024-0001 2 open=USD 10.00 late_fee=USD 0.00\n"
            "2024-05-30 INV-2024-0001 3 open=USD 10.00 late_fee=USD 0.00\n",
        )
        self.assertEqual(self.ok("report", "aging"),
                         "C-1 current=USD 20.00 d1_30=USD 10.20 d31_60=USD 0.00 "
                         "d61_90=USD 0.00 over_90=USD 0.00 total=USD 30.20\n")
        self.assertEqual(self.ok("pay", "C-1", "10.20"),
                         "INV-2024-0001 paid USD 10.20\n")
        self.assertEqual(
            self.ok("report", "schedule"),
            "2024-04-30 INV-2024-0001 2 open=USD 10.00 late_fee=USD 0.00\n"
            "2024-05-30 INV-2024-0001 3 open=USD 10.00 late_fee=USD 0.00\n",
        )

    def test_r90_pay_collects_what_is_due_first(self):
        self.ok("plan", "INV-2024-0001", "3")
        self.ok("order", "C-1", "WIDGET=4")
        self.ok("ship", "SO-000002")
        self.today = "2024-03-20"
        self.assertEqual(self.ok("pay", "C-1", "20"), "INV-2024-0002 paid USD 20.00\n")
        self.today = "2024-03-31"
        self.assertEqual(self.ok("pay", "C-1", "60"),
                         "INV-2024-0001 paid USD 21.20\nINV-2024-0002 paid USD 38.80\n")

    def test_r90_plan_errors_leave_the_file_unchanged(self):
        self.ok("plan", "INV-2024-0001", "3")
        self.ok("order", "C-1", "WIDGET=1")
        self.ok("ship", "SO-000002")
        self.ok("pay", "C-1", "45.60")
        before = self.file_bytes()
        for args in (("plan", "INV-2024-0001", "2"),
                     ("plan", "INV-2024-0002", "2"),
                     ("plan", "INV-2024-0009", "2")):
            code, out, err = self.run_cli(*args)
            self.assertEqual((code, out), (2, ""), args)
            self.assertTrue(err.startswith("error: "), args)
        self.assertEqual(self.file_bytes(), before)


if __name__ == "__main__":
    unittest.main()
