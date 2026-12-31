"""End-to-end pack scenarios; each crosses four or more modules to the cent."""

import io
import os
import tempfile
import unittest
from datetime import date

from workshop.catalog import PriceEntry
from workshop.cli import main
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.inventory import receive_stock
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import cancel, place_order, ship, ship_available
from workshop.pricing import price_lines
from workshop.quotes import accept_quote, convert_quote, create_quote, send_quote
from workshop.reports import sales_by_period, sales_by_product, stock_valuation
from workshop.returns import create_return
from workshop.store import Store

from .support import (
    add_customer,
    add_pack_products,
    add_promo,
    make_store,
    ship_and_invoice,
    stock,
)


class PackScenarios(unittest.TestCase):
    def setUp(self):
        self.store = add_pack_products(make_store())
        self.inv = self.store.inventory

    def customer(self, customer_id):
        return self.store.customers.get(customer_id)

    def test_mixed_units_two_warehouses_express_promo_and_loyalty(self):
        """R12 R19 R24 R26 R37 R58 R60 R64 R67 R68 R74: packs and singles together."""
        add_promo(self.store, "SAVE10")
        stock(self.store, "FILTER", 10)
        stock(self.store, "FILTER", 12, "EAST")
        stock(self.store, "WASHER", 24)
        order = place_order(
            self.store, "C-GOLD",
            [("FILTER", 2, "pack"), ("FILTER", 3), ("WASHER", 2, "pack")],
            promo_codes=["SAVE10"], shipping_method="express")
        self.assertEqual(
            [(line.gross, line.tier_discount, line.promo_discount, line.net, line.tax)
             for line in order.lines],
            [(10800, 1080, 972, 8748, 1750), (2997, 300, 270, 2427, 485),
             (2160, 216, 194, 1750, 350)],
        )
        self.assertEqual((order.shipping_charge, order.shipping_tax, order.total),
                         (2700, 540, 18750))
        self.assertEqual(
            [(self.inv.reserved_for(order.id, line_no, "MAIN"),
              self.inv.reserved_for(order.id, line_no, "EAST")) for line_no in (1, 2, 3)],
            [(0, 12), (3, 0), (24, 0)],
        )
        shipments = ship_available(self.store, order.id)
        self.assertEqual(
            [(shipment.warehouse, shipment.parcels, shipment.cogs,
              [(line.line_no, line.qty) for line in shipment.lines])
             for shipment in shipments],
            [("MAIN", 1, 2070, [(2, 3), (3, 2)]), ("EAST", 1, 5400, [(1, 2)])],
        )
        first, second = [invoice_shipment(self.store, shipment.id)
                         for shipment in shipments]
        self.assertEqual((first.shipping, first.shipping_tax, first.total),
                         (1869, 374, 7255))
        self.assertEqual((second.shipping, second.shipping_tax, second.total),
                         (831, 166, 11495))
        record_payment(self.store, "C-GOLD", 18750)
        gold = self.customer("C-GOLD")
        self.assertEqual((first.status, second.status, gold.loyalty_credit,
                          gold.account_credit), ("paid", "paid", 259, 0))
        self.assertEqual(
            sales_by_product(self.store),
            [{"sku": "FILTER", "units": 15, "merchandise": 11175},
             {"sku": "WASHER", "units": 24, "merchandise": 1750}],
        )

    def test_pack_back_order_filled_in_whole_packs_with_fifo_cost(self):
        """R37 R38 R39 R40 R67 R68 R88 R89: receipts fill whole packs only."""
        stock(self.store, "WASHER", 20, cost=28)
        order = place_order(self.store, "C-STD", [("WASHER", 3, "pack")])
        self.assertEqual(order.total, 4968)
        self.assertEqual((self.inv.reserved_for(order.id), self.inv.backordered(order.id)),
                         (12, 24))
        self.store.clock.advance(2)
        receive_stock(self.store, "WASHER", "EAST", 16, 33)
        self.assertEqual(
            (self.inv.reserved_for(order.id, 1, "MAIN"),
             self.inv.reserved_for(order.id, 1, "EAST"), self.inv.backordered(order.id)),
            (12, 12, 12),
        )
        receive_stock(self.store, "WASHER", "MAIN", 4, 35)
        self.assertEqual(
            (self.inv.reserved_for(order.id, 1, "MAIN"),
             self.inv.reserved_for(order.id, 1, "EAST"), self.inv.backordered(order.id)),
            (24, 12, 0),
        )
        shipments = ship_available(self.store, order.id)
        self.assertEqual([(shipment.warehouse, shipment.lines[0].qty, shipment.cogs)
                          for shipment in shipments],
                         [("MAIN", 2, 700), ("EAST", 1, 396)])
        invoices = [invoice_shipment(self.store, shipment.id) for shipment in shipments]
        self.assertEqual(
            [(invoice.lines[0].taxable, invoice.lines[0].tax, invoice.shipping,
              invoice.shipping_tax, invoice.total) for invoice in invoices],
            [(2160, 432, 600, 120, 3312), (1080, 216, 300, 60, 1656)],
        )
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 3240, "shipping": 900, "tax": 828,
              "credits": 0, "net_sales": 4140, "cogs": 1096, "margin": 3044}],
        )
        self.assertEqual(
            stock_valuation(self.store),
            {"rows": [{"sku": "WASHER", "warehouse": "EAST", "qty": 4, "value": 132}],
             "total": 132},
        )

    def test_quoted_packs_held_converted_returned_and_restocked(self):
        """R45 R49 R50 R27 R74 R75 R79 R80 R82 R88 R89: quote to return in packs."""
        stock(self.store, "FILTER", 4, cost=400)
        stock(self.store, "FILTER", 10, cost=460)
        quote = create_quote(self.store, "C-SIL", [("FILTER", 2, "pack")],
                             hold_stock=True)
        self.assertEqual((quote.current.lines[0].net, self.inv.reserved_for(quote.id)),
                         (10260, 12))
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        self.store.clock.advance(3)
        self.store.catalog.add_price(
            "retail",
            PriceEntry(sku="FILTER", min_qty=1, unit_price=6000,
                       valid_from=self.store.today, unit="pack"))
        order = convert_quote(self.store, quote.id)
        self.assertEqual((order.lines[0].unit_price, order.lines[0].net,
                          order.lines[0].tax, order.shipping_charge, order.total),
                         (5400, 10260, 2052, 1800, 14472))
        self.assertEqual(
            price_lines(self.store, self.customer("C-STD"),
                        [("FILTER", 1, "pack")]).lines[0].unit_price, 6000)
        self.assertEqual((self.inv.reserved_for(quote.id), self.inv.reserved_for(order.id)),
                         (0, 12))
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual(self.store.shipments["SH-000001"].cogs, 5280)
        record_payment(self.store, "C-SIL", 14472)
        silver = self.customer("C-SIL")
        self.assertEqual((invoice.status, silver.loyalty_credit), ("paid", 103))
        self.store.clock.advance(10)
        record = create_return(self.store, invoice.number, {1: 1})
        self.assertEqual((record.lines[0].taxable, record.lines[0].tax, record.fee,
                          record.refund_total, record.restock_value),
                         (5130, 1026, 770, 5386, 2640))
        self.assertEqual((silver.account_credit, silver.loyalty_credit), (5386, 51))
        self.assertEqual(
            stock_valuation(self.store),
            {"rows": [{"sku": "FILTER", "warehouse": "MAIN", "qty": 8, "value": 3560}],
             "total": 3560},
        )
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 10260, "shipping": 1800, "tax": 1386,
              "credits": 4360, "net_sales": 7700, "cogs": 2640, "margin": 5060}],
        )
        self.assertEqual(sales_by_product(self.store),
                         [{"sku": "FILTER", "units": 6, "merchandise": 5130}])

    def test_faulty_returns_on_a_mixed_invoice_refund_shipping_by_singles(self):
        """R68 R71 R73 R79 R81 R16 R89: shipping refund follows the singles."""
        stock(self.store, "FILTER", 9)
        order = place_order(self.store, "C-STD", [("FILTER", 1, "pack"), ("FILTER", 3)])
        invoice = ship_and_invoice(self.store, order.id, {1: 1, 2: 3})
        self.assertEqual(
            ([(line.taxable, line.tax) for line in invoice.lines], invoice.shipping,
             invoice.shipping_tax, invoice.total),
            ([(5400, 1080), (2997, 599)], 1800, 360, 12236),
        )
        record_payment(self.store, "C-STD", 5000)
        single = create_return(self.store, invoice.number, {2: 1}, reason="faulty")
        self.assertEqual((single.lines[0].taxable, single.lines[0].tax, single.shipping,
                          single.shipping_tax, single.refund_total),
                         (999, 200, 200, 40, 1439))
        self.assertEqual(invoice.balance, 5797)
        pack = create_return(self.store, invoice.number, {1: 1}, reason="faulty")
        self.assertEqual((pack.shipping, pack.shipping_tax, pack.refund_total),
                         (1200, 240, 7920))
        standard = self.customer("C-STD")
        self.assertEqual((invoice.status, invoice.balance, standard.account_credit),
                         ("paid", 0, 2123))
        self.assertEqual(credit_exposure(self.store, "C-STD"), -2123)
        self.assertEqual(sales_by_product(self.store),
                         [{"sku": "FILTER", "units": 2, "merchandise": 1998}])
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 8397, "shipping": 1800, "tax": 479,
              "credits": 7799, "net_sales": 2398, "cogs": 4050, "margin": -1652}],
        )
        self.assertEqual(self.inv.on_hand("FILTER"), 0)

    def test_margin_floor_on_a_pack_in_a_document_rounding_region(self):
        """R22 R26 R27 R31 R63 R67 R68 R74: floor at pack cost, tax per document."""
        add_customer(self.store, "C-DOCG", tier="gold", region="DOC")
        add_promo(self.store, "SAVE10")
        stock(self.store, "FILTER", 6, cost=800)
        stock(self.store, "WIDGET", 2)
        order = place_order(self.store, "C-DOCG", [("FILTER", 1, "pack"), ("WIDGET", 2)],
                            promo_codes=["SAVE10"])
        self.assertEqual(
            [(line.tier_discount, line.promo_discount, line.net, line.tax)
             for line in order.lines],
            [(120, 0, 5280, 435), (200, 180, 1620, 134)],
        )
        self.assertEqual((order.shipping_charge, order.shipping_tax, order.total),
                         (1800, 149, 9418))
        first = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual(
            (first.lines[0].gross, first.lines[0].discount, first.shipping,
             first.shipping_tax, first.total),
            (5400, 120, 1350, 112, 7177),
        )
        second = ship_and_invoice(self.store, order.id, {2: 2})
        self.assertEqual((second.shipping, second.shipping_tax, second.total),
                         (450, 37, 2241))
        record_payment(self.store, "C-DOCG", 9418)
        self.assertEqual(self.customer("C-DOCG").loyalty_credit, 138)

    def test_closed_pack_order_exposure_decides_a_credit_hold(self):
        """R16 R17 R53 R54 R59 R68 R71: exposure of shipped, uninvoiced packs."""
        add_customer(self.store, "C-LIM", credit_limit=12500)
        stock(self.store, "FILTER", 9)
        stock(self.store, "WASHER", 36)
        first = place_order(self.store, "C-LIM", [("FILTER", 1, "pack"), ("FILTER", 3)])
        self.assertEqual((first.status, first.total), ("confirmed", 12236))
        shipment = ship(self.store, first.id, "MAIN", {1: 1})
        cancel(self.store, first.id)
        self.assertEqual((first.status, credit_exposure(self.store, "C-LIM")),
                         ("closed", 7920))
        second = place_order(self.store, "C-LIM", [("WASHER", 3, "pack")])
        self.assertEqual((second.status, second.total), ("on_hold", 4968))
        self.assertEqual(self.inv.reserved_for(second.id), 0)
        invoice = invoice_shipment(self.store, shipment.id)
        self.assertEqual((invoice.shipping, invoice.shipping_tax, invoice.total),
                         (1200, 240, 7920))
        self.assertEqual((second.status, credit_exposure(self.store, "C-LIM")),
                         ("on_hold", 7920))
        record_payment(self.store, "C-LIM", 7920)
        self.assertEqual((second.status, self.inv.reserved_for(second.id, 1, "MAIN")),
                         ("confirmed", 36))
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 4968)

    def test_inclusive_region_express_packs_parcels_and_damaged_return(self):
        """R12 R32 R34 R62 R64 R65 R67 R68 R79 R80 R82: packs with tax included."""
        add_customer(self.store, "C-INC", region="INC")
        stock(self.store, "FILTER", 24)
        order = place_order(self.store, "C-INC", [("FILTER", 4, "pack")],
                            shipping_method="express")
        self.assertEqual(
            (order.lines[0].unit_price, order.lines[0].taxable, order.lines[0].tax,
             order.shipping_charge, order.shipping_tax, order.total),
            (5000, 16667, 3333, 2500, 500, 23000),
        )
        shipment = ship(self.store, order.id, "MAIN", {1: 3})
        self.assertEqual((shipment.parcels, shipment.cogs), (1, 8100))
        first = invoice_shipment(self.store, shipment.id)
        self.assertEqual((first.lines[0].taxable, first.lines[0].tax, first.shipping,
                          first.shipping_tax, first.total),
                         (12500, 2500, 1875, 375, 17250))
        second = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((second.lines[0].taxable, second.lines[0].tax, second.total),
                         (4167, 833, 5750))
        record = create_return(self.store, first.number, {1: 1}, condition="damaged")
        self.assertEqual((record.lines[0].taxable, record.lines[0].tax, record.fee,
                          record.refund_total), (4167, 833, 2084, 2916))
        self.assertEqual((first.balance, self.inv.on_hand("FILTER")), (14334, 0))
        self.assertEqual(sales_by_product(self.store),
                         [{"sku": "FILTER", "units": 18, "merchandise": 12500}])
        self.assertEqual(credit_exposure(self.store, "C-INC"), 20084)

    def test_back_orders_of_pack_and_single_orders_compete_for_receipts(self):
        """R38 R39 R37 R58 R67 R68 R74: oldest back-order first, packs stay whole."""
        packs = place_order(self.store, "C-STD", [("FILTER", 2, "pack")])
        singles = place_order(self.store, "C-SIL", [("FILTER", 4)])
        self.assertEqual((self.inv.backordered(packs.id), self.inv.backordered(singles.id)),
                         (12, 4))
        self.store.clock.advance(1)
        receive_stock(self.store, "FILTER", "MAIN", 9)
        self.assertEqual(
            (self.inv.reserved_for(packs.id), self.inv.backordered(packs.id),
             self.inv.reserved_for(singles.id), self.inv.backordered(singles.id)),
            (6, 6, 3, 1),
        )
        receive_stock(self.store, "FILTER", "EAST", 4)
        self.assertEqual(
            (self.inv.backordered(packs.id), self.inv.reserved_for(singles.id, 1, "EAST"),
             self.inv.backordered(singles.id)), (6, 1, 0))
        receive_stock(self.store, "FILTER", "EAST", 3)
        self.assertEqual((self.inv.reserved_for(packs.id, 1, "EAST"),
                          self.inv.backordered(packs.id)), (6, 0))
        self.assertEqual(self.store.audit.kinds().count("backorder.filled"), 4)
        pack_invoices = [invoice_shipment(self.store, shipment.id)
                         for shipment in ship_available(self.store, packs.id)]
        self.assertEqual([(invoice.lines[0].qty, invoice.total)
                          for invoice in pack_invoices], [(1, 7560), (1, 7560)])
        single_invoices = [invoice_shipment(self.store, shipment.id)
                           for shipment in ship_available(self.store, singles.id)]
        self.assertEqual(singles.total, 5635)
        self.assertEqual([(invoice.lines[0].qty, invoice.total)
                          for invoice in single_invoices], [(3, 4226), (1, 1409)])
        record_payment(self.store, "C-SIL", 5635)
        self.assertEqual(self.customer("C-SIL").loyalty_credit, 37)
        self.assertEqual(self.inv.on_hand("FILTER"), 0)

    def test_save_and_load_between_pack_shipments(self):
        """R85 R39 R58 R67 R81 R82: a reloaded store finishes a pack order alike."""
        stock(self.store, "WASHER", 30, cost=28)
        order = place_order(self.store, "C-GOLD", [("WASHER", 4, "pack"), ("WASHER", 4)])
        self.assertEqual((order.lines[0].unit_price, order.lines[1].unit_price), (1080, 100))
        ship_and_invoice(self.store, order.id, {1: 1})
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "store.json")
        self.store.save(path)
        loaded = Store.load(path, Clock(self.store.today))
        for each in (self.store, loaded):
            self.assertEqual((each.inventory.reserved_for(order.id, 1),
                              each.inventory.reserved_for(order.id, 2),
                              each.inventory.backordered(order.id)), (12, 4, 24))
            receive_stock(each, "WASHER", "MAIN", 22, 31)
            self.assertEqual(each.inventory.backordered(order.id), 0)
            shipment = ship_available(each, order.id)[0]
            self.assertEqual(([(line.line_no, line.qty) for line in shipment.lines],
                              shipment.cogs), ([(1, 3), (2, 4)], 1186))
            invoice = invoice_shipment(each, shipment.id)
            self.assertEqual(invoice.total + each.invoices["INV-2024-0001"].total,
                             order.total)
            record = create_return(each, invoice.number, {1: 2})
            lot = each.inventory.lots[-1]
            self.assertEqual((lot.qty, lot.unit_cost, record.restock_value),
                             (24, 30, 720))
        self.assertEqual(loaded.to_dict(), self.store.to_dict())


class PackCliTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "shop.json")
        self.today = "2024-03-01"
        self.ok("init")
        self.ok("add-warehouse", "MAIN", "--priority", "1")
        self.ok("add-region", "DOM", "--rate", "standard=2000")
        self.ok("add-product", "FILTER", "Filter", "--cost", "4.50", "--weight", "900",
                "--volume", "3000", "--pack-size", "6")
        self.ok("add-product", "WIDGET", "Widget", "--cost", "4.00", "--weight", "500")
        self.ok("set-price", "FILTER", "9.99", "--from", "2024-01-01")
        self.ok("set-price", "FILTER", "54.00", "--unit", "pack", "--from", "2024-01-01")
        self.ok("set-price", "FILTER", "50", "--unit", "pack", "--min-qty", "4",
                "--from", "2024-01-01")
        self.ok("set-price", "WIDGET", "10.00", "--from", "2024-01-01")
        self.ok("add-customer", "C-1", "Pack buyer", "--credit-limit", "5000")
        self.ok("receive", "FILTER", "MAIN", "20")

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

    def test_r90_master_data_options(self):
        store = self.load()
        self.assertEqual((store.catalog.get("FILTER").pack_size,
                          store.catalog.get("WIDGET").pack_size), (6, None))
        self.assertEqual([(entry.unit, entry.min_qty, entry.unit_price)
                          for entry in store.catalog.price_lists["retail"]],
                         [("each", 1, 999), ("pack", 1, 5400), ("pack", 4, 5000),
                          ("each", 1, 1000)])

    def test_r90_order_ship_return_and_reports_with_packs(self):
        self.assertEqual(self.ok("order", "C-1", "FILTER:pack=2", "FILTER=3"),
                         "order SO-000001 confirmed total USD 187.16\n")
        self.assertEqual(
            self.ok("ship", "SO-000001"),
            "shipment SH-000001 from MAIN: 15 units in 1 parcels, "
            "invoice INV-2024-0001 total USD 187.16\n",
        )
        self.assertEqual(self.ok("report", "products"),
                         "FILTER units=15 merchandise=USD 137.97\n")
        self.assertEqual(
            self.ok("return", "INV-2024-0001", "1=1"),
            "return RET-000001 refund USD 56.70 fee USD 8.10 credit note CN-2024-0001\n",
        )
        self.assertEqual(self.ok("report", "products"),
                         "FILTER units=9 merchandise=USD 83.97\n")
        self.assertEqual(self.ok("report", "stock"),
                         "FILTER MAIN qty=11 value=USD 49.50\ntotal USD 49.50\n")

    def test_r90_partial_shipment_of_packs(self):
        self.ok("order", "C-1", "FILTER:pack=3")
        self.assertEqual(
            self.ok("ship", "SO-000001", "1=2", "--warehouse", "MAIN"),
            "shipment SH-000001 from MAIN: 12 units in 1 parcels, "
            "invoice INV-2024-0001 total USD 144.00\n",
        )
        store = self.load()
        self.assertEqual((store.orders["SO-000001"].lines[0].qty_shipped,
                          store.inventory.on_hand("FILTER"),
                          store.inventory.reserved_for("SO-000001")), (2, 8, 6))

    def test_r90_quote_with_packs(self):
        self.assertEqual(self.ok("quote", "C-1", "FILTER:pack=4", "--hold"),
                         "quote Q-000001 valid until 2024-03-31 total USD 240.00\n")
        store = self.load()
        self.assertEqual(store.inventory.reserved_for("Q-000001"), 18)
        self.assertEqual(self.ok("report", "products"), "")

    def test_r90_explicit_each_unit(self):
        self.ok("receive", "WIDGET", "MAIN", "5")
        self.assertEqual(self.ok("order", "C-1", "WIDGET:each=2", "FILTER:each=1"),
                         "order SO-000001 confirmed total USD 46.79\n")

    def test_r90_pack_errors_leave_the_file_unchanged(self):
        before = self.file_bytes()
        for args in (("order", "C-1", "FILTER:box=1"),
                     ("order", "C-1", "WIDGET:pack=1"),
                     ("order", "C-1", "FILTER:pack=0"),
                     ("add-product", "BAD", "Bad", "--pack-size", "1"),
                     ("set-price", "WIDGET", "90", "--unit", "pack"),
                     ("set-price", "FILTER", "90", "--unit", "crate")):
            code, out, err = self.run_cli(*args)
            self.assertEqual((code, out), (2, ""), args)
            self.assertTrue(err.startswith("error: "), args)
        self.assertEqual(self.file_bytes(), before)


if __name__ == "__main__":
    unittest.main()
