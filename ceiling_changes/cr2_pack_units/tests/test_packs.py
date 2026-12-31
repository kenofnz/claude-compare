"""Packs: a second selling unit with stock, weight and cost kept in singles."""

import json
import os
import tempfile
import unittest
from datetime import date

from workshop.catalog import PriceEntry, Product
from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.errors import (
    InsufficientStockError,
    NotFoundError,
    PriceNotFoundError,
    ShippingError,
    ValidationError,
)
from workshop.inventory import receive_stock
from workshop.invoicing import CreditLine, invoice_shipment, issue_credit_note
from workshop.orders import cancel, place_order, ship, ship_available
from workshop.pricing import price_lines
from workshop.quotes import (
    accept_quote,
    convert_quote,
    create_quote,
    quote_totals,
    revise_quote,
    send_quote,
)
from workshop.reports import sales_by_period, sales_by_product, stock_valuation
from workshop.returns import create_return
from workshop.store import SCHEMA_VERSION, Store

from .support import (
    PRICES_FROM,
    START,
    add_customer,
    add_pack_products,
    add_promo,
    make_store,
    ship_and_invoice,
    stock,
)

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "store_v2.json")
FIXTURE_DAY = date(2024, 3, 3)


class PackCase(unittest.TestCase):
    def setUp(self):
        self.store = add_pack_products(make_store())
        self.inv = self.store.inventory

    def priced(self, items, customer="C-STD", promo_codes=()):
        return price_lines(
            self.store, self.store.customers.get(customer), items, promo_codes
        ).lines

    def price(self, sku, min_qty, unit_price, list_code="retail", unit="each",
              valid_from=PRICES_FROM):
        self.store.catalog.add_price(
            list_code,
            PriceEntry(sku=sku, min_qty=min_qty, unit_price=unit_price,
                       valid_from=valid_from, unit=unit),
        )

    def reserved(self, order_id, line_no=None, warehouse=None):
        return self.inv.reserved_for(order_id, line_no, warehouse)


class ProductAndItemTests(PackCase):
    def test_r8_pack_size_must_be_at_least_two(self):
        for size in (1, 0, -3, True, 2.5, "12"):
            with self.assertRaises(ValidationError):
                self.store.catalog.add_product(
                    Product(sku="BAD", name="Bad", pack_size=size))
        self.assertIsNone(Product(sku="PLAIN", name="Plain").pack_size)
        self.store.catalog.add_product(Product(sku="PAIR", name="Pair", pack_size=2))

    def test_r8_pack_size_must_be_a_multiple_of_the_quantity_step(self):
        with self.assertRaises(ValidationError):
            self.store.catalog.add_product(
                Product(sku="BAD", name="Bad", quantity_step=4, pack_size=10))
        self.store.catalog.add_product(
            Product(sku="GOOD", name="Good", quantity_step=4, pack_size=8))

    def test_r9_pack_items_need_a_product_sold_in_packs(self):
        stock(self.store, "WIDGET", 20)
        for attempt in (place_order, create_quote):
            with self.assertRaises(ValidationError):
                attempt(self.store, "C-STD", [("WIDGET", 1, "pack")])
        self.assertEqual((self.store.orders, self.store.quotes), ({}, {}))

    def test_r9_unit_must_be_each_or_pack(self):
        for unit in ("box", "", None, "PACK"):
            with self.assertRaises(ValidationError):
                self.priced([("WASHER", 4, unit)])
        self.assertEqual(self.priced([("WASHER", 4, "each")])[0].gross, 400)
        self.assertEqual(self.priced([("WASHER", 4)])[0].gross, 400)

    def test_r9_pack_quantity_must_be_a_positive_integer(self):
        for qty in (0, -1, 1.5, True, "2"):
            with self.assertRaises(ValidationError):
                self.priced([("WASHER", qty, "pack")])
        with self.assertRaises(NotFoundError):
            self.priced([("NOPE", 1, "pack")])
        self.store.catalog.deactivate("FILTER")
        with self.assertRaises(ValidationError):
            self.priced([("FILTER", 1, "pack")])

    def test_r9_quantity_step_applies_to_singles_only(self):
        with self.assertRaises(ValidationError):
            self.priced([("WASHER", 6)])
        lines = self.priced([("WASHER", 8), ("WASHER", 1, "pack"), ("WASHER", 5, "pack")])
        self.assertEqual([line.qty for line in lines], [8, 1, 5])

    def test_r10_pack_price_entries_are_validated(self):
        with self.assertRaises(ValidationError):
            self.price("WIDGET", 1, 9000, unit="pack")
        with self.assertRaises(ValidationError):
            self.price("FILTER", 1, 9000, unit="box")
        with self.assertRaises(NotFoundError):
            self.price("NOPE", 1, 9000, unit="pack")
        with self.assertRaises(ValidationError):
            self.price("FILTER", 0, 9000, unit="pack")
        self.assertEqual(len(self.store.catalog.price_lists["retail"]), 14)
        self.assertEqual(
            PriceEntry(sku="FILTER", min_qty=1, unit_price=1, valid_from=START).unit,
            "each")


