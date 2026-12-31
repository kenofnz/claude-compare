import unittest
from datetime import date

from workshop.catalog import Catalog, PriceEntry, Product
from workshop.errors import (
    DuplicateError,
    NotFoundError,
    PriceNotFoundError,
    ValidationError,
)

from .support import PRICES_FROM, START, make_store


def entry(sku, price, min_qty=1, valid_from=PRICES_FROM, valid_to=None):
    return PriceEntry(sku=sku, min_qty=min_qty, unit_price=price,
                      valid_from=valid_from, valid_to=valid_to)


class ProductTests(unittest.TestCase):
    def setUp(self):
        self.catalog = make_store().catalog

    def test_r8_duplicate_sku_rejected(self):
        with self.assertRaises(DuplicateError):
            self.catalog.add_product(Product(sku="WIDGET", name="Again"))

    def test_r8_unknown_sku_not_found(self):
        with self.assertRaises(NotFoundError):
            self.catalog.get("NOPE")

    def test_r8_invalid_fields_rejected(self):
        bad_products = (
            Product(sku="", name="No SKU"),
            Product(sku="X1", name="X", tax_class="luxury"),
            Product(sku="X2", name="X", quantity_step=0),
            Product(sku="X3", name="X", weight_grams=-1),
            Product(sku="X4", name="X", volume_cm3=-1),
            Product(sku="X5", name="X", standard_cost=-1),
        )
        for product in bad_products:
            with self.assertRaises(ValidationError):
                self.catalog.add_product(product)
        self.assertNotIn("X2", self.catalog.products)

    def test_r8_zero_weight_and_cost_allowed(self):
        product = self.catalog.add_product(Product(sku="FREEBIE", name="Sticker"))
        self.assertEqual(product.weight_grams, 0)
        self.assertEqual(product.standard_cost, 0)

    def test_r8_variant_parent_must_exist(self):
        with self.assertRaises(NotFoundError):
            self.catalog.add_product(
                Product(sku="V1", name="Variant", parent_sku="MISSING")
            )

    def test_r8_variant_of_variant_rejected(self):
        with self.assertRaises(ValidationError):
            self.catalog.add_product(
                Product(sku="V2", name="Variant", parent_sku="WIDGET-RED")
            )

    def test_r9_quantity_must_be_positive_integer(self):
        for bad in (0, -1, 1.5, True, "2"):
            with self.assertRaises(ValidationError):
                self.catalog.check_quantity("WIDGET", bad)
        self.assertEqual(self.catalog.check_quantity("WIDGET", 1).sku, "WIDGET")

    def test_r9_quantity_must_match_step(self):
        self.assertEqual(self.catalog.check_quantity("CABLE", 5).sku, "CABLE")
        self.assertEqual(self.catalog.check_quantity("CABLE", 10).sku, "CABLE")
        for bad in (1, 4, 6):
            with self.assertRaises(ValidationError):
                self.catalog.check_quantity("CABLE", bad)

    def test_r9_inactive_product_rejected(self):
        self.catalog.deactivate("TEA")
        with self.assertRaises(ValidationError):
            self.catalog.check_quantity("TEA", 1)

    def test_r8_r9_unknown_product_quantity(self):
        with self.assertRaises(NotFoundError):
            self.catalog.check_quantity("NOPE", 1)


