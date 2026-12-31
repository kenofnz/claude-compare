"""End-to-end deposit scenarios; each crosses four or more modules to the cent."""

import io
import os
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.errors import InvalidStateError
from workshop.inventory import receive_stock
from workshop.invoicing import (
    apply_account_credit,
    deposit_status,
    invoice_shipment,
    record_deposit,
    record_payment,
)
from workshop.orders import cancel, place_order, ship, ship_available
from workshop.quotes import accept_quote, convert_quote, create_quote, send_quote
from workshop.reports import aged_receivables, sales_by_period, stock_valuation
from workshop.returns import create_return
from workshop.store import Store

from .support import add_customer, add_promo, make_store, ship_and_invoice, stock


def status(required=0, received=0, applied=0, refunded=0, held=0):
    return {"required": required, "received": received, "applied": applied,
            "refunded": refunded, "held": held}


def aging_row(customer, **amounts):
    row = {"customer": customer, "current": 0, "d1_30": 0, "d31_60": 0,
           "d61_90": 0, "over_90": 0, "total": 0, "deposits": 0}
    row.update(amounts)
    return row


class DepositScenarios(unittest.TestCase):
    def setUp(self):
        self.store = make_store()

    def customer(self, customer_id):
        return self.store.customers.get(customer_id)

    def test_quote_deposit_partial_invoices_return_and_loyalty(self):
        """R50 R92 R94 R16 R74 R75 R79 R80 R70: deposit across two invoices."""
        add_promo(self.store, "SAVE10")
        stock(self.store, "GADGET", 3)
        quote = create_quote(self.store, "C-SIL", [("GADGET", 3)], ["SAVE10"])
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        self.store.clock.advance(3)
        order = convert_quote(self.store, quote.id)
        self.assertEqual(order.total, 9079)
        record_deposit(self.store, order.id, 7000)
        self.assertEqual(credit_exposure(self.store, "C-SIL"), 2079)

        first = ship_and_invoice(self.store, order.id, {1: 2})
        silver = self.customer("C-SIL")
        self.assertEqual((first.total, first.paid, first.status), (6053, 6053, "paid"))
        self.assertEqual(silver.loyalty_credit, 44)
        self.assertEqual(deposit_status(self.store, order.id),
                         status(received=7000, applied=6053, held=947))

        second = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((second.total, second.paid, second.balance), (3026, 947, 2079))
        self.assertEqual(credit_exposure(self.store, "C-SIL"), 2079)

        record = create_return(self.store, first.number, {1: 1})
        self.assertEqual((record.fee, record.refund_total), (333, 2334))
        self.assertEqual((silver.account_credit, silver.loyalty_credit), (2334, 22))
        apply_account_credit(self.store, "C-SIL")
        self.assertEqual((second.status, silver.account_credit, silver.loyalty_credit),
                         ("paid", 255, 44))
        self.assertEqual(credit_exposure(self.store, "C-SIL"), -255)
        self.assertEqual(self.store.payments["PAY-000001"].allocations,
                         [[first.number, 6053], [second.number, 947]])
        self.assertEqual(self.store.inventory.on_hand("GADGET", "MAIN"), 1)

    def test_deposit_releases_hold_then_backorder_and_two_invoices(self):
        """R53 R54 R55 R38 R39 R67 R68 R92 R94 R16: release by deposit."""
        add_customer(self.store, "C-LIM", credit_limit=3000)
        stock(self.store, "WIDGET", 3)
        order = place_order(self.store, "C-LIM", [("WIDGET", 4)])
        self.assertEqual((order.status, order.total), ("on_hold", 5880))
        self.assertEqual(self.store.inventory.reserved_for(order.id), 0)
        record_deposit(self.store, order.id, 2880)
        self.assertEqual(order.status, "confirmed")
        self.assertEqual((self.store.inventory.reserved_for(order.id),
                          self.store.inventory.backordered(order.id)), (3, 1))
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 3000)

        shipments = ship_available(self.store, order.id)
        self.assertEqual(len(shipments), 1)
        first = invoice_shipment(self.store, shipments[0].id)
        self.assertEqual((first.total, first.paid, first.balance), (4410, 2880, 1530))
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 3000)

        receive_stock(self.store, "WIDGET", "MAIN", 1)
        second = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((second.total, second.paid, second.balance), (1470, 0, 1470))
        payment = record_payment(self.store, "C-LIM", 3000)
        self.assertEqual(payment.allocations,
                         [[first.number, 1530], [second.number, 1470]])
        self.assertEqual((first.status, second.status, payment.to_credit),
                         ("paid", "paid", 0))
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 0)

    def test_close_refunds_remainder_which_pays_the_next_invoice(self):
        """R59 R95 R94 R70 R16 R87: partial shipment, close, refund, re-use."""
        stock(self.store, "GADGET", 3)
        stock(self.store, "WIDGET", 2)
        order = place_order(self.store, "C-STD", [("GADGET", 3)])
        record_deposit(self.store, order.id, 5000)
        first = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((first.total, first.status), (3479, "paid"))
        cancel(self.store, order.id)
        standard = self.customer("C-STD")
        self.assertEqual((order.status, order.lines[0].qty_cancelled), ("closed", 2))
        self.assertEqual(standard.account_credit, 1521)
        self.assertEqual(self.store.inventory.available("GADGET", "MAIN", self.store.today), 2)
        self.assertEqual(credit_exposure(self.store, "C-STD"), -1521)

        later = place_order(self.store, "C-STD", [("WIDGET", 2)])
        second = ship_and_invoice(self.store, later.id, {1: 2})
        self.assertEqual((second.total, second.paid, second.balance), (3000, 1521, 1479))
        self.assertEqual(standard.account_credit, 0)
        self.assertEqual(aged_receivables(self.store),
                         [aging_row("C-STD", current=1479, total=1479)])
        self.assertEqual(credit_exposure(self.store, "C-STD"), 1479)
        self.assertEqual([payment.method for payment in self.store.payments.values()],
                         ["deposit", "account_credit"])

    def test_required_deposit_on_express_order_in_tax_inclusive_region(self):
        """R32 R34 R64 R91 R96 R94 R89: requirement from an inclusive total."""
        add_customer(self.store, "C-INC", region="INC", deposit_bps=3000)
        stock(self.store, "WIDGET", 2)
        order = place_order(self.store, "C-INC", [("WIDGET", 2)],
                            shipping_method="express")
        self.assertEqual((order.lines[0].taxable, order.lines[0].tax,
                          order.shipping_charge, order.shipping_tax, order.total),
                         (1667, 333, 625, 125, 2750))
        self.assertEqual(deposit_status(self.store, order.id), status(required=825))
        with self.assertRaises(InvalidStateError):
            ship(self.store, order.id, "MAIN", {1: 2})
        record_deposit(self.store, order.id, 825)
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual((invoice.total, invoice.paid, invoice.balance), (2750, 825, 1925))
        record_payment(self.store, "C-INC", 1925)
        self.assertEqual(invoice.status, "paid")
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 1667, "shipping": 625, "tax": 458,
              "credits": 0, "net_sales": 2292, "cogs": 800, "margin": 1492}],
        )
        self.assertEqual(credit_exposure(self.store, "C-INC"), 0)

    def test_two_deposits_document_rounding_and_aging(self):
        """R31 R67 R68 R92 R94 R87: oldest deposit first over prorated invoices."""
        add_customer(self.store, "C-DOC", region="DOC")
        stock(self.store, "WIDGET", 3)
        stock(self.store, "TEA", 4)
        order = place_order(self.store, "C-DOC", [("WIDGET", 3), ("TEA", 4)])
        self.assertEqual(([line.tax for line in order.lines], order.shipping_charge,
                          order.shipping_tax, order.total), ([248, 160], 900, 74, 7578))
        older = record_deposit(self.store, order.id, 1000)
        newer = record_deposit(self.store, order.id, 2500)
        first = ship_and_invoice(self.store, order.id, {1: 2, 2: 1})
        self.assertEqual(
            ([(line.taxable, line.tax) for line in first.lines], first.shipping,
             first.shipping_tax, first.total, first.status),
            ([(2000, 165), (799, 40)], 386, 32, 3422, "paid"),
        )
        self.assertEqual(deposit_status(self.store, order.id)["held"], 78)
        self.store.clock.advance(10)
        second = ship_and_invoice(self.store, order.id, {1: 1, 2: 3})
        self.assertEqual((second.total, second.paid, second.balance), (4156, 78, 4078))
        self.assertEqual(older.allocations, [[first.number, 1000]])
        self.assertEqual(newer.allocations, [[first.number, 2422], [second.number, 78]])
        self.assertEqual(credit_exposure(self.store, "C-DOC"), 4078)
        self.store.clock.advance(45)
        self.assertEqual(aged_receivables(self.store),
                         [aging_row("C-DOC", d1_30=4078, total=4078)])

    def test_faulty_return_on_invoice_partly_paid_by_deposit(self):
        """R73 R79 R81 R94 R16 R89: the credit note reduces the balance first."""
        stock(self.store, "WIDGET", 4)
        order = place_order(self.store, "C-STD", [("WIDGET", 4)])
        record_deposit(self.store, order.id, 2000)
        invoice = ship_and_invoice(self.store, order.id, {1: 4})
        self.assertEqual((invoice.total, invoice.balance), (5880, 3880))
        self.store.clock.advance(5)
        record = create_return(self.store, invoice.number, {1: 2}, reason="faulty")
        self.assertEqual((record.shipping, record.shipping_tax, record.fee,
                          record.refund_total), (450, 90, 0, 2940))
        self.assertEqual((invoice.balance, self.customer("C-STD").account_credit),
                         (940, 0))
        self.assertEqual(credit_exposure(self.store, "C-STD"), 940)
        record_payment(self.store, "C-STD", 940)
        self.assertEqual(invoice.status, "paid")
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 4000, "shipping": 900, "tax": 490,
              "credits": 2450, "net_sales": 2450, "cogs": 1600, "margin": 850}],
        )
        self.assertEqual(deposit_status(self.store, order.id),
                         status(received=2000, applied=2000))

    def test_deposits_release_two_held_orders_in_turn(self):
        """R16 R17 R53 R54 R92 R94 R87: review order and exposure with deposits."""
        add_customer(self.store, "C-LIM", credit_limit=6000)
        stock(self.store, "WIDGET", 6)
        stock(self.store, "GADGET", 1)
        first = place_order(self.store, "C-LIM", [("WIDGET", 4)])
        second = place_order(self.store, "C-LIM", [("WIDGET", 2)])
        third = place_order(self.store, "C-LIM", [("GADGET", 1)])
        self.assertEqual([order.status for order in (first, second, third)],
                         ["confirmed", "on_hold", "on_hold"])
        self.assertEqual((first.total, second.total, third.total), (5880, 3000, 4199))
        record_deposit(self.store, first.id, 2880)
        self.assertEqual([order.status for order in (first, second, third)],
                         ["confirmed", "confirmed", "on_hold"])
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 6000)
        record_deposit(self.store, third.id, 4199)
        self.assertEqual(third.status, "confirmed")
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 6000)
        self.assertEqual(aged_receivables(self.store),
                         [aging_row("C-LIM", deposits=7079)])

        invoices = [ship_and_invoice(self.store, order.id, quantities)
                    for order, quantities in
                    ((first, {1: 4}), (second, {1: 2}), (third, {1: 1}))]
        self.assertEqual([(invoice.paid, invoice.balance, invoice.status)
                          for invoice in invoices],
                         [(2880, 3000, "open"), (0, 3000, "open"), (4199, 0, "paid")])
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 6000)
        self.assertEqual(aged_receivables(self.store),
                         [aging_row("C-LIM", current=6000, total=6000)])

    def test_gold_order_prepaid_then_unwanted_return(self):
        """R12 R19 R63 R74 R75 R80 R82 R88 R89 R94: full prepayment and a return."""
        stock(self.store, "WIDGET", 12)
        order = place_order(self.store, "C-GOLD", [("WIDGET", 12)])
        self.assertEqual((order.lines[0].net, order.lines[0].tax, order.shipping_charge,
                          order.total), (9720, 1944, 1800, 13824))
        record_deposit(self.store, order.id, 13824)
        self.assertEqual(credit_exposure(self.store, "C-GOLD"), 0)
        invoice = ship_and_invoice(self.store, order.id, {1: 12})
        gold = self.customer("C-GOLD")
        self.assertEqual((invoice.status, gold.loyalty_credit), ("paid", 194))
        self.store.clock.advance(20)
        record = create_return(self.store, invoice.number, {1: 5})
        self.assertEqual((record.lines[0].taxable, record.lines[0].tax, record.fee,
                          record.refund_total), (4050, 810, 608, 4252))
        self.assertEqual((gold.account_credit, gold.loyalty_credit), (4252, 113))
        self.assertEqual(credit_exposure(self.store, "C-GOLD"), -4252)
        self.assertEqual(stock_valuation(self.store)["total"], 2000)
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 9720, "shipping": 1800, "tax": 1494,
              "credits": 3442, "net_sales": 8078, "cogs": 2800, "margin": 5278}],
        )
        self.assertEqual(deposit_status(self.store, order.id),
                         status(received=13824, applied=13824))

    def test_save_and_load_in_the_middle_of_a_deposit_flow(self):
        """R85 R92 R94 R95 R59 R70: a reloaded store finishes the flow identically."""
        stock(self.store, "GADGET", 3)
        stock(self.store, "WIDGET", 2)
        order = place_order(self.store, "C-STD", [("GADGET", 3)])
        record_deposit(self.store, order.id, 2000)
        record_deposit(self.store, order.id, 4000)
        ship_and_invoice(self.store, order.id, {1: 1})
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "store.json")
        self.store.save(path)
        loaded = Store.load(path, Clock(self.store.today))
        for each in (self.store, loaded):
            each.clock.advance(2)
            second = ship_and_invoice(each, order.id, {1: 1})
            self.assertEqual((second.total, second.paid, second.balance), (3478, 2521, 957))
            cancel(each, order.id)
            self.assertEqual(deposit_status(each, order.id),
                             status(received=6000, applied=6000))
            self.assertEqual(each.payments["PAY-000002"].allocations,
                             [["INV-2024-0001", 1479], ["INV-2024-0002", 2521]])
            other = place_order(each, "C-STD", [("WIDGET", 2)])
            record_deposit(each, other.id, 3000)
            cancel(each, other.id)
            self.assertEqual(each.customers.get("C-STD").account_credit, 3000)
            apply_account_credit(each, "C-STD")
            self.assertEqual(each.customers.get("C-STD").account_credit, 2043)
            self.assertEqual(credit_exposure(each, "C-STD"), -2043)
        self.assertEqual(loaded.to_dict(), self.store.to_dict())


