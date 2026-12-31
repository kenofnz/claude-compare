"""End-to-end substitution scenarios; each crosses four or more modules to the cent."""

import io
import os
import tempfile
import unittest
from datetime import date

from workshop.catalog import PriceEntry, approve_substitute
from workshop.cli import main
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.errors import ValidationError
from workshop.inventory import receive_stock
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import (
    cancel,
    place_order,
    review_hold,
    ship,
    ship_available,
    substitute_backorder,
)
from workshop.quotes import accept_quote, convert_quote, create_quote, send_quote
from workshop.reports import sales_by_period, stock_valuation, substitution_report
from workshop.returns import create_return
from workshop.store import Store

from .support import add_customer, add_promo, make_store, ship_and_invoice, stock

RED = "WIDGET-RED"


def report_row(order, line_no, ordered_sku, sku, qty, net, qty_shipped=0, cogs=0):
    return {"order": order, "line_no": line_no, "ordered_sku": ordered_sku, "sku": sku,
            "qty": qty, "net": net, "qty_shipped": qty_shipped, "cogs": cogs}


class SubstitutionScenarios(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.inv = self.store.inventory

    def customer(self, customer_id):
        return self.store.customers.get(customer_id)

    def test_invoice_then_substitute_then_pay_and_return(self):
        """R19 R24 R67 R68 R74 R75 R79 R80 R82 R88 R89 R92 R93: the whole cycle."""
        add_promo(self.store, "FIVE", kind="fixed", value=500)
        stock(self.store, "WIDGET", 2)
        order = place_order(self.store, "C-SIL", [("WIDGET", 3)], ["FIVE"])
        self.assertEqual((order.lines[0].net, order.total), (2350, 3900))
        first = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((first.lines[0].discount, first.lines[0].taxable,
                          first.lines[0].tax, first.total), (217, 783, 157, 1300))
        approve_substitute(self.store, "WIDGET", RED)
        stock(self.store, RED, 1, cost=430)
        line = substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual(
            [(each.sku, each.qty, each.tier_discount, each.promo_discount, each.net,
              each.tax) for each in order.lines],
            [("WIDGET", 2, 100, 333, 1567, 313), (RED, 1, 50, 167, 783, 157)],
        )
        second = ship_and_invoice(self.store, order.id, {1: 1, line.line_no: 1})
        self.assertEqual(
            ([(each.sku, each.discount, each.taxable, each.tax) for each in second.lines],
             second.shipping, second.shipping_tax, second.total),
            ([("WIDGET", 216, 784, 156), (RED, 217, 783, 157)], 600, 120, 2600),
        )
        self.assertEqual(first.total + second.total, order.total)
        record_payment(self.store, "C-SIL", 3900)
        silver = self.customer("C-SIL")
        self.assertEqual(silver.loyalty_credit, 24)
        record = create_return(self.store, second.number, {2: 1})
        self.assertEqual((record.fee, record.refund_total, record.restock_value),
                         (117, 823, 430))
        self.assertEqual((silver.account_credit, silver.loyalty_credit), (823, 16))
        self.assertEqual(
            stock_valuation(self.store),
            {"rows": [{"sku": RED, "warehouse": "MAIN", "qty": 1, "value": 430}],
             "total": 430},
        )
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 2350, "shipping": 900, "tax": 493,
              "credits": 666, "net_sales": 2584, "cogs": 800, "margin": 1784}],
        )
        self.assertEqual(substitution_report(self.store),
                         [report_row(order.id, 2, "WIDGET", RED, 1, 783, 1, 430)])

    def test_margin_floor_decides_which_substitute_is_acceptable(self):
        """R19 R27 R41 R40 R52 R89 R91 R92 R93: refused twice, then accepted."""
        stock(self.store, "WIDGET", 1)
        stock(self.store, "GADGET", 3)
        order = place_order(self.store, "C-GOLD", [("WIDGET", 4)])
        self.assertEqual((order.lines[0].net, order.total), (3600, 5400))
        approve_substitute(self.store, "WIDGET", "GADGET")
        approve_substitute(self.store, "WIDGET", RED)
        with self.assertRaises(ValidationError):
            substitute_backorder(self.store, order.id, 1, "GADGET")
        stock(self.store, RED, 2, cost=850)
        with self.assertRaises(ValidationError):
            substitute_backorder(self.store, order.id, 1, RED)
        stock(self.store, RED, 1, cost=400)
        line = substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual(
            [(each.sku, each.qty, each.tier_discount, each.net, each.tax)
             for each in order.lines],
            [("WIDGET", 1, 100, 900, 180), (RED, 3, 300, 2700, 540)],
        )
        invoice = ship_and_invoice(self.store, order.id, {1: 1, line.line_no: 3})
        self.assertEqual((invoice.total, self.inv.on_hand("GADGET")), (5400, 3))
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 3600, "shipping": 900, "tax": 900,
              "credits": 0, "net_sales": 4500, "cogs": 2500, "margin": 2000}],
        )
        self.assertEqual(substitution_report(self.store),
                         [report_row(order.id, 2, "WIDGET", RED, 3, 2700, 3, 2100)])

    def test_two_orders_compete_for_the_substitute(self):
        """R37 R38 R39 R59 R67 R92 R93: partial substitution, cancel, substitute again."""
        first = place_order(self.store, "C-STD", [("WIDGET", 3)])
        second = place_order(self.store, "C-SIL", [("WIDGET", 2)])
        approve_substitute(self.store, "WIDGET", RED)
        stock(self.store, RED, 4)
        in_place = substitute_backorder(self.store, second.id, 1, RED)
        self.assertEqual((in_place.line_no, in_place.sku, in_place.qty), (1, RED, 2))
        split = substitute_backorder(self.store, first.id, 1, RED)
        self.assertEqual((split.line_no, split.qty, self.inv.backordered(first.id, 1)),
                         (2, 2, 1))
        cancel(self.store, second.id)
        again = substitute_backorder(self.store, first.id, 1, RED)
        self.assertIs(again, first.lines[0])
        self.assertEqual([(each.line_no, each.sku, each.qty, each.taxable, each.tax)
                          for each in first.lines],
                         [(1, RED, 1, 1000, 200), (2, RED, 2, 2000, 400)])
        self.assertEqual((first.total, self.inv.backordered(first.id)), (4680, 0))
        receive_stock(self.store, "WIDGET", "MAIN", 5)
        self.assertEqual(self.inv.reserved_for(first.id), 3)
        invoice = ship_and_invoice(self.store, first.id, {1: 1, 2: 2})
        self.assertEqual((invoice.total, self.inv.on_hand(RED), self.inv.on_hand("WIDGET")),
                         (4680, 1, 5))
        self.assertEqual(
            substitution_report(self.store),
            [report_row(first.id, 1, "WIDGET", RED, 1, 1000, 1, 400),
             report_row(first.id, 2, "WIDGET", RED, 2, 2000, 2, 800),
             report_row(second.id, 1, "WIDGET", RED, 2, 1900)],
        )

    def test_converted_quote_in_a_document_rounding_region(self):
        """R31 R50 R67 R68 R92: locked price and document tax carried by the split."""
        add_customer(self.store, "C-DOC", region="DOC")
        stock(self.store, "WIDGET", 1)
        stock(self.store, "TEA", 4)
        quote = create_quote(self.store, "C-DOC", [("WIDGET", 3), ("TEA", 4)])
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        self.store.catalog.add_price(
            "retail", PriceEntry(sku="WIDGET", min_qty=1, unit_price=1200,
                                 valid_from=date(2024, 3, 10)))
        self.store.clock.set(date(2024, 3, 12))
        order = convert_quote(self.store, quote.id)
        self.assertEqual(([line.tax for line in order.lines], order.total),
                         ([248, 160], 7578))
        approve_substitute(self.store, "WIDGET", RED)
        stock(self.store, RED, 2)
        line = substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual(
            [(each.line_no, each.sku, each.qty, each.unit_price, each.taxable, each.tax)
             for each in order.lines],
            [(1, "WIDGET", 1, 1000, 1000, 83), (2, "TEA", 4, 799, 3196, 160),
             (3, RED, 2, 1000, 2000, 165)],
        )
        first = ship_and_invoice(self.store, order.id, {line.line_no: 1})
        self.assertEqual((first.lines[0].taxable, first.lines[0].tax, first.shipping,
                          first.shipping_tax, first.total), (1000, 83, 129, 11, 1223))
        second = ship_and_invoice(self.store, order.id, {1: 1, 2: 4, 3: 1})
        self.assertEqual(
            ([(each.taxable, each.tax) for each in second.lines], second.shipping,
             second.shipping_tax, second.total),
            ([(1000, 83), (3196, 160), (1000, 82)], 771, 63, 6355),
        )
        self.assertEqual(first.total + second.total, order.total)

    def test_express_order_in_a_tax_inclusive_region(self):
        """R32 R34 R64 R16 R67 R68 R92: taxable and tax both split, exposure constant."""
        add_customer(self.store, "C-INC", region="INC")
        stock(self.store, "WIDGET", 1)
        order = place_order(self.store, "C-INC", [("WIDGET", 3)],
                            shipping_method="express")
        self.assertEqual((order.lines[0].taxable, order.lines[0].tax, order.total),
                         (2500, 500, 4350))
        approve_substitute(self.store, "WIDGET", RED)
        stock(self.store, RED, 2)
        line = substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual([(each.net, each.taxable, each.tax) for each in order.lines],
                         [(1000, 833, 167), (2000, 1667, 333)])
        self.assertEqual(credit_exposure(self.store, "C-INC"), 4350)
        first = ship_and_invoice(self.store, order.id, {line.line_no: 1})
        self.assertEqual((first.lines[0].taxable, first.lines[0].tax, first.shipping,
                          first.shipping_tax, first.total), (834, 167, 375, 75, 1451))
        self.assertEqual(credit_exposure(self.store, "C-INC"), 4350)
        second = ship_and_invoice(self.store, order.id, {1: 1, 2: 1})
        self.assertEqual(([(each.taxable, each.tax) for each in second.lines],
                          second.total), ([(833, 167), (833, 166)], 2899))
        self.assertEqual(first.total + second.total, order.total)

    def test_substitution_leaves_exposure_and_credit_holds_alone(self):
        """R16 R17 R53 R54 R71 R92: nothing about credit changes with the SKU."""
        add_customer(self.store, "C-LIM", credit_limit=8000)
        stock(self.store, "WIDGET", 2)
        stock(self.store, "CABLE", 5)
        order = place_order(self.store, "C-LIM", [("WIDGET", 5)])
        held = place_order(self.store, "C-LIM", [("CABLE", 5)])
        self.assertEqual((order.status, held.status, held.total),
                         ("confirmed", "on_hold", 1794))
        approve_substitute(self.store, "WIDGET", RED)
        stock(self.store, RED, 3)
        substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 7080)
        self.assertFalse(review_hold(self.store, held.id))
        invoice = ship_and_invoice(self.store, order.id, {1: 2, 2: 3})
        self.assertEqual((invoice.total, credit_exposure(self.store, "C-LIM")),
                         (7080, 7080))
        record_payment(self.store, "C-LIM", 874)
        self.assertEqual((held.status, credit_exposure(self.store, "C-LIM")),
                         ("confirmed", 8000))

    def test_substitute_from_two_warehouses_then_returns(self):
        """R37 R58 R60 R67 R68 R79 R80 R81 R82 R93: one line, two shipments."""
        order = place_order(self.store, "C-STD", [("WIDGET", 5)])
        approve_substitute(self.store, "WIDGET", RED)
        stock(self.store, RED, 2)
        stock(self.store, RED, 3, "EAST", cost=410)
        line = substitute_backorder(self.store, order.id, 1, RED)
        self.assertEqual((line.line_no, line.sku, line.qty, len(order.lines)),
                         (1, RED, 5, 1))
        shipments = ship_available(self.store, order.id)
        self.assertEqual([(shipment.warehouse, shipment.cogs, shipment.parcels)
                          for shipment in shipments],
                         [("MAIN", 800, 1), ("EAST", 1230, 1)])
        first, second = [invoice_shipment(self.store, shipment.id)
                         for shipment in shipments]
        self.assertEqual((first.total, second.total), (2832, 4248))
        faulty = create_return(self.store, second.number, {1: 1}, reason="faulty")
        self.assertEqual((faulty.shipping, faulty.shipping_tax, faulty.refund_total),
                         (180, 36, 1416))
        unwanted = create_return(self.store, first.number, {1: 1})
        self.assertEqual((unwanted.refund_total, unwanted.restock_value), (1050, 400))
        self.assertEqual((self.inv.on_hand(RED, "MAIN"), self.inv.on_hand(RED, "EAST"),
                          order.lines[0].qty_returned), (1, 0, 2))
        self.assertEqual(substitution_report(self.store),
                         [report_row(order.id, 1, "WIDGET", RED, 5, 5000, 5, 2030)])

    def test_save_and_load_after_a_split(self):
        """R85 R67 R16 R82 R92 R93: a reloaded store bills the split order alike."""
        add_promo(self.store, "FIVE", kind="fixed", value=500)
        stock(self.store, "WIDGET", 2)
        stock(self.store, RED, 1, cost=430)
        approve_substitute(self.store, "WIDGET", RED)
        order = place_order(self.store, "C-SIL", [("WIDGET", 3)], ["FIVE"])
        ship_and_invoice(self.store, order.id, {1: 1})
        substitute_backorder(self.store, order.id, 1, RED)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "store.json")
        self.store.save(path)
        loaded = Store.load(path, Clock(self.store.today))
        for each in (self.store, loaded):
            self.assertEqual(credit_exposure(each, "C-SIL"), 3900)
            invoice = ship_and_invoice(each, order.id, {1: 1, 2: 1})
            self.assertEqual(([(line.taxable, line.tax) for line in invoice.lines],
                              invoice.total), ([(784, 156), (783, 157)], 2600))
            record = create_return(each, invoice.number, {2: 1}, condition="damaged")
            self.assertEqual((record.fee, record.refund_total), (392, 548))
            self.assertEqual(credit_exposure(each, "C-SIL"), 3352)
            self.assertEqual(substitution_report(each),
                             [report_row(order.id, 2, "WIDGET", RED, 1, 783, 1, 430)])
        self.assertEqual(loaded.to_dict(), self.store.to_dict())


class SubstitutionCliTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "shop.json")
        self.today = "2024-03-01"
        self.ok("init")
        self.ok("add-warehouse", "MAIN", "--priority", "1")
        self.ok("add-region", "DOM", "--rate", "standard=2000")
        self.ok("add-product", "WIDGET", "Widget", "--cost", "4.00", "--weight", "500")
        self.ok("add-product", RED, "Red widget", "--cost", "4.20", "--weight", "500",
                "--parent", "WIDGET")
        self.ok("set-price", "WIDGET", "10.00", "--from", "2024-01-01")
        self.ok("add-customer", "C-1", "Short supply", "--credit-limit", "5000")
        self.ok("receive", "WIDGET", "MAIN", "2")
        self.ok("receive", RED, "MAIN", "3")
        self.ok("order", "C-1", "WIDGET=5")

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

    def test_r90_approve_substitute_command(self):
        self.assertEqual(self.ok("approve-substitute", "WIDGET", RED),
                         "substitutes for WIDGET: WIDGET-RED\n")
        self.ok("add-product", "GIZMO", "Gizmo")
        self.assertEqual(self.ok("approve-substitute", "WIDGET", "GIZMO"),
                         "substitutes for WIDGET: WIDGET-RED GIZMO\n")
        self.assertEqual(self.load().catalog.get("WIDGET").sku, "WIDGET")

    def test_r90_substitute_ship_and_report(self):
        self.ok("approve-substitute", "WIDGET", RED)
        self.assertEqual(self.ok("report", "substitutions"), "")
        self.assertEqual(self.ok("substitute", "SO-000001", "1", RED),
                         "order SO-000001 line 2 WIDGET-RED x 3\n")
        self.assertEqual(self.ok("report", "substitutions"),
                         "SO-000001 2 WIDGET WIDGET-RED qty=3 net=USD 30.00 "
                         "cogs=USD 0.00\n")
        self.assertEqual(
            self.ok("ship", "SO-000001"),
            "shipment SH-000001 from MAIN: 5 units in 1 parcels, "
            "invoice INV-2024-0001 total USD 70.80\n",
        )
        self.assertEqual(self.ok("report", "substitutions"),
                         "SO-000001 2 WIDGET WIDGET-RED qty=3 net=USD 30.00 "
                         "cogs=USD 12.60\n")
        store = self.load()
        self.assertEqual(store.inventory.on_hand(RED), 0)
        store.audit.verify()

    def test_r90_whole_line_substitution_keeps_the_line_number(self):
        self.ok("approve-substitute", "WIDGET", RED)
        self.ok("substitute", "SO-000001", "1", RED)
        self.ok("order", "C-1", "WIDGET=1")
        self.ok("receive", RED, "MAIN", "1")
        self.assertEqual(self.ok("substitute", "SO-000002", "1", RED),
                         "order SO-000002 line 1 WIDGET-RED x 1\n")
        self.assertEqual(
            self.ok("report", "substitutions"),
            "SO-000001 2 WIDGET WIDGET-RED qty=3 net=USD 30.00 cogs=USD 0.00\n"
            "SO-000002 1 WIDGET WIDGET-RED qty=1 net=USD 10.00 cogs=USD 0.00\n")

    def test_r90_substitution_errors_leave_the_file_unchanged(self):
        self.ok("approve-substitute", "WIDGET", RED)
        self.ok("order", "C-1", "WIDGET=1")
        before = self.file_bytes()
        for args in (("approve-substitute", "WIDGET", RED),
                     ("approve-substitute", "WIDGET", "NOPE"),
                     ("substitute", "SO-000009", "1", RED),
                     ("substitute", "SO-000001", "7", RED),
                     ("substitute", "SO-000001", "1", "WIDGET"),
                     ("substitute", "SO-000002", "1", "WIDGET")):
            code, out, err = self.run_cli(*args)
            self.assertEqual((code, out), (2, ""), args)
            self.assertTrue(err.startswith("error: "), args)
        self.assertEqual(self.file_bytes(), before)


if __name__ == "__main__":
    unittest.main()
