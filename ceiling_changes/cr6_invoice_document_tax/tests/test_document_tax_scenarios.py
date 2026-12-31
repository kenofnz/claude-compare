"""End-to-end document-tax scenarios; each crosses four or more modules to the cent."""

import io
import os
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import cancel, place_order, ship, ship_available
from workshop.quotes import accept_quote, convert_quote, create_quote, send_quote
from workshop.reports import aged_receivables, sales_by_period, tax_report
from workshop.returns import create_return
from workshop.store import Store

from .support import add_customer, add_promo, make_store, ship_and_invoice, stock

BASKET = [("WIDGET", 3), ("GADGET", 2)]


def taxes(invoice):
    return [(line.taxable, line.tax) for line in invoice.lines]


def cell(period, tax_class, taxable, tax):
    return {"period": period, "tax_class": tax_class, "taxable": taxable, "tax": tax}


class DocumentTaxScenarios(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        add_customer(self.store, "C-DOC", region="DOC")
        for sku in ("WIDGET", "GADGET", "TEA"):
            stock(self.store, sku, 20)

    def customer(self, customer_id):
        return self.store.customers.get(customer_id)

    def test_four_invoices_payment_return_and_reports(self):
        """R31 R67 R68 R71 R79 R80 R89 R16 R91 R94: an order billed unit by unit."""
        order = place_order(self.store, "C-DOC", BASKET)
        invoices = [ship_and_invoice(self.store, order.id, quantities)
                    for quantities in ({1: 1}, {1: 1}, {1: 1}, {2: 2})]
        self.assertEqual([invoice.total for invoice in invoices],
                         [1278, 1277, 1277, 6016])
        self.assertEqual(credit_exposure(self.store, "C-DOC"), 9848)
        payment = record_payment(self.store, "C-DOC", 9848)
        self.assertEqual((payment.to_credit, [invoice.status for invoice in invoices]),
                         (0, ["paid"] * 4))
        record = create_return(self.store, invoices[3].number, {2: 1})
        self.assertEqual((record.lines[0].taxable, record.lines[0].tax, record.fee,
                          record.refund_total), (2599, 214, 390, 2423))
        self.assertEqual(self.customer("C-DOC").account_credit, 2423)
        self.assertEqual(tax_report(self.store), [cell("2024-03", "standard", 6499, 536)])
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 8198, "shipping": 900, "tax": 536,
              "credits": 2209, "net_sales": 6889, "cogs": 2400, "margin": 4489}],
        )

    def test_inclusive_region_two_invoices_and_a_faulty_return(self):
        """R32 R34 R67 R68 R79 R81 R16 R92 R94: contained tax per document."""
        add_customer(self.store, "C-ID", region="INCDOC")
        order = place_order(self.store, "C-ID",
                            [("WIDGET", 2), ("GADGET", 3), ("TEA", 3)])
        first = ship_and_invoice(self.store, order.id, {1: 1, 2: 1, 3: 1})
        second = ship_and_invoice(self.store, order.id, {1: 1, 2: 2, 3: 2})
        self.assertEqual((taxes(first), taxes(second)),
                         ([(834, 167), (2166, 433), (761, 38)],
                          [(832, 167), (4332, 866), (1522, 76)]))
        self.assertEqual((first.total, second.total, order.total), (4736, 8358, 13094))
        record = create_return(self.store, second.number, {2: 1}, reason="faulty")
        self.assertEqual((record.lines[0].taxable, record.lines[0].tax, record.shipping,
                          record.shipping_tax, record.refund_total),
                         (2166, 433, 94, 19, 2712))
        self.assertEqual(credit_exposure(self.store, "C-ID"), 10382)
        self.assertEqual(tax_report(self.store),
                         [cell("2024-03", "reduced", 2283, 114),
                          cell("2024-03", "standard", 6654, 1331)])

    def test_quoted_gold_order_with_promo(self):
        """R19 R24 R26 R31 R50 R67 R74 R91: locked discounts, tax per invoice."""
        add_customer(self.store, "C-DG", region="DOC", tier="gold")
        add_promo(self.store, "SAVE10")
        quote = create_quote(self.store, "C-DG", [("WIDGET", 3), ("WIDGET", 2)],
                             ["SAVE10"])
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        self.store.customers.set_tier("C-DG", "standard")
        self.store.clock.advance(5)
        order = convert_quote(self.store, quote.id)
        self.assertEqual(([(line.net, line.tax) for line in order.lines], order.total),
                         ([(2430, 200), (1620, 134)], 5358))
        first = ship_and_invoice(self.store, order.id, {1: 1})
        second = ship_and_invoice(self.store, order.id, {1: 2, 2: 2})
        self.assertEqual((taxes(first), first.total), ([(810, 67)], 1072))
        self.assertEqual((taxes(second), second.total),
                         ([(1620, 134), (1620, 133)], 4286))
        self.assertEqual(first.total + second.total, order.total)
        self.store.customers.set_tier("C-DG", "gold")
        record_payment(self.store, "C-DG", 5358)
        self.assertEqual(self.customer("C-DG").loyalty_credit, 81)

    def test_closed_order_bills_what_was_shipped(self):
        """R16 R57 R59 R67 R68 R87 R91: remainder cancelled between ship and invoice."""
        order = place_order(self.store, "C-DOC", BASKET)
        first = ship_and_invoice(self.store, order.id, {1: 2})
        shipment = ship(self.store, order.id, "MAIN", {2: 1})
        cancel(self.store, order.id)
        self.assertEqual((order.status, credit_exposure(self.store, "C-DOC")),
                         ("closed", 5562))
        second = invoice_shipment(self.store, shipment.id)
        self.assertEqual((first.total, taxes(second), second.total),
                         (2555, [(2599, 214)], 3007))
        self.assertEqual(credit_exposure(self.store, "C-DOC"), 5562)
        self.assertEqual(
            aged_receivables(self.store),
            [{"customer": "C-DOC", "current": 5562, "d1_30": 0, "d31_60": 0,
              "d61_90": 0, "over_90": 0, "total": 5562}],
        )
        self.assertEqual(tax_report(self.store), [cell("2024-03", "standard", 5139, 423)])
        self.assertEqual(self.store.inventory.available("GADGET", "MAIN", self.store.today),
                         19)

    def test_three_tax_classes_from_two_warehouses(self):
        """R29 R31 R37 R58 R67 R68 R91 R94: one invoice per warehouse."""
        store = make_store()
        add_customer(store, "C-DOC", region="DOC")
        stock(store, "WIDGET", 2)
        stock(store, "TEA", 4)
        stock(store, "WIDGET", 1, "EAST")
        stock(store, "BOOK", 2, "EAST")
        order = place_order(store, "C-DOC", [("WIDGET", 3), ("TEA", 4), ("BOOK", 2)])
        self.assertEqual(([line.tax for line in order.lines], order.total),
                         ([248, 160, 0], 10578))
        shipments = ship_available(store, order.id)
        first, second = [invoice_shipment(store, shipment.id) for shipment in shipments]
        self.assertEqual((taxes(first), first.shipping, first.shipping_tax, first.total),
                         ([(2000, 165), (3196, 160)], 600, 49, 6170))
        self.assertEqual((taxes(second), second.shipping, second.shipping_tax,
                          second.total), ([(1000, 83), (3000, 0)], 300, 25, 4408))
        self.assertEqual(tax_report(store),
                         [cell("2024-03", "reduced", 3196, 160),
                          cell("2024-03", "standard", 3900, 322),
                          cell("2024-03", "zero", 3000, 0)])
        self.assertEqual(credit_exposure(store, "C-DOC"), 10578)

    def test_exemption_expiring_between_order_and_invoices(self):
        """R15 R33 R52 R67 R16 R93 R94: exempt order stays exempt, new order is taxed."""
        add_customer(self.store, "C-EX", region="DOC", tax_exempt=True,
                     exemption_expiry=date(2024, 3, 5))
        exempt = place_order(self.store, "C-EX", BASKET)
        self.store.clock.set(date(2024, 3, 10))
        taxed = place_order(self.store, "C-EX", BASKET)
        self.assertEqual((exempt.total, taxed.total), (9098, 9848))
        one = ship_and_invoice(self.store, exempt.id, {1: 1, 2: 1})
        two = ship_and_invoice(self.store, taxed.id, {1: 1, 2: 1})
        self.assertEqual((taxes(one), one.total, taxes(two), two.total),
                         ([(1000, 0), (2599, 0)], 3959, [(1000, 83), (2599, 214)], 4286))
        self.assertEqual(credit_exposure(self.store, "C-EX"), 18946)
        three = ship_and_invoice(self.store, exempt.id, {1: 2, 2: 1})
        four = ship_and_invoice(self.store, taxed.id, {1: 2, 2: 1})
        self.assertEqual((three.total, taxes(four), four.total),
                         (5139, [(2000, 165), (2599, 214)], 5562))
        self.assertEqual(tax_report(self.store),
                         [cell("2024-03", "standard", 18196, 750)])

    def test_silver_customer_pays_and_returns_across_months(self):
        """R19 R67 R74 R75 R79 R80 R82 R89 R91 R94: loyalty and credits by month."""
        add_customer(self.store, "C-DSIL", region="DOC", tier="silver")
        order = place_order(self.store, "C-DSIL", [("GADGET", 2), ("WIDGET", 1)])
        invoices = [ship_and_invoice(self.store, order.id, quantities)
                    for quantities in ({1: 1}, {1: 1}, {2: 1})]
        self.assertEqual([invoice.total for invoice in invoices], [2998, 2996, 1354])
        record_payment(self.store, "C-DSIL", 7348)
        silver = self.customer("C-DSIL")
        self.assertEqual(silver.loyalty_credit, 60)
        self.store.clock.set(date(2024, 4, 2))
        record = create_return(self.store, invoices[2].number, {2: 1}, reason="faulty")
        self.assertEqual((record.shipping, record.shipping_tax, record.refund_total),
                         (300, 25, 1354))
        self.assertEqual((silver.loyalty_credit, silver.account_credit), (50, 1354))
        self.assertEqual(tax_report(self.store),
                         [cell("2024-03", "standard", 6788, 560),
                          cell("2024-04", "standard", -1250, -104)])
        self.assertEqual([(row["period"], row["tax"])
                          for row in sales_by_period(self.store)],
                         [("2024-03", 560), ("2024-04", -104)])

    def test_save_and_load_between_document_invoices(self):
        """R85 R67 R16 R79 R91 R94: a reloaded store bills the rest identically."""
        order = place_order(self.store, "C-DOC", BASKET)
        ship_and_invoice(self.store, order.id, {1: 1, 2: 1})
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "store.json")
        self.store.save(path)
        loaded = Store.load(path, Clock(self.store.today))
        for each in (self.store, loaded):
            second = ship_and_invoice(each, order.id, {1: 2, 2: 1})
            self.assertEqual((taxes(second), second.total),
                             ([(2000, 165), (2599, 214)], 5562))
            record = create_return(each, second.number, {1: 1})
            self.assertEqual((record.lines[0].tax, record.refund_total), (83, 933))
            self.assertEqual(credit_exposure(each, "C-DOC"), 8915)
            self.assertEqual(tax_report(each), [cell("2024-03", "standard", 8098, 667)])
        self.assertEqual(loaded.to_dict(), self.store.to_dict())


class DocumentTaxCliTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "shop.json")
        self.today = "2024-03-01"
        self.ok("init")
        self.ok("add-warehouse", "MAIN", "--priority", "1")
        self.ok("add-region", "DOC", "--rate", "standard=825", "--rate", "reduced=500",
                "--rounding", "document")
        self.ok("add-product", "WIDGET", "Widget", "--cost", "4.00", "--weight", "500")
        self.ok("add-product", "GADGET", "Gadget", "--cost", "12.00", "--weight", "1200")
        self.ok("add-product", "TEA", "Tea", "--cost", "3.00", "--weight", "100",
                "--tax-class", "reduced")
        self.ok("set-price", "WIDGET", "10.00", "--from", "2024-01-01")
        self.ok("set-price", "GADGET", "25.99", "--from", "2024-01-01")
        self.ok("set-price", "TEA", "7.99", "--from", "2024-01-01")
        self.ok("add-customer", "C-1", "Document region", "--region", "DOC",
                "--credit-limit", "5000")
        for sku in ("WIDGET", "GADGET", "TEA"):
            self.ok("receive", sku, "MAIN", "10")

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        code = main(["--store", self.path, "--today", self.today] + list(args), out, err)
        return code, out.getvalue(), err.getvalue()

    def ok(self, *args):
        code, out, err = self.run_cli(*args)
        self.assertEqual((code, err), (0, ""), args)
        return out

    def file_bytes(self):
        with open(self.path, "rb") as handle:
            return handle.read()

    def test_r90_partial_shipments_are_invoiced_with_document_tax(self):
        self.assertEqual(self.ok("order", "C-1", "WIDGET=3", "GADGET=2"),
                         "order SO-000001 confirmed total USD 98.48\n")
        totals = []
        for lines in (["1=1"], ["1=1"], ["1=1"], ["2=2"]):
            out = self.ok("ship", "SO-000001", *lines, "--warehouse", "MAIN")
            totals.append(out.rsplit(" total ", 1)[1])
        self.assertEqual(totals, ["USD 12.78\n", "USD 12.77\n", "USD 12.77\n",
                                  "USD 60.16\n"])

    def test_r90_tax_report(self):
        self.assertEqual(self.ok("report", "tax"), "")
        self.ok("order", "C-1", "WIDGET=2", "TEA=3")
        self.ok("ship", "SO-000001", "1=1", "2=1", "--warehouse", "MAIN")
        self.assertEqual(self.ok("report", "tax"),
                         "2024-03 reduced taxable=USD 7.99 tax=USD 0.40\n"
                         "2024-03 standard taxable=USD 13.60 tax=USD 1.13\n")
        self.today = "2024-04-02"
        self.ok("ship", "SO-000001")
        self.ok("return", "INV-2024-0001", "1=1", "--reason", "faulty")
        self.assertEqual(self.ok("report", "tax"),
                         "2024-03 reduced taxable=USD 7.99 tax=USD 0.40\n"
                         "2024-03 standard taxable=USD 13.60 tax=USD 1.13\n"
                         "2024-04 reduced taxable=USD 15.98 tax=USD 0.80\n"
                         "2024-04 standard taxable=USD 3.60 tax=USD 0.28\n")

    def test_r90_tax_report_does_not_save(self):
        self.ok("order", "C-1", "WIDGET=2", "TEA=3")
        self.ok("ship", "SO-000001")
        before = self.file_bytes()
        os.chmod(self.path, 0o444)
        self.addCleanup(os.chmod, self.path, 0o644)
        self.assertEqual(self.ok("report", "tax"),
                         "2024-03 reduced taxable=USD 23.97 tax=USD 1.20\n"
                         "2024-03 standard taxable=USD 29.00 tax=USD 2.39\n")
        self.assertEqual(self.file_bytes(), before)


if __name__ == "__main__":
    unittest.main()