class PriceEntryTests(unittest.TestCase):
    def setUp(self):
        self.catalog = make_store().catalog

    def test_r10_entry_for_unknown_sku(self):
        with self.assertRaises(NotFoundError):
            self.catalog.add_price("retail", entry("NOPE", 100))

    def test_r10_invalid_entries_rejected(self):
        bad_entries = (
            entry("WIDGET", 100, min_qty=0),
            entry("WIDGET", -1),
            entry("WIDGET", 100, valid_from=date(2024, 5, 2),
                  valid_to=date(2024, 5, 1)),
        )
        before = len(self.catalog.price_lists["retail"])
        for bad in bad_entries:
            with self.assertRaises(ValidationError):
                self.catalog.add_price("retail", bad)
        self.assertEqual(len(self.catalog.price_lists["retail"]), before)

    def test_r10_boundary_values_accepted(self):
        day = date(2024, 5, 1)
        self.catalog.add_price(
            "retail", entry("TEA", 0, valid_from=day, valid_to=day)
        )
        self.assertEqual(self.catalog.unit_price("TEA", 1, day), 0)

    def test_r11_validity_is_inclusive_at_both_ends(self):
        self.catalog.add_price(
            "retail",
            entry("WIDGET", 1100, valid_from=date(2024, 4, 1),
                  valid_to=date(2024, 4, 30)),
        )
        price = self.catalog.unit_price
        self.assertEqual(price("WIDGET", 1, date(2024, 3, 31)), 1000)
        self.assertEqual(price("WIDGET", 1, date(2024, 4, 1)), 1100)
        self.assertEqual(price("WIDGET", 1, date(2024, 4, 30)), 1100)
        self.assertEqual(price("WIDGET", 1, date(2024, 5, 1)), 1000)

    def test_r11_no_price_before_first_valid_date(self):
        with self.assertRaises(PriceNotFoundError):
            self.catalog.unit_price("WIDGET", 1, date(2023, 12, 31))
        self.assertEqual(self.catalog.unit_price("WIDGET", 1, PRICES_FROM), 1000)

    def test_r11_open_ended_entry_stays_effective(self):
        self.assertEqual(self.catalog.unit_price("GADGET", 1, date(2030, 1, 1)), 2599)

    def test_r12_quantity_break_boundaries(self):
        price = self.catalog.unit_price
        self.assertEqual(price("WIDGET", 9, START), 1000)
        self.assertEqual(price("WIDGET", 10, START), 900)
        self.assertEqual(price("WIDGET", 49, START), 900)
        self.assertEqual(price("WIDGET", 50, START), 800)

    def test_r12_same_break_latest_valid_from_wins(self):
        self.catalog.add_price(
            "retail", entry("WIDGET", 880, min_qty=10, valid_from=date(2024, 2, 1))
        )
        self.assertEqual(self.catalog.unit_price("WIDGET", 10, START), 880)
        self.assertEqual(self.catalog.unit_price("WIDGET", 10, date(2024, 1, 31)), 900)

    def test_r12_full_tie_last_added_wins(self):
        self.catalog.add_price("retail", entry("WIDGET", 950))
        self.assertEqual(self.catalog.unit_price("WIDGET", 1, START), 950)
        self.catalog.add_price("retail", entry("WIDGET", 975))
        self.assertEqual(self.catalog.unit_price("WIDGET", 1, START), 975)

    def test_r12_higher_break_beats_newer_lower_break(self):
        self.catalog.add_price(
            "retail", entry("WIDGET", 990, valid_from=date(2024, 2, 15))
        )
        self.assertEqual(self.catalog.unit_price("WIDGET", 10, START), 900)
        self.assertEqual(self.catalog.unit_price("WIDGET", 9, START), 990)

    def test_r11_r12_break_not_yet_effective_is_ignored(self):
        self.catalog.add_price(
            "retail", entry("GADGET", 2000, min_qty=5, valid_from=date(2024, 6, 1))
        )
        self.assertEqual(self.catalog.unit_price("GADGET", 5, START), 2599)
        self.assertEqual(self.catalog.unit_price("GADGET", 5, date(2024, 6, 1)), 2000)


class FallbackTests(unittest.TestCase):
    def setUp(self):
        self.catalog = make_store().catalog
        self.catalog.add_price("trade", entry("WIDGET", 850))

    def test_r13_customer_list_first(self):
        self.assertEqual(self.catalog.unit_price("WIDGET", 1, START, "trade"), 850)
        self.assertEqual(self.catalog.unit_price("WIDGET", 1, START), 1000)

    def test_r13_falls_back_to_retail(self):
        self.assertEqual(self.catalog.unit_price("GADGET", 1, START, "trade"), 2599)

    def test_r13_variant_uses_parent_price(self):
        self.assertEqual(self.catalog.unit_price("WIDGET-RED", 1, START), 1000)
        self.assertEqual(self.catalog.unit_price("WIDGET-RED", 10, START), 900)

    def test_r13_customer_list_parent_beats_retail_variant(self):
        self.catalog.add_price("retail", entry("WIDGET-RED", 1200))
        self.assertEqual(self.catalog.unit_price("WIDGET-RED", 1, START, "trade"), 850)
        self.assertEqual(self.catalog.unit_price("WIDGET-RED", 1, START), 1200)

    def test_r13_own_price_beats_parent_in_same_list(self):
        self.catalog.add_price("trade", entry("WIDGET-RED", 870))
        self.assertEqual(self.catalog.unit_price("WIDGET-RED", 1, START, "trade"), 870)

    def test_r12_r13_break_not_reached_in_customer_list_falls_back(self):
        self.catalog.price_lists["trade"] = []
        self.catalog.add_price("trade", entry("WIDGET", 700, min_qty=10))
        self.assertEqual(self.catalog.unit_price("WIDGET", 9, START, "trade"), 1000)
        self.assertEqual(self.catalog.unit_price("WIDGET", 10, START, "trade"), 700)

    def test_r13_unknown_list_is_empty(self):
        self.assertEqual(self.catalog.unit_price("WIDGET", 1, START, "nolist"), 1000)

    def test_r13_no_price_anywhere(self):
        self.catalog.add_product(Product(sku="BARE", name="Unpriced"))
        with self.assertRaises(PriceNotFoundError):
            self.catalog.unit_price("BARE", 1, START, "trade")

    def test_r85_catalog_round_trip(self):
        copy = Catalog.from_dict(self.catalog.to_dict())
        self.assertEqual(copy.to_dict(), self.catalog.to_dict())
        self.assertEqual(copy.unit_price("WIDGET-RED", 10, START, "trade"), 850)


    def test_r8_product_defaults(self):
        product = Product(sku="A", name="A")
        self.assertEqual(
            (product.tax_class, product.unit, product.quantity_step, product.weight_grams,
             product.volume_cm3, product.standard_cost, product.parent_sku,
             product.discountable, product.active),
            ("standard", "each", 1, 0, 0, 0, None, True, True),
        )

if __name__ == "__main__":
    unittest.main()