class PackPricingTests(PackCase):
    def test_r12_pack_without_pack_price_uses_the_single_price_break(self):
        for packs, unit_price in ((1, 1200), (2, 1080), (4, 1080), (5, 1020), (9, 1020)):
            line = self.priced([("WASHER", packs, "pack")])[0]
            self.assertEqual((line.qty, line.unit_price, line.gross),
                             (packs, unit_price, unit_price * packs))

    def test_r12_pack_prices_break_on_the_number_of_packs(self):
        for packs, unit_price in ((1, 5400), (3, 5400), (4, 5000), (7, 5000)):
            line = self.priced([("FILTER", packs, "pack")])[0]
            self.assertEqual((line.unit_price, line.gross),
                             (unit_price, unit_price * packs))

    def test_r12_single_lines_never_use_pack_prices(self):
        lines = self.priced([("FILTER", 6), ("FILTER", 24)])
        self.assertEqual([(line.unit_price, line.gross) for line in lines],
                         [(999, 5994), (999, 23976)])

    def test_r18_pack_and_single_lines_do_not_pool(self):
        lines = self.priced([("WASHER", 12), ("WASHER", 1, "pack"), ("WASHER", 12)])
        self.assertEqual([(line.unit_price, line.gross) for line in lines],
                         [(100, 1200), (1200, 1200), (100, 1200)])

    def test_r13_retail_pack_price_beats_a_customer_single_price(self):
        add_customer(self.store, "C-TRADE", price_list="trade")
        self.price("FILTER", 1, 950, list_code="trade")
        lines = self.priced([("FILTER", 1, "pack"), ("FILTER", 6)], "C-TRADE")
        self.assertEqual([line.unit_price for line in lines], [5400, 950])

    def test_r13_customer_pack_price_wins_over_retail_pack_price(self):
        add_customer(self.store, "C-TRADE", price_list="trade")
        self.price("FILTER", 1, 5200, list_code="trade", unit="pack")
        lines = self.priced([("FILTER", 4, "pack"), ("FILTER", 1, "pack")], "C-TRADE")
        self.assertEqual([line.unit_price for line in lines], [5200, 5200])
        self.assertEqual(self.priced([("FILTER", 4, "pack")])[0].unit_price, 5000)

    def test_r13_derived_pack_price_follows_the_single_price_fallback(self):
        add_customer(self.store, "C-TRADE", price_list="trade")
        self.price("WASHER", 1, 95, list_code="trade")
        lines = self.priced([("WASHER", 1, "pack"), ("WASHER", 2, "pack")], "C-TRADE")
        self.assertEqual([line.unit_price for line in lines], [1140, 1140])

    def test_r13_pack_prices_are_not_inherited_from_the_parent(self):
        lines = self.priced([("FILTER-XL", 1, "pack"), ("FILTER-XL", 4, "pack"),
                             ("FILTER-XL", 2)])
        self.assertEqual([(line.unit_price, line.gross) for line in lines],
                         [(3996, 3996), (3996, 15984), (999, 1998)])

    def test_r11_r12_pack_prices_are_date_effective(self):
        self.price("FILTER", 1, 5100, unit="pack", valid_from=date(2024, 3, 10))
        self.assertEqual(self.priced([("FILTER", 1, "pack")])[0].unit_price, 5400)
        self.store.clock.set(date(2024, 3, 10))
        self.assertEqual(self.priced([("FILTER", 1, "pack")])[0].unit_price, 5100)
        self.assertEqual(self.priced([("FILTER", 4, "pack")])[0].unit_price, 5000)

    def test_r13_no_price_for_a_pack(self):
        self.store.catalog.add_product(Product(sku="BARE", name="Bare", pack_size=3))
        with self.assertRaises(PriceNotFoundError):
            self.priced([("BARE", 1, "pack")])
        self.price("BARE", 1, 250)
        self.assertEqual(self.priced([("BARE", 2, "pack")])[0].gross, 1500)

    def test_r19_r24_tier_and_promo_work_on_the_pack_line(self):
        add_promo(self.store, "SAVE10")
        line = self.priced([("FILTER", 1, "pack")], "C-GOLD", ["SAVE10"])[0]
        self.assertEqual(
            (line.gross, line.tier_discount, line.promo_discount, line.net,
             line.floor_applied),
            (5400, 540, 486, 4374, False),
        )

    def test_r27_margin_floor_uses_the_cost_of_every_single_in_the_pack(self):
        stock(self.store, "FILTER", 6, cost=800)
        line = self.priced([("FILTER", 1, "pack")], "C-GOLD")[0]
        self.assertEqual((line.tier_discount, line.net, line.floor_applied),
                         (120, 5280, True))

    def test_r41_pack_cost_estimate_walks_lots_then_standard_cost(self):
        stock(self.store, "FILTER", 4, cost=800)
        line = self.priced([("FILTER", 1, "pack")], "C-GOLD")[0]
        self.assertEqual((line.net, line.floor_applied), (4860, False))
        stock(self.store, "FILTER", 1, cost=1000)
        line = self.priced([("FILTER", 1, "pack")], "C-GOLD")[0]
        self.assertEqual((line.net, line.floor_applied), (5115, True))


