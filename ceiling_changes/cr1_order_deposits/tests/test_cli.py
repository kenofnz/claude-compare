import contextlib
import io
import os
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.store import Store


class CliCase(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "shop.json")
        self.today = "2024-03-01"

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        code = main(["--store", self.path, "--today", self.today] + list(args), out, err)
        return code, out.getvalue(), err.getvalue()

    def ok(self, *args):
        code, out, err = self.run_cli(*args)
        self.assertEqual((code, err), (0, ""), args)
        return out

    def seed(self):
        self.ok("init")
        self.ok("add-warehouse", "MAIN", "--priority", "1")
        self.ok("add-region", "DOM", "--rate", "standard=2000", "--rate", "reduced=500",
                "--rate", "zero=0")
        self.ok("add-product", "WIDGET", "Widget", "--cost", "4.00", "--weight", "500",
                "--volume", "1000")
        self.ok("set-price", "WIDGET", "10.00", "--from", "2024-01-01")
        self.ok("add-customer", "C-1", "Acme Fabrication", "--credit-limit", "5000")
        self.ok("receive", "WIDGET", "MAIN", "10")

    def load(self):
        return Store.load(self.path, Clock(date.fromisoformat(self.today)))

    def file_bytes(self):
        with open(self.path, "rb") as handle:
            return handle.read()


class SetupCommandTests(CliCase):
    def test_r90_init_creates_file_and_refuses_overwrite(self):
        self.assertEqual(self.ok("init", "--currency", "EUR"),
                         "initialised store with currency EUR\n")
        before = self.file_bytes()
        code, out, err = self.run_cli("init")
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("error: store file already exists"))
        self.assertEqual(self.file_bytes(), before)
        self.assertEqual(self.load().config.currency, "EUR")

    def test_r90_commands_need_an_existing_store(self):
        code, out, err = self.run_cli("add-warehouse", "MAIN")
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("error: store file not found"))
        self.assertFalse(os.path.exists(self.path))

    def test_r90_master_data_commands_persist(self):
        self.seed()
        self.assertEqual(self.ok("add-promo", "SAVE10", "percent", "1000", "--stackable"),
                         "promo SAVE10 added\n")
        self.ok("add-promo", "FIVE", "fixed", "5")
        self.ok("add-product", "CABLE", "Cable", "--step", "5", "--tax-class", "reduced",
                "--parent", "WIDGET", "--no-discount")
        self.assertEqual(
            self.ok("set-price", "WIDGET", "9", "--min-qty", "10", "--list", "trade",
                    "--to", "2024-12-31"),
            "price USD 9.00 for WIDGET from quantity 10\n",
        )
        store = self.load()
        widget = store.catalog.get("WIDGET")
        self.assertEqual((widget.standard_cost, widget.weight_grams, widget.volume_cm3),
                         (400, 500, 1000))
        cable = store.catalog.get("CABLE")
        self.assertEqual((cable.quantity_step, cable.tax_class, cable.parent_sku,
                          cable.discountable), (5, "reduced", "WIDGET", False))
        entry = store.catalog.price_lists["trade"][0]
        self.assertEqual((entry.unit_price, entry.min_qty, entry.valid_from, entry.valid_to),
                         (900, 10, date(2024, 3, 1), date(2024, 12, 31)))
        customer = store.customers.get("C-1")
        self.assertEqual((customer.name, customer.credit_limit, customer.terms_days),
                         ("Acme Fabrication", 500000, 30))
        self.assertEqual(store.tax.get("DOM").rates,
                         {"standard": 2000, "reduced": 500, "zero": 0})
        self.assertEqual((store.promos.get("SAVE10").value, store.promos.get("FIVE").value),
                         (1000, 500))
        self.assertTrue(store.promos.get("SAVE10").stackable)
        self.assertEqual(store.inventory.on_hand("WIDGET", "MAIN"), 10)

    def test_r90_region_options(self):
        self.ok("init")
        self.ok("add-region", "INC", "--rate", "standard=2000", "--rate", "zero=0",
                "--inclusive", "--rounding", "document", "--shipping-class", "zero")
        region = self.load().tax.get("INC")
        self.assertEqual((region.prices_include_tax, region.rounding, region.shipping_class),
                         (True, "document", "zero"))

    def test_r6_r90_money_arguments_are_parsed_strictly(self):
        self.seed()
        code, _, err = self.run_cli("set-price", "WIDGET", "9.999")
        self.assertEqual(code, 2)
        self.assertIn("not a money amount", err)
        code, _, err = self.run_cli("receive", "WIDGET", "MAIN", "1", "--cost", "abc")
        self.assertEqual(code, 2)
        self.assertEqual(self.ok("receive", "WIDGET", "MAIN", "2", "--cost", "3.5"),
                         "received 2 x WIDGET into MAIN as LOT-000002\n")
        self.assertEqual(self.load().inventory.lots[-1].unit_cost, 350)