class DepositCliTests(unittest.TestCase):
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
        self.ok("add-customer", "C-1", "Plain account", "--credit-limit", "5000")
        self.ok("add-customer", "C-2", "Deposit account", "--credit-limit", "5000",
                "--deposit-bps", "5000")
        self.ok("receive", "WIDGET", "MAIN", "10")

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

    def test_r90_add_customer_deposit_option(self):
        store = self.load()
        self.assertEqual((store.customers.get("C-1").deposit_bps,
                          store.customers.get("C-2").deposit_bps), (0, 5000))
        code, _, err = self.run_cli("add-customer", "C-3", "Bad", "--deposit-bps", "10001")
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("error: "))

    def test_r90_smallest_required_deposit_is_reported(self):
        self.ok("add-customer", "C-3", "Tiny rate", "--credit-limit", "5000",
                "--deposit-bps", "3")
        self.assertEqual(self.ok("order", "C-3", "WIDGET=2"),
                         "order SO-000001 confirmed total USD 30.00\n"
                         "deposit required USD 0.01\n")
        self.ok("add-customer", "C-4", "Rounds to nothing", "--credit-limit", "5000",
                "--deposit-bps", "1")
        self.assertEqual(self.ok("order", "C-4", "WIDGET=2"),
                         "order SO-000002 confirmed total USD 30.00\n")

    def test_r90_order_reports_the_required_deposit(self):
        self.assertEqual(self.ok("order", "C-1", "WIDGET=2"),
                         "order SO-000001 confirmed total USD 30.00\n")
        self.assertEqual(self.ok("order", "C-2", "WIDGET=2"),
                         "order SO-000002 confirmed total USD 30.00\n"
                         "deposit required USD 15.00\n")

    def test_r90_quote_convert_reports_the_required_deposit(self):
        self.ok("quote", "C-2", "WIDGET=4")
        self.ok("quote-send", "Q-000001")
        self.ok("quote-accept", "Q-000001")
        self.assertEqual(self.ok("quote-convert", "Q-000001"),
                         "order SO-000001 confirmed total USD 58.80\n"
                         "deposit required USD 29.40\n")

    def test_r90_deposit_then_ship_flow(self):
        self.ok("order", "C-2", "WIDGET=2")
        before = self.file_bytes()
        code, out, err = self.run_cli("ship", "SO-000001")
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("error: "))
        self.assertEqual(self.file_bytes(), before)
        self.assertEqual(self.ok("deposit", "SO-000001", "10"),
                         "deposit PAY-000001 on SO-000001 USD 10.00 held USD 10.00\n")
        self.assertEqual(self.ok("deposit", "SO-000001", "5.00"),
                         "deposit PAY-000002 on SO-000001 USD 5.00 held USD 15.00\n")
        self.assertEqual(
            self.ok("ship", "SO-000001"),
            "shipment SH-000001 from MAIN: 2 units in 1 parcels, "
            "invoice INV-2024-0001 total USD 30.00\n",
        )
        self.assertEqual(self.ok("report", "aging"),
                         "C-2 current=USD 15.00 d1_30=USD 0.00 d31_60=USD 0.00 "
                         "d61_90=USD 0.00 over_90=USD 0.00 total=USD 15.00 "
                         "deposits=USD 0.00\n")
        self.assertEqual(self.ok("pay", "C-2", "15"), "INV-2024-0001 paid USD 15.00\n")
        store = self.load()
        self.assertEqual(store.invoices["INV-2024-0001"].status, "paid")
        self.assertEqual(store.payments["PAY-000002"].allocations,
                         [["INV-2024-0001", 500]])

    def test_r90_cancel_reports_the_refund_and_aging_shows_deposits(self):
        self.ok("order", "C-1", "WIDGET=4")
        self.assertEqual(self.ok("deposit", "SO-000001", "40.00"),
                         "deposit PAY-000001 on SO-000001 USD 40.00 held USD 40.00\n")
        self.assertEqual(self.ok("report", "aging"),
                         "C-1 current=USD 0.00 d1_30=USD 0.00 d31_60=USD 0.00 "
                         "d61_90=USD 0.00 over_90=USD 0.00 total=USD 0.00 "
                         "deposits=USD 40.00\n")
        self.assertEqual(self.ok("cancel", "SO-000001"),
                         "order SO-000001 cancelled\ndeposit refunded USD 40.00\n")
        self.assertEqual(self.ok("report", "aging"), "")
        self.assertEqual(self.load().customers.get("C-1").account_credit, 4000)

    def test_r90_cancel_without_deposit_prints_one_line(self):
        self.ok("order", "C-1", "WIDGET=4")
        self.ok("deposit", "SO-000001", "58.80")
        self.ok("ship", "SO-000001", "1=1", "--warehouse", "MAIN")
        self.assertEqual(self.ok("cancel", "SO-000001"),
                         "order SO-000001 closed\ndeposit refunded USD 44.10\n")
        self.ok("order", "C-1", "WIDGET=1")
        self.assertEqual(self.ok("cancel", "SO-000002"), "order SO-000002 cancelled\n")

    def test_r90_deposit_errors_leave_the_file_unchanged(self):
        self.ok("order", "C-1", "WIDGET=2")
        before = self.file_bytes()
        for args in (("deposit", "SO-000001", "30.01"),
                     ("deposit", "SO-000001", "abc"),
                     ("deposit", "SO-000001", "0"),
                     ("deposit", "SO-000009", "1")):
            code, out, err = self.run_cli(*args)
            self.assertEqual((code, out), (2, ""), args)
            self.assertTrue(err.startswith("error: "), args)
        self.assertEqual(self.file_bytes(), before)

    def test_r90_deposit_releases_a_held_order_and_is_saved(self):
        self.ok("add-customer", "C-3", "Small account", "--credit-limit", "10")
        self.assertEqual(self.ok("order", "C-3", "WIDGET=2"),
                         "order SO-000001 on_hold total USD 30.00\n")
        self.assertEqual(self.ok("deposit", "SO-000001", "20"),
                         "deposit PAY-000001 on SO-000001 USD 20.00 held USD 20.00\n")
        store = self.load()
        self.assertEqual(store.orders["SO-000001"].status, "confirmed")
        self.assertEqual(store.inventory.reserved_for("SO-000001"), 2)
        store.audit.verify()


if __name__ == "__main__":
    unittest.main()