class PackStockTests(PackCase):
    def test_r36_pack_order_reserves_singles(self):
        stock(self.store, "FILTER", 20)
        order = place_order(self.store, "C-STD", [("FILTER", 2, "pack")])
        self.assertEqual(self.reserved(order.id, 1, "MAIN"), 12)
        self.assertEqual(self.inv.available("FILTER", "MAIN", START), 8)
        self.assertEqual(self.inv.backordered(order.id), 0)

    def test_r37_first_warehouse_with_the_whole_quantity_supplies_it(self):
        stock(self.store, "FILTER", 10)
        stock(self.store, "FILTER", 12, "EAST")
        order = place_order(self.store, "C-STD", [("FILTER", 2, "pack")])
        self.assertEqual((self.reserved(order.id, 1, "MAIN"),
                          self.reserved(order.id, 1, "EAST")), (0, 12))

    def test_r37_split_across_warehouses_in_whole_packs(self):
        stock(self.store, "FILTER", 10)
        stock(self.store, "FILTER", 8, "EAST")
        order = place_order(self.store, "C-STD", [("FILTER", 2, "pack")])
        self.assertEqual((self.reserved(order.id, 1, "MAIN"),
                          self.reserved(order.id, 1, "EAST")), (6, 6))
        self.assertEqual(self.inv.backordered(order.id), 0)
        self.assertEqual((self.inv.available("FILTER", "MAIN", START),
                          self.inv.available("FILTER", "EAST", START)), (4, 2))

    def test_r38_loose_singles_do_not_make_a_pack(self):
        stock(self.store, "FILTER", 5)
        stock(self.store, "FILTER", 5, "EAST")
        order = place_order(self.store, "C-STD", [("FILTER", 1, "pack")])
        self.assertEqual((self.reserved(order.id), self.inv.backordered(order.id, 1)),
                         (0, 6))
        singles = place_order(self.store, "C-STD", [("FILTER", 7)])
        self.assertEqual((self.reserved(singles.id, 1, "MAIN"),
                          self.reserved(singles.id, 1, "EAST")), (5, 2))

    def test_r38_shortfall_is_back_ordered_in_singles(self):
        stock(self.store, "FILTER", 8)
        order = place_order(self.store, "C-STD", [("FILTER", 3, "pack")])
        self.assertEqual((self.reserved(order.id), self.inv.backordered(order.id)),
                         (6, 12))

    def test_r39_back_orders_fill_in_whole_packs(self):
        stock(self.store, "FILTER", 8)
        order = place_order(self.store, "C-STD", [("FILTER", 3, "pack")])
        receive_stock(self.store, "FILTER", "MAIN", 5)
        self.assertEqual((self.reserved(order.id), self.inv.backordered(order.id)),
                         (12, 6))
        receive_stock(self.store, "FILTER", "MAIN", 4)
        self.assertEqual((self.reserved(order.id), self.inv.backordered(order.id)),
                         (12, 6))
        receive_stock(self.store, "FILTER", "EAST", 6)
        self.assertEqual((self.reserved(order.id, 1, "MAIN"),
                          self.reserved(order.id, 1, "EAST"),
                          self.inv.backordered(order.id)), (12, 6, 0))
        self.assertEqual(self.inv.available("FILTER", "MAIN", START), 5)

    def test_r55_pack_and_single_lines_share_the_stock_in_line_order(self):
        stock(self.store, "FILTER", 8)
        order = place_order(self.store, "C-STD", [("FILTER", 1, "pack"), ("FILTER", 3)])
        self.assertEqual((self.reserved(order.id, 1), self.reserved(order.id, 2),
                          self.inv.backordered(order.id, 2)), (6, 2, 1))

    def test_r49_quote_holds_whole_packs_only(self):
        stock(self.store, "FILTER", 10)
        quote = create_quote(self.store, "C-STD", [("FILTER", 2, "pack")],
                             hold_stock=True)
        self.assertEqual(self.reserved(quote.id, 1, "MAIN"), 6)
        self.assertEqual(self.inv.backordered(quote.id), 0)
        self.assertEqual(self.inv.reservations[0].expires, date(2024, 3, 8))