class FlowCommandTests(CliCase):
    def test_r90_order_to_cash_flow(self):
        self.seed()
        self.assertEqual(self.ok("order", "C-1", "WIDGET=2"),
                         "order SO-000001 confirmed total USD 30.00\n")
        self.assertEqual(
            self.ok("ship", "SO-000001"),
            "shipment SH-000001 from MAIN: 2 units in 1 parcels, "
            "invoice INV-2024-0001 total USD 30.00\n",
        )
        self.assertEqual(self.ok("report", "aging"),
                         "C-1 current=USD 30.00 d1_30=USD 0.00 d31_60=USD 0.00 "
                         "d61_90=USD 0.00 over_90=USD 0.00 total=USD 30.00 "
                         "deposits=USD 0.00\n")
        self.assertEqual(self.ok("pay", "C-1", "35.00"),
                         "INV-2024-0001 paid USD 30.00\naccount credit USD 5.00\n")
        self.assertEqual(
            self.ok("return", "INV-2024-0001", "1=1"),
            "return RET-000001 refund USD 10.50 fee USD 1.50 credit note CN-2024-0001\n",
        )
        self.assertEqual(self.ok("report", "aging"), "")
        self.assertEqual(self.ok("report", "stock"),
                         "WIDGET MAIN qty=9 value=USD 36.00\ntotal USD 36.00\n")
        self.assertEqual(
            self.ok("report", "sales"),
            "2024-03 net_sales=USD 16.50 tax=USD 3.00 cogs=USD 4.00 margin=USD 12.50\n",
        )
        self.assertEqual(self.load().customers.get("C-1").account_credit, 1550)

    def test_r90_partial_ship_with_warehouse_and_lines(self):
        self.seed()
        self.ok("order", "C-1", "WIDGET=3", "--express")
        out = self.ok("ship", "SO-000001", "1=1", "--warehouse", "MAIN")
        self.assertIn("1 units in 1 parcels, invoice INV-2024-0001 total USD 17.40", out)
        code, _, err = self.run_cli("ship", "SO-000001", "1=1")
        self.assertEqual((code, err), (2, "error: line quantities need --warehouse\n"))
        self.assertEqual(self.ok("cancel", "SO-000001"), "order SO-000001 closed\n")
        code, _, err = self.run_cli("ship", "SO-000001")
        self.assertEqual(code, 2)
        self.assertEqual(self.load().orders["SO-000001"].lines[0].qty_cancelled, 2)

    def test_r90_ship_with_nothing_reserved_is_an_error(self):
        self.seed()
        self.ok("order", "C-1", "WIDGET=11")
        self.ok("ship", "SO-000001")
        before = self.file_bytes()
        code, _, err = self.run_cli("ship", "SO-000001")
        self.assertEqual((code, err),
                         (2, "error: order SO-000001 has nothing reserved to ship\n"))
        self.assertEqual(self.file_bytes(), before)

    def test_r90_quote_flow_and_tick(self):
        self.seed()
        self.ok("add-promo", "SAVE10", "percent", "1000")
        self.assertEqual(
            self.ok("quote", "C-1", "WIDGET=2", "--hold", "--promo", "SAVE10"),
            "quote Q-000001 valid until 2024-03-31 total USD 27.60\n",
        )
        self.assertEqual(self.ok("quote-send", "Q-000001"), "quote Q-000001 sent\n")
        self.assertEqual(self.ok("quote-accept", "Q-000001"), "quote Q-000001 accepted\n")
        self.ok("quote", "C-1", "WIDGET=1", "--hold")
        self.today = "2024-03-09"
        self.assertEqual(self.ok("tick"), "expired 0 quotes and 2 reservations\n")
        self.assertEqual(self.ok("quote-convert", "Q-000001"),
                         "order SO-000001 confirmed total USD 27.60\n")
        self.today = "2024-04-01"
        self.assertEqual(self.ok("tick"), "expired 1 quotes and 0 reservations\n")
        store = self.load()
        self.assertEqual(store.quotes["Q-000002"].status, "expired")
        self.assertEqual(store.promos.get("SAVE10").used, 1)

    def test_r90_business_error_leaves_file_unchanged(self):
        self.seed()
        before = self.file_bytes()
        code, out, err = self.run_cli("order", "C-9", "WIDGET=1")
        self.assertEqual((code, out, err), (2, "", "error: unknown customer C-9\n"))
        code, out, err = self.run_cli("order", "C-1", "WIDGET")
        self.assertEqual(code, 2)
        self.assertIn("KEY=NUMBER", err)
        code, _, _ = self.run_cli("order", "C-1", "WIDGET=two")
        self.assertEqual(code, 2)
        code, _, _ = self.run_cli("return", "INV-2024-0001", "x=1")
        self.assertEqual(code, 2)
        self.assertEqual(self.file_bytes(), before)

    def test_r90_report_and_audit_do_not_save(self):
        self.seed()
        self.ok("order", "C-1", "WIDGET=2")
        before = self.file_bytes()
        os.chmod(self.path, 0o444)
        self.addCleanup(os.chmod, self.path, 0o644)
        audit = self.ok("audit")
        self.assertEqual(audit.splitlines(),
                         ["1 2024-03-01 stock.received LOT-000001",
                          "2 2024-03-01 order.placed SO-000001"])
        self.assertEqual(self.ok("audit", "--ref", "SO-000001"),
                         "2 2024-03-01 order.placed SO-000001\n")
        self.ok("report", "stock")
        self.assertEqual(self.file_bytes(), before)

    def test_r85_r90_each_command_saves(self):
        self.seed()
        self.ok("order", "C-1", "WIDGET=2")
        store = self.load()
        self.assertEqual(store.orders["SO-000001"].total, 3000)
        self.assertEqual(store.inventory.reserved_for("SO-000001"), 2)
        store.audit.verify()

    def test_r7_r90_today_argument_is_the_clock(self):
        self.seed()
        self.today = "2024-05-20"
        self.ok("order", "C-1", "WIDGET=1")
        self.assertEqual(self.load().orders["SO-000001"].placed_on, date(2024, 5, 20))
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                self.run_cli("tick", "--today", "20 May")
        self.today = "20 May"
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                self.run_cli("tick")


class ArgumentTests(CliCase):
    def test_r90_defaults_and_required_arguments(self):
        self.ok("init")
        self.ok("add-warehouse", "SIDE")
        self.ok("add-product", "BARE", "Bare")
        store = self.load()
        product = store.catalog.get("BARE")
        self.assertEqual(store.inventory.warehouse("SIDE").priority, 1)
        self.assertEqual(
            (product.weight_grams, product.volume_cm3, product.standard_cost), (0, 0, 0)
        )
        for argv in (
            ["--today", "2024-03-01", "tick"],
            ["--store", self.path, "tick"],
            ["--store", self.path, "--today", "2024-03-01"],
        ):
            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    main(argv, io.StringIO(), io.StringIO())

    def test_r90_item_arguments_need_a_key(self):
        self.seed()
        code, _, err = self.run_cli("order", "C-1", "=5")
        self.assertEqual(code, 2)
        self.assertIn("KEY=NUMBER", err)

if __name__ == "__main__":
    unittest.main()
