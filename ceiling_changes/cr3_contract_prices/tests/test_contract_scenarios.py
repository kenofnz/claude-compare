"""End-to-end contract scenarios; each crosses four or more modules to the cent."""

import io
import os
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.invoicing import record_payment, redeem_loyalty
from workshop.orders import cancel, place_order
from workshop.pricing import add_contract, contract_usage
from workshop.quotes import accept_quote, convert_quote, create_quote, send_quote
from workshop.reports import contract_report, sales_by_period
from workshop.returns import create_return
from workshop.store import Store

from .support import (
    PRICES_FROM,
    add_customer,
    add_promo,
    make_store,
    ship_and_invoice,
    stock,
)


def usage(consumed, remaining):
    return {"consumed": consumed, "remaining": remaining}


class ContractScenarios(unittest.TestCase):
    def setUp(self):
        self.store = make_store()

    def customer(self, customer_id):
        return self.store.customers.get(customer_id)

    def contract(self, customer, sku, price, **terms):
        terms.setdefault("valid_from", PRICES_FROM)
        return add_contract(self.store, customer, sku, price, **terms)

    def accepted(self, customer, items):
        quote = create_quote(self.store, customer, items)
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        return quote

    def test_gold_order_mixing_contract_tier_and_promo_through_to_returns(self):
        """R19 R23 R25 R26 R63 R67 R74 R75 R79 R80 R92-R96: the whole cycle."""
        contract = self.contract("C-GOLD", "WIDGET", 800, min_qty=10, max_qty=40)
        add_promo(self.store, "SAVE10")
        stock(self.store, "WIDGET", 12)
        stock(self.store, "TEA", 6)
        stock(self.store, "GADGET", 2)
        order = place_order(self.store, "C-GOLD",
                            [("WIDGET", 12), ("TEA", 6), ("GADGET", 2)], ["SAVE10"])
        self.assertEqual(
            [(line.gross, line.tier_discount, line.promo_discount, line.net, line.tax)
             for line in order.lines],
            [(9600, 0, 0, 9600, 1920), (4794, 479, 431, 3884, 194),
             (5198, 520, 468, 4210, 842)],
        )
        self.assertEqual((order.shipping_charge, order.total), (0, 20650))
        first = ship_and_invoice(self.store, order.id, {1: 8, 3: 2})
        second = ship_and_invoice(self.store, order.id, {1: 4, 2: 6})
        self.assertEqual((first.total, second.total), (12732, 7918))
        record_payment(self.store, "C-GOLD", 20650)
        gold = self.customer("C-GOLD")
        self.assertEqual((first.status, second.status, gold.loyalty_credit),
                         ("paid", "paid", 162))
        record = create_return(self.store, first.number, {1: 2, 3: 1})
        self.assertEqual(
            [(line.taxable, line.tax, line.fee) for line in record.lines],
            [(1600, 320, 400), (2105, 421, 316)],
        )
        self.assertEqual((record.refund_total, gold.account_credit, gold.loyalty_credit),
                         (3730, 3730, 120))
        self.assertEqual(contract_usage(self.store, contract), usage(12, 28))
        self.assertEqual(
            contract_report(self.store),
            [{"contract": "CT-000001", "customer": "C-GOLD", "sku": "WIDGET",
              "unit_price": 800, "max_qty": 40, "consumed": 12, "remaining": 28,
              "billed": 8000}],
        )
        self.assertEqual(self.store.promos.get("SAVE10").used, 1)

    def test_quote_keeps_contract_price_after_cap_and_expiry(self):
        """R45 R50 R51 R52 R59 R16 R92 R93 R96: a quote against a moving contract."""
        contract = self.contract("C-STD", "WIDGET", 850, max_qty=10,
                                 valid_to=date(2024, 3, 20))
        stock(self.store, "WIDGET", 30)
        quote = self.accepted("C-STD", [("WIDGET", 6)])
        first = place_order(self.store, "C-STD", [("WIDGET", 8)])
        self.assertEqual((first.lines[0].unit_price, first.total), (850, 9240))
        self.assertEqual(contract_usage(self.store, contract), usage(8, 2))
        self.store.clock.set(date(2024, 3, 25))
        converted = convert_quote(self.store, quote.id)
        self.assertEqual((converted.lines[0].unit_price, converted.total), (850, 7200))
        self.assertEqual(contract_usage(self.store, contract), usage(14, 0))
        later = place_order(self.store, "C-STD", [("WIDGET", 2)])
        self.assertEqual((later.lines[0].unit_price, later.total), (1000, 3000))
        cancel(self.store, first.id)
        self.assertEqual(contract_usage(self.store, contract), usage(6, 4))
        self.assertEqual(credit_exposure(self.store, "C-STD"), 10200)
        invoice = ship_and_invoice(self.store, converted.id, {1: 6})
        self.assertEqual(invoice.total, 7200)
        self.assertEqual(contract_report(self.store)[0]["billed"], 5100)
        self.assertEqual(credit_exposure(self.store, "C-STD"), 10200)

    def test_cap_closed_order_and_three_orders_of_a_silver_customer(self):
        """R19 R52 R59 R67 R68 R16 R74 R92 R93 R96: quantity handed back on close."""
        contract = self.contract("C-SIL", "GADGET", 2000, max_qty=5)
        stock(self.store, "GADGET", 6)
        first = place_order(self.store, "C-SIL", [("GADGET", 4)])
        second = place_order(self.store, "C-SIL", [("GADGET", 2)])
        self.assertEqual((first.total, second.lines[0].net, second.total),
                         (10680, 4938, 7006))
        partial = ship_and_invoice(self.store, first.id, {1: 1})
        self.assertEqual(partial.total, 2670)
        cancel(self.store, first.id)
        self.assertEqual(contract_usage(self.store, contract), usage(1, 4))
        third = place_order(self.store, "C-SIL", [("GADGET", 3)])
        self.assertEqual((third.lines[0].unit_price, third.total), (2000, 8280))
        self.assertEqual(contract_usage(self.store, contract), usage(4, 1))
        self.assertEqual(credit_exposure(self.store, "C-SIL"), 17956)
        record_payment(self.store, "C-SIL", 2670)
        silver = self.customer("C-SIL")
        self.assertEqual((partial.status, silver.loyalty_credit), ("paid", 0))
        ship_and_invoice(self.store, third.id, {1: 3})
        ship_and_invoice(self.store, second.id, {1: 2})
        record_payment(self.store, "C-SIL", 15286)
        self.assertEqual((silver.loyalty_credit, silver.account_credit), (49, 0))
        self.assertEqual(
            contract_report(self.store),
            [{"contract": "CT-000001", "customer": "C-SIL", "sku": "GADGET",
              "unit_price": 2000, "max_qty": 5, "consumed": 4, "remaining": 1,
              "billed": 8000}],
        )

    def test_contract_above_list_price_tips_the_order_into_free_shipping(self):
        """R12 R31 R61 R62 R63 R67 R92: document rounding and shipping threshold."""
        add_customer(self.store, "C-DOC", region="DOC")
        add_customer(self.store, "C-DOC2", region="DOC")
        self.contract("C-DOC", "WIDGET", 950, min_qty=20)
        stock(self.store, "WIDGET", 40)
        stock(self.store, "BOOK", 2)
        items = [("WIDGET", 20), ("BOOK", 1)]
        order = place_order(self.store, "C-DOC", items)
        self.assertEqual(
            ([(line.net, line.tax) for line in order.lines], order.shipping_charge,
             order.shipping_tax, order.total),
            ([(19000, 1568), (1500, 0)], 0, 0, 22068),
        )
        other = place_order(self.store, "C-DOC2", items)
        self.assertEqual(
            ([(line.net, line.tax) for line in other.lines], other.shipping_charge,
             other.shipping_tax, other.total),
            ([(18000, 1485), (1500, 0)], 1800, 149, 22934),
        )
        first = ship_and_invoice(self.store, order.id, {1: 7})
        second = ship_and_invoice(self.store, order.id, {1: 13, 2: 1})
        self.assertEqual(
            [(invoice.lines[0].taxable, invoice.lines[0].tax, invoice.total)
             for invoice in (first, second)],
            [(6650, 549, 7199), (12350, 1019, 14869)],
        )

    def test_variant_under_parent_contract_below_cost_with_return(self):
        """R13 R27 R40 R79 R80 R82 R89 R92 R95 R96: no margin floor on contracts."""
        contract = self.contract("C-STD", "WIDGET", 350)
        stock(self.store, "WIDGET-RED", 5, cost=420)
        stock(self.store, "WIDGET", 1)
        order = place_order(self.store, "C-STD", [("WIDGET-RED", 5), ("WIDGET", 1)])
        self.assertEqual(([line.net for line in order.lines], order.total),
                         ([1750, 350], 3600))
        invoice = ship_and_invoice(self.store, order.id, {1: 5, 2: 1})
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 2100, "shipping": 900, "tax": 600,
              "credits": 0, "net_sales": 3000, "cogs": 2500, "margin": 500}],
        )
        record = create_return(self.store, invoice.number, {1: 2})
        self.assertEqual((record.lines[0].taxable, record.fee, record.refund_total,
                          record.restock_value), (700, 175, 665, 840))
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 2100, "shipping": 900, "tax": 460,
              "credits": 525, "net_sales": 2475, "cogs": 1660, "margin": 815}],
        )
        self.assertEqual(contract_usage(self.store, contract), usage(6, None))
        self.assertEqual(contract_report(self.store)[0]["billed"], 1400)

    def test_contract_price_decides_credit_holds(self):
        """R16 R17 R53 R54 R59 R71 R92 R93: held orders consume and give back."""
        add_customer(self.store, "C-LIM", credit_limit=6000)
        contract = self.contract("C-LIM", "WIDGET", 700, max_qty=6)
        stock(self.store, "WIDGET", 10)
        first = place_order(self.store, "C-LIM", [("WIDGET", 6)])
        self.assertEqual((first.status, first.total), ("on_hold", 6120))
        self.assertEqual(contract_usage(self.store, contract), usage(6, 0))
        second = place_order(self.store, "C-LIM", [("WIDGET", 2)])
        self.assertEqual((second.status, second.lines[0].unit_price, second.total),
                         ("confirmed", 1000, 3000))
        cancel(self.store, first.id)
        self.assertEqual(contract_usage(self.store, contract), usage(0, 6))
        third = place_order(self.store, "C-LIM", [("WIDGET", 3)])
        self.assertEqual((third.status, third.lines[0].unit_price, third.total),
                         ("on_hold", 700, 3600))
        invoice = ship_and_invoice(self.store, second.id, {1: 2})
        record_payment(self.store, "C-LIM", invoice.total)
        self.assertEqual((third.status, self.store.inventory.reserved_for(third.id)),
                         ("confirmed", 3))
        self.assertEqual(contract_usage(self.store, contract), usage(3, 3))
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 3600)

    def test_loyalty_redemption_and_returns_in_a_tax_inclusive_region(self):
        """R32 R34 R63 R74 R75 R76 R79 R80 R92 R94 R95: loyalty base without contracts."""
        add_customer(self.store, "C-INCG", tier="gold", region="INC")
        self.contract("C-INCG", "BOOK", 1200)
        stock(self.store, "BOOK", 4)
        stock(self.store, "WIDGET", 5)
        order = place_order(self.store, "C-INCG", [("BOOK", 4), ("WIDGET", 5)])
        self.assertEqual(
            ([(line.net, line.taxable, line.tax) for line in order.lines],
             order.shipping_charge, order.shipping_tax, order.total),
            ([(4800, 4800, 0), (4500, 3750, 750)], 750, 150, 10200),
        )
        invoice = ship_and_invoice(self.store, order.id, {1: 4, 2: 5})
        customer = self.customer("C-INCG")
        customer.loyalty_credit = 1000
        redeem_loyalty(self.store, invoice.number, 1000)
        record_payment(self.store, "C-INCG", 9200)
        self.assertEqual((invoice.status, customer.loyalty_credit), ("paid", 55))
        books = create_return(self.store, invoice.number, {1: 2})
        self.assertEqual((books.fee, books.refund_total), (600, 1800))
        self.assertEqual((customer.account_credit, customer.loyalty_credit), (1800, 55))
        widgets = create_return(self.store, invoice.number, {2: 2})
        self.assertEqual((widgets.lines[0].taxable, widgets.lines[0].tax, widgets.fee,
                          widgets.refund_total), (1500, 300, 225, 1575))
        self.assertEqual((customer.account_credit, customer.loyalty_credit), (3375, 25))

    def test_save_and_load_between_contract_orders(self):
        """R85 R50 R59 R80 R92 R93: a reloaded store prices and consumes alike."""
        contract = self.contract("C-SIL", "GADGET", 2000, max_qty=5)
        stock(self.store, "GADGET", 8)
        quote = self.accepted("C-SIL", [("GADGET", 2)])
        first = place_order(self.store, "C-SIL", [("GADGET", 4)])
        invoice = ship_and_invoice(self.store, first.id, {1: 1})
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "store.json")
        self.store.save(path)
        loaded = Store.load(path, Clock(self.store.today))
        for each in (self.store, loaded):
            cancel(each, first.id)
            self.assertEqual(contract_usage(each, contract), usage(1, 4))
            converted = convert_quote(each, quote.id)
            self.assertEqual(converted.lines[0].net, 4000)
            third = place_order(each, "C-SIL", [("GADGET", 3)])
            self.assertEqual((third.lines[0].unit_price, third.lines[0].net),
                             (2599, 7407))
            self.assertEqual(contract_usage(each, contract), usage(3, 2))
            record = create_return(each, invoice.number, {1: 1})
            self.assertEqual((record.fee, record.refund_total), (500, 1900))
            self.assertEqual(contract_report(each)[0]["billed"], 0)
        self.assertEqual(loaded.to_dict(), self.store.to_dict())