class PackShippingTests(PackCase):
    def test_r56_shipped_quantities_count_packs(self):
        stock(self.store, "FILTER", 20)
        order = place_order(self.store, "C-STD", [("FILTER", 2, "pack")])
        shipment = ship(self.store, order.id, "MAIN", {1: 1})
        self.assertEqual((shipment.lines[0].qty, order.lines[0].qty_shipped,
                          order.status), (1, 1, "partially_shipped"))
        self.assertEqual((self.inv.on_hand("FILTER", "MAIN"), self.reserved(order.id)),
                         (14, 6))
        with self.assertRaises(InsufficientStockError):
            ship(self.store, order.id, "MAIN", {1: 2})
        ship(self.store, order.id, "MAIN", {1: 1})
        self.assertEqual((order.status, self.inv.on_hand("FILTER", "MAIN")),
                         ("shipped", 8))

    def test_r56_a_warehouse_ships_only_the_packs_reserved_there(self):
        stock(self.store, "FILTER", 10)
        stock(self.store, "FILTER", 8, "EAST")
        order = place_order(self.store, "C-STD", [("FILTER", 2, "pack")])
        with self.assertRaises(InsufficientStockError):
            ship(self.store, order.id, "MAIN", {1: 2})
        self.assertEqual(self.inv.on_hand("FILTER"), 18)
        self.assertNotIn("SH", self.store.sequences)
        self.assertEqual(ship(self.store, order.id, "EAST", {1: 1}).id, "SH-000001")
        self.assertEqual((self.inv.on_hand("FILTER", "EAST"), order.status),
                         (2, "partially_shipped"))

    def test_r58_ship_available_sends_packs_from_each_warehouse(self):
        stock(self.store, "FILTER", 10)
        stock(self.store, "FILTER", 8, "EAST")
        order = place_order(self.store, "C-STD", [("FILTER", 2, "pack")])
        shipments = ship_available(self.store, order.id)
        self.assertEqual([(shipment.warehouse, shipment.lines[0].qty)
                          for shipment in shipments], [("MAIN", 1), ("EAST", 1)])
        self.assertEqual((order.status, self.inv.on_hand("FILTER")), ("shipped", 6))

    def test_r58_ship_available_sends_a_single_reserved_pack(self):
        stock(self.store, "FILTER", 8)
        order = place_order(self.store, "C-STD", [("FILTER", 3, "pack")])
        shipments = ship_available(self.store, order.id)
        self.assertEqual([shipment.lines[0].qty for shipment in shipments], [1])
        self.assertEqual((order.lines[0].qty_shipped, order.status),
                         (1, "partially_shipped"))

    def test_r40_cost_of_goods_is_fifo_over_the_singles(self):
        stock(self.store, "FILTER", 4, cost=400)
        stock(self.store, "FILTER", 10, cost=460)
        order = place_order(self.store, "C-STD", [("FILTER", 2, "pack")])
        first = ship(self.store, order.id, "MAIN", {1: 1})
        second = ship(self.store, order.id, "MAIN", {1: 1})
        self.assertEqual((first.lines[0].cogs, second.lines[0].cogs), (2520, 2760))
        self.assertEqual(stock_valuation(self.store)["total"], 920)

    def test_r65_a_pack_is_never_split_between_parcels(self):
        stock(self.store, "FILTER", 84)
        packs = place_order(self.store, "C-STD", [("FILTER", 7, "pack")])
        singles = place_order(self.store, "C-STD", [("FILTER", 42)])
        self.assertEqual(ship(self.store, packs.id, "MAIN", {1: 7}).parcels, 3)
        self.assertEqual(ship(self.store, singles.id, "MAIN", {1: 42}).parcels, 2)

    def test_r65_parcels_mix_packs_and_singles_in_line_order(self):
        stock(self.store, "FILTER", 30)
        order = place_order(self.store, "C-STD", [("FILTER", 3, "pack"), ("FILTER", 5)])
        self.assertEqual(ship(self.store, order.id, "MAIN", {1: 3, 2: 5}).parcels, 2)

    def test_r65_a_pack_heavier_than_the_parcel_limit_cannot_ship(self):
        self.store.config.max_parcel_grams = 5000
        stock(self.store, "FILTER", 12)
        order = place_order(self.store, "C-STD", [("FILTER", 1, "pack"), ("FILTER", 6)])
        with self.assertRaises(ShippingError):
            ship(self.store, order.id, "MAIN", {1: 1})
        self.assertEqual((self.inv.on_hand("FILTER"), order.status, self.store.shipments),
                         (12, "confirmed", {}))
        self.assertEqual(ship(self.store, order.id, "MAIN", {2: 6}).parcels, 2)

    def test_r61_r62_shipping_charge_weighs_every_single(self):
        order = place_order(self.store, "C-STD", [("WASHER", 3, "pack")])
        self.assertEqual((order.lines[0].gross, order.lines[0].tax,
                          order.shipping_charge, order.shipping_tax, order.total),
                         (3240, 648, 900, 180, 4968))

    def test_r61_volumetric_weight_counts_every_single(self):
        self.store.catalog.add_product(
            Product(sku="FOAM", name="Foam", weight_grams=10, volume_cm3=600,
                    pack_size=10))
        self.price("FOAM", 1, 50)
        order = place_order(self.store, "C-STD", [("FOAM", 5, "pack")])
        self.assertEqual((order.lines[0].gross, order.shipping_charge), (2500, 1800))

    def test_r59_closing_cancels_the_unshipped_packs(self):
        stock(self.store, "FILTER", 20)
        order = place_order(self.store, "C-STD", [("FILTER", 3, "pack")])
        ship(self.store, order.id, "MAIN", {1: 1})
        cancel(self.store, order.id)
        line = order.lines[0]
        self.assertEqual((order.status, line.qty_shipped, line.qty_cancelled),
                         ("closed", 1, 2))
        self.assertEqual(self.inv.available("FILTER", "MAIN", START), 14)


class PackInvoiceTests(PackCase):
    def test_r67_invoice_line_counts_packs(self):
        stock(self.store, "FILTER", 12)
        order = place_order(self.store, "C-STD", [("FILTER", 2, "pack")])
        self.assertEqual(order.total, 15120)
        invoice = ship_and_invoice(self.store, order.id, {1: 1})
        line = invoice.lines[0]
        self.assertEqual((line.qty, line.gross, line.discount, line.taxable, line.tax),
                         (1, 5400, 0, 5400, 1080))
        self.assertEqual((invoice.shipping, invoice.shipping_tax, invoice.total),
                         (900, 180, 7560))
        self.assertEqual(order.lines[0].qty_invoiced, 1)

    def test_r67_discount_is_prorated_by_packs(self):
        stock(self.store, "FILTER", 12)
        order = place_order(self.store, "C-GOLD", [("FILTER", 2, "pack")])
        invoice = ship_and_invoice(self.store, order.id, {1: 1})
        line = invoice.lines[0]
        self.assertEqual((line.gross, line.discount, line.taxable, line.tax),
                         (5400, 540, 4860, 972))

    def test_r67_r68_three_partial_invoices_add_up(self):
        stock(self.store, "WASHER", 60)
        order = place_order(self.store, "C-SIL", [("WASHER", 5, "pack")])
        self.assertEqual((order.lines[0].unit_price, order.lines[0].net, order.total),
                         (1020, 4845, 6894))
        invoices = [ship_and_invoice(self.store, order.id, {1: packs})
                    for packs in (2, 2, 1)]
        self.assertEqual(
            [(invoice.lines[0].gross, invoice.lines[0].discount,
              invoice.lines[0].taxable, invoice.lines[0].tax, invoice.shipping,
              invoice.shipping_tax, invoice.total) for invoice in invoices],
            [(2040, 102, 1938, 388, 360, 72, 2758),
             (2040, 102, 1938, 387, 360, 72, 2757),
             (1020, 51, 969, 194, 180, 36, 1379)],
        )

    def test_r68_shipping_is_prorated_by_singles(self):
        stock(self.store, "FILTER", 9)
        order = place_order(self.store, "C-STD", [("FILTER", 1, "pack"), ("FILTER", 3)])
        self.assertEqual((order.shipping_charge, order.shipping_tax, order.total),
                         (1800, 360, 12236))
        first = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((first.shipping, first.shipping_tax, first.total),
                         (1200, 240, 7920))
        second = ship_and_invoice(self.store, order.id, {2: 3})
        self.assertEqual((second.shipping, second.shipping_tax, second.total),
                         (600, 120, 4316))

    def test_r16_exposure_moves_to_invoices_cent_for_cent(self):
        stock(self.store, "FILTER", 9)
        order = place_order(self.store, "C-STD", [("FILTER", 1, "pack"), ("FILTER", 3)])
        self.assertEqual(credit_exposure(self.store, "C-STD"), 12236)
        ship(self.store, order.id, "MAIN", {2: 2})
        self.assertEqual(credit_exposure(self.store, "C-STD"), 12236)
        invoice = invoice_shipment(self.store, "SH-000001")
        self.assertEqual((invoice.shipping, invoice.total), (400, 2877))
        self.assertEqual(credit_exposure(self.store, "C-STD"), 12236)

    def test_r16_shipping_exposure_of_a_closed_order_counts_singles(self):
        stock(self.store, "FILTER", 9)
        order = place_order(self.store, "C-STD", [("FILTER", 1, "pack"), ("FILTER", 3)])
        ship(self.store, order.id, "MAIN", {1: 1})
        cancel(self.store, order.id)
        self.assertEqual(credit_exposure(self.store, "C-STD"), 7920)
        invoice = invoice_shipment(self.store, "SH-000001")
        self.assertEqual((invoice.total, credit_exposure(self.store, "C-STD")),
                         (7920, 7920))