class ContractCliTests(unittest.TestCase):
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
        self.ok("add-customer", "C-1", "Contract account", "--credit-limit", "5000")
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

    def test_r90_add_contract_defaults(self):
        self.assertEqual(self.ok("add-contract", "C-1", "WIDGET", "8.00"),
                         "contract CT-000001 for C-1 WIDGET at USD 8.00\n")
        store = self.load()
        self.assertEqual(contract_usage(store, "CT-000001"), usage(0, None))
        self.assertEqual(self.ok("order", "C-1", "WIDGET=1"),
                         "order SO-000001 confirmed total USD 15.60\n")
        self.assertEqual(self.ok("report", "contracts"),
                         "CT-000001 C-1 WIDGET price=USD 8.00 consumed=1 "
                         "remaining=unlimited billed=USD 0.00\n")

    def test_r90_add_contract_options(self):
        self.assertEqual(
            self.ok("add-contract", "C-1", "WIDGET", "7.5", "--from", "2024-04-01",
                    "--to", "2024-04-30", "--min-qty", "5", "--max-qty", "8"),
            "contract CT-000001 for C-1 WIDGET at USD 7.50\n")
        self.assertEqual(self.ok("order", "C-1", "WIDGET=5"),
                         "order SO-000001 confirmed total USD 70.80\n")
        self.today = "2024-04-30"
        self.assertEqual(self.ok("order", "C-1", "WIDGET=4"),
                         "order SO-000002 confirmed total USD 58.80\n")
        self.assertEqual(self.ok("order", "C-1", "WIDGET=5"),
                         "order SO-000003 confirmed total USD 55.80\n")
        self.assertEqual(self.ok("order", "C-1", "WIDGET=5"),
                         "order SO-000004 confirmed total USD 70.80\n")
        self.assertEqual(self.ok("report", "contracts"),
                         "CT-000001 C-1 WIDGET price=USD 7.50 consumed=5 remaining=3 "
                         "billed=USD 0.00\n")

    def test_r90_order_return_and_contract_report(self):
        self.ok("add-contract", "C-1", "WIDGET", "8.00", "--max-qty", "6")
        self.assertEqual(self.ok("order", "C-1", "WIDGET=4"),
                         "order SO-000001 confirmed total USD 49.20\n")
        self.assertEqual(self.ok("report", "contracts"),
                         "CT-000001 C-1 WIDGET price=USD 8.00 consumed=4 remaining=2 "
                         "billed=USD 0.00\n")
        self.assertEqual(
            self.ok("ship", "SO-000001"),
            "shipment SH-000001 from MAIN: 4 units in 1 parcels, "
            "invoice INV-2024-0001 total USD 49.20\n",
        )
        self.assertEqual(self.ok("order", "C-1", "WIDGET=3"),
                         "order SO-000002 confirmed total USD 46.80\n")
        self.assertEqual(
            self.ok("return", "INV-2024-0001", "1=1"),
            "return RET-000001 refund USD 7.60 fee USD 2.00 credit note CN-2024-0001\n",
        )
        self.ok("add-contract", "C-1", "WIDGET", "7.50", "--from", "2024-04-01")
        self.assertEqual(
            self.ok("report", "contracts"),
            "CT-000001 C-1 WIDGET price=USD 8.00 consumed=4 remaining=2 "
            "billed=USD 24.00\n"
            "CT-000002 C-1 WIDGET price=USD 7.50 consumed=0 remaining=unlimited "
            "billed=USD 0.00\n",
        )

    def test_r90_cancel_gives_contract_quantity_back(self):
        self.ok("add-contract", "C-1", "WIDGET", "8.00", "--max-qty", "6")
        self.ok("order", "C-1", "WIDGET=6")
        self.ok("ship", "SO-000001", "1=2", "--warehouse", "MAIN")
        self.assertEqual(self.ok("cancel", "SO-000001"), "order SO-000001 closed\n")
        self.assertEqual(contract_usage(self.load(), "CT-000001"), usage(2, 4))
        self.assertEqual(self.ok("report", "contracts"),
                         "CT-000001 C-1 WIDGET price=USD 8.00 consumed=2 remaining=4 "
                         "billed=USD 16.00\n")

    def test_r90_contract_errors_leave_the_file_unchanged(self):
        before = self.file_bytes()
        for args in (
            ("add-contract", "C-9", "WIDGET", "8.00"),
            ("add-contract", "C-1", "NOPE", "8.00"),
            ("add-contract", "C-1", "WIDGET", "8.001"),
            ("add-contract", "C-1", "WIDGET", "8", "--min-qty", "0"),
            ("add-contract", "C-1", "WIDGET", "8", "--min-qty", "5", "--max-qty", "4"),
            ("add-contract", "C-1", "WIDGET", "8", "--to", "2024-02-01"),
        ):
            code, out, err = self.run_cli(*args)
            self.assertEqual((code, out), (2, ""), args)
            self.assertTrue(err.startswith("error: "), args)
        self.assertEqual(self.file_bytes(), before)
        self.assertEqual(self.ok("report", "contracts"), "")


if __name__ == "__main__":
    unittest.main()