class PackReturnTests(PackCase):
    def invoiced(self, items, customer="C-STD"):
        order = place_order(self.store, customer, items)
        quantities = {line.line_no: line.qty for line in order.lines}
        return order, ship_and_invoice(self.store, order.id, quantities)

    def test_r78_returned_quantities_count_packs(self):
        stock(self.store, "FILTER", 12)
        order, invoice = self.invoiced([("FILTER", 2, "pack")])
        with self.assertRaises(ValidationError):
            create_return(self.store, invoice.number, {1: 3})
        record = create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(
            (record.lines[0].qty, record.lines[0].taxable, record.lines[0].tax,
             record.fee, record.refund_total),
            (1, 5400, 1080, 810, 5670),
        )
        self.assertEqual((invoice.lines[0].qty_returned, order.lines[0].qty_returned),
                         (1, 1))
        with self.assertRaises(ValidationError):
            create_return(self.store, invoice.number, {1: 2})

    def test_r82_a_returned_pack_is_restocked_as_singles(self):
        stock(self.store, "FILTER", 4, cost=400)
        stock(self.store, "FILTER", 10, cost=460)
        _, invoice = self.invoiced([("FILTER", 2, "pack")])
        self.store.clock.advance(3)
        record = create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(record.restock_value, 2640)
        lot = self.inv.lots[-1]
        self.assertEqual((lot.sku, lot.warehouse, lot.qty, lot.unit_cost, lot.received),
                         ("FILTER", "MAIN", 6, 440, date(2024, 3, 4)))
        self.assertEqual(stock_valuation(self.store),
                         {"rows": [{"sku": "FILTER", "warehouse": "MAIN", "qty": 8,
                                    "value": 3560}], "total": 3560})
        self.assertEqual(sales_by_period(self.store)[0]["cogs"], 2640)

    def test_r80_r82_damaged_packs_are_not_restocked(self):
        stock(self.store, "FILTER", 12)
        _, invoice = self.invoiced([("FILTER", 2, "pack")])
        record = create_return(self.store, invoice.number, {1: 1}, condition="damaged")
        self.assertEqual((record.fee, record.refund_total, record.restock_value),
                         (2700, 3780, 0))
        self.assertEqual(self.inv.on_hand("FILTER"), 0)

    def test_r81_faulty_shipping_refund_is_prorated_by_singles(self):
        stock(self.store, "FILTER", 9)
        _, invoice = self.invoiced([("FILTER", 1, "pack"), ("FILTER", 3)])
        self.assertEqual((invoice.shipping, invoice.shipping_tax), (1800, 360))
        single = create_return(self.store, invoice.number, {2: 1}, reason="faulty")
        self.assertEqual((single.shipping, single.shipping_tax, single.refund_total),
                         (200, 40, 1439))
        pack = create_return(self.store, invoice.number, {1: 1}, reason="faulty")
        self.assertEqual((pack.shipping, pack.shipping_tax, pack.refund_total),
                         (1200, 240, 7920))
        rest = create_return(self.store, invoice.number, {2: 2}, reason="faulty")
        self.assertEqual((rest.shipping, rest.shipping_tax, rest.refund_total),
                         (400, 80, 2877))
        self.assertEqual(invoice.credited, invoice.total)

    def test_r81_returning_every_pack_refunds_all_shipping(self):
        stock(self.store, "WASHER", 36)
        _, invoice = self.invoiced([("WASHER", 3, "pack")])
        refunds = [create_return(self.store, invoice.number, {1: 1}, reason="faulty")
                   for _ in range(3)]
        self.assertEqual([(record.shipping, record.shipping_tax, record.refund_total)
                          for record in refunds],
                         [(300, 60, 1656), (300, 60, 1656), (300, 60, 1656)])


class PackQuoteTests(PackCase):
    def test_r45_quote_prices_pack_lines(self):
        quote = create_quote(self.store, "C-STD", [("WASHER", 2, "pack"), ("FILTER", 2)])
        self.assertEqual([(line.qty, line.unit_price, line.gross)
                          for line in quote.current.lines],
                         [(2, 1080, 2160), (2, 999, 1998)])
        self.assertEqual(
            quote_totals(self.store, quote.id),
            {"subtotal": 4158, "taxable": 4158, "tax": 832, "shipping": 900,
             "shipping_tax": 180, "total": 6070},
        )

    def test_r50_conversion_keeps_the_quoted_pack_price(self):
        stock(self.store, "WASHER", 48)
        quote = create_quote(self.store, "C-STD", [("WASHER", 2, "pack")])
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        self.price("WASHER", 24, 95, valid_from=date(2024, 3, 4))
        self.store.clock.advance(4)
        order = convert_quote(self.store, quote.id)
        fresh = place_order(self.store, "C-STD", [("WASHER", 2, "pack")])
        self.assertEqual((order.lines[0].unit_price, order.lines[0].gross, order.total),
                         (1080, 2160, 3192))
        self.assertEqual((fresh.lines[0].unit_price, fresh.total), (1140, 3336))
        self.assertEqual((self.reserved(order.id), self.reserved(fresh.id)), (24, 24))
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual((invoice.lines[0].gross, invoice.total), (2160, 3192))

    def test_r48_r49_revision_replaces_the_pack_holds(self):
        stock(self.store, "FILTER", 20)
        quote = create_quote(self.store, "C-STD", [("FILTER", 3, "pack")],
                             hold_stock=True)
        self.assertEqual(self.reserved(quote.id), 18)
        revise_quote(self.store, quote.id, [("FILTER", 4, "pack"), ("FILTER", 2)])
        self.assertEqual((self.reserved(quote.id, 1), self.reserved(quote.id, 2)),
                         (18, 2))
        self.assertEqual([line.unit_price for line in quote.current.lines], [5000, 999])
        self.assertEqual(quote.versions[0].lines[0].unit_price, 5400)


class ProductReportTests(PackCase):
    def test_r91_no_invoices_no_rows(self):
        stock(self.store, "FILTER", 6)
        place_order(self.store, "C-STD", [("FILTER", 1, "pack")])
        self.assertEqual(sales_by_product(self.store), [])

    def test_r91_units_are_singles_and_rows_are_sorted(self):
        stock(self.store, "FILTER", 9)
        stock(self.store, "WASHER", 24)
        stock(self.store, "WIDGET", 2)
        order = place_order(
            self.store, "C-SIL",
            [("WASHER", 2, "pack"), ("FILTER", 1, "pack"), ("FILTER", 3), ("WIDGET", 2)])
        ship_and_invoice(self.store, order.id, {1: 1, 2: 1, 4: 2})
        ship_and_invoice(self.store, order.id, {1: 1, 3: 3})
        self.assertEqual(
            sales_by_product(self.store),
            [{"sku": "FILTER", "units": 9, "merchandise": 7977},
             {"sku": "WASHER", "units": 24, "merchandise": 2052},
             {"sku": "WIDGET", "units": 2, "merchandise": 1900}],
        )

    def test_r91_returns_reduce_units_and_merchandise(self):
        stock(self.store, "FILTER", 12)
        order = place_order(self.store, "C-STD", [("FILTER", 2, "pack")])
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(sales_by_product(self.store),
                         [{"sku": "FILTER", "units": 6, "merchandise": 5400}])

    def test_r91_credit_note_without_quantity_reduces_merchandise_only(self):
        stock(self.store, "FILTER", 12)
        order = place_order(self.store, "C-STD", [("FILTER", 2, "pack")])
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        issue_credit_note(self.store, invoice.number,
                          lines=[CreditLine(line_no=1, qty=0, taxable=500, tax=100)])
        self.assertEqual(sales_by_product(self.store),
                         [{"sku": "FILTER", "units": 12, "merchandise": 10300}])


class PackPersistenceTests(PackCase):
    def setUp(self):
        super().setUp()
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "store.json")

    def busy(self):
        store = self.store
        stock(store, "FILTER", 8)
        order = place_order(store, "C-STD", [("FILTER", 3, "pack"), ("FILTER", 2)])
        ship_and_invoice(store, order.id, {1: 1})
        create_quote(store, "C-GOLD", [("WASHER", 2, "pack")], hold_stock=True)
        return order

    def test_r85_pack_data_survives_a_round_trip(self):
        order = self.busy()
        self.store.save(self.path)
        loaded = Store.load(self.path, Clock(self.store.today))
        self.assertEqual(loaded.to_dict(), self.store.to_dict())
        self.assertEqual(loaded.catalog.get("FILTER").pack_size, 6)
        self.assertEqual(
            price_lines(loaded, loaded.customers.get("C-STD"),
                        [("FILTER", 4, "pack")]).lines[0].unit_price, 5000)
        self.assertEqual(loaded.inventory.backordered(order.id, 1), 12)
        self.assertEqual(credit_exposure(loaded, "C-STD"),
                         credit_exposure(self.store, "C-STD"))

    def test_r85_loaded_store_carries_on_like_the_original(self):
        order = self.busy()
        self.store.save(self.path)
        loaded = Store.load(self.path, Clock(self.store.today))
        for each in (self.store, loaded):
            receive_stock(each, "FILTER", "EAST", 13)
            self.assertEqual(each.inventory.reserved_for(order.id, 1, "EAST"), 12)
            shipments = ship_available(each, order.id)
            self.assertEqual([shipment.warehouse for shipment in shipments],
                             ["MAIN", "EAST"])
            invoice = invoice_shipment(each, shipments[1].id)
            self.assertEqual((invoice.lines[0].qty, invoice.lines[0].taxable), (2, 10800))
            create_return(each, invoice.number, {1: 1}, reason="faulty")
        self.assertEqual(loaded.to_dict(), self.store.to_dict())

    def test_r85_saving_twice_is_byte_identical(self):
        self.busy()
        self.store.save(self.path)
        with open(self.path, encoding="utf-8") as handle:
            first = handle.read()
        Store.load(self.path, Clock(self.store.today)).save(self.path)
        with open(self.path, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), first)
        self.assertEqual(json.loads(first)["schema_version"], 3)


class Version2FileTests(unittest.TestCase):
    """A file saved by the previous version: see fixtures/store_v2.json.

    It holds SO-000001 (C-SIL, WIDGET x 2, invoiced as INV-2024-0001 with
    taxable 1710, one unit returned), SO-000002 (C-GOLD, TEA x 5 with 2
    reserved in EAST and 3 back-ordered, WIDGET x 1), SO-000003 (C-STD,
    GADGET x 3, one invoiced as INV-2024-0002 for 3479, two reserved in
    MAIN) and SO-000004 (C-LOW, on hold), saved on 2024-03-03.
    """

    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(FIXTURE_DAY))

    def test_r86_version_2_file_loads_as_version_3(self):
        with open(FIXTURE, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["schema_version"], 2)
        self.assertEqual(SCHEMA_VERSION, 3)
        self.assertEqual(self.store.to_dict()["schema_version"], 3)
        self.assertEqual([order.total for order in self.store.orders.values()],
                         [2652, 5455, 10436, 7080])
        self.assertEqual(credit_exposure(self.store, "C-STD"), 10436)
        self.store.audit.verify()

    def test_r86_migrated_products_are_sold_in_singles_only(self):
        self.assertIsNone(self.store.catalog.get("WIDGET").pack_size)
        customer = self.store.customers.get("C-STD")
        with self.assertRaises(ValidationError):
            price_lines(self.store, customer, [("WIDGET", 1, "pack")])
        lines = price_lines(self.store, customer, [("WIDGET", 10), ("CABLE", 5)]).lines
        self.assertEqual([line.gross for line in lines], [9000, 995])

    def test_r86_migrated_order_ships_invoices_and_returns_as_before(self):
        invoice = ship_and_invoice(self.store, "SO-000003", {1: 2})
        self.assertEqual((invoice.number, invoice.shipping, invoice.total),
                         ("INV-2024-0003", 600, 6957))
        record = create_return(self.store, invoice.number, {1: 1}, reason="faulty")
        self.assertEqual((record.shipping, record.refund_total), (300, 3479))

    def test_r39_r86_migrated_back_order_still_fills(self):
        receive_stock(self.store, "TEA", "MAIN", 1)
        self.assertEqual((self.store.inventory.reserved_for("SO-000002", 1, "MAIN"),
                          self.store.inventory.backordered("SO-000002")), (1, 2))
        receive_stock(self.store, "TEA", "MAIN", 2)
        self.assertEqual((self.store.inventory.reserved_for("SO-000002", 1, "MAIN"),
                          self.store.inventory.backordered("SO-000002")), (3, 0))

    def test_r86_r91_product_report_on_migrated_invoices(self):
        self.assertEqual(
            sales_by_product(self.store),
            [{"sku": "GADGET", "units": 1, "merchandise": 2599},
             {"sku": "WIDGET", "units": 1, "merchandise": 855}],
        )

    def test_r85_r86_packs_can_be_added_to_a_migrated_store(self):
        add_pack_products(self.store)
        stock(self.store, "FILTER", 6)
        order = place_order(self.store, "C-GOLD", [("FILTER", 1, "pack")])
        self.assertEqual((order.id, order.lines[0].net), ("SO-000005", 4860))
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "store.json")
        self.store.save(path)
        loaded = Store.load(path, Clock(FIXTURE_DAY))
        self.assertEqual(loaded.to_dict(), self.store.to_dict())
        self.assertEqual(loaded.inventory.reserved_for("SO-000005", 1, "MAIN"), 6)


if __name__ == "__main__":
    unittest.main()
