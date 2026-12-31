import unittest

from workshop.errors import DuplicateError, NotFoundError, TaxError, ValidationError
from workshop.tax import Region, TaxTable, shipping_tax, tax_lines

from .support import RATES, make_store


class TaxCase(unittest.TestCase):
    def setUp(self):
        self.table = make_store().tax
        self.dom = self.table.get("DOM")
        self.doc = self.table.get("DOC")
        self.inc = self.table.get("INC")
        self.incdoc = self.table.get("INCDOC")


class RegionTests(TaxCase):
    def test_r29_rate_lookup(self):
        self.assertEqual(self.dom.rate("standard"), 2000)
        self.assertEqual(self.dom.rate("reduced"), 500)
        self.assertEqual(self.dom.rate("zero"), 0)
        self.assertEqual(self.doc.rate("standard"), 825)

    def test_r29_missing_class_raises_tax_error(self):
        region = Region(code="ONLY", rates={"standard": 1000})
        with self.assertRaises(TaxError):
            region.rate("reduced")
        with self.assertRaises(TaxError):
            tax_lines(region, [(100, "standard"), (100, "zero")])

    def test_r29_unknown_region(self):
        with self.assertRaises(NotFoundError):
            self.table.get("MARS")

    def test_r29_region_validation(self):
        table = TaxTable()
        bad = (
            Region(code="A", rates=dict(RATES), rounding="bankers"),
            Region(code="B", rates={"standard": -1}),
            Region(code="C", rates={"standard": 12.5}),
            Region(code="D", rates={"reduced": 500}),
        )
        for region in bad:
            with self.assertRaises(ValidationError):
                table.add(region)
        table.add(Region(code="E", rates={"standard": 0}))
        with self.assertRaises(DuplicateError):
            table.add(Region(code="E", rates={"standard": 0}))


class ExclusiveTests(TaxCase):
    def test_r30_line_rounding(self):
        result = tax_lines(self.dom, [(999, "standard"), (1999, "standard")])
        self.assertEqual(result, [(999, 200), (1999, 400)])

    def test_r30_each_class_uses_its_rate(self):
        result = tax_lines(
            self.dom, [(1000, "standard"), (1000, "reduced"), (1000, "zero")]
        )
        self.assertEqual(result, [(1000, 200), (1000, 50), (1000, 0)])

    def test_r30_half_cent_rounds_up_on_every_line(self):
        self.doc.rounding = "line"
        result = tax_lines(self.doc, [(106, "standard"), (106, "standard")])
        self.assertEqual(result, [(106, 9), (106, 9)])

    def test_r30_empty_document(self):
        self.assertEqual(tax_lines(self.dom, []), [])

    def test_r31_document_rounding_taxes_class_total(self):
        result = tax_lines(self.doc, [(106, "standard"), (106, "standard")])
        self.assertEqual(result, [(106, 9), (106, 8)])

    def test_r31_classes_are_rounded_separately(self):
        result = tax_lines(
            self.doc,
            [(106, "standard"), (1000, "reduced"), (106, "standard"), (500, "zero")],
        )
        self.assertEqual(result, [(106, 9), (1000, 50), (106, 8), (500, 0)])

    def test_r31_allocation_weighted_by_net(self):
        result = tax_lines(self.doc, [(1000, "standard"), (333, "standard")])
        self.assertEqual(result, [(1000, 83), (333, 27)])

    def test_r31_single_line_matches_line_mode(self):
        self.assertEqual(tax_lines(self.doc, [(1999, "standard")]), [(1999, 165)])


class InclusiveTests(TaxCase):
    def test_r32_tax_is_extracted_from_net(self):
        result = tax_lines(self.inc, [(1200, "standard"), (1050, "reduced")])
        self.assertEqual(result, [(1000, 200), (1000, 50)])

    def test_r32_extraction_rounding(self):
        result = tax_lines(self.inc, [(1000, "standard"), (1000, "standard")])
        self.assertEqual(result, [(833, 167), (833, 167)])

    def test_r32_zero_rate_leaves_net(self):
        self.assertEqual(tax_lines(self.inc, [(1500, "zero")]), [(1500, 0)])

    def test_r32_document_mode_extracts_from_class_total(self):
        result = tax_lines(self.incdoc, [(1000, "standard"), (1000, "standard")])
        self.assertEqual(result, [(833, 167), (834, 166)])

    def test_r32_payable_equals_net_for_non_exempt(self):
        nets = [999, 1, 12345, 50]
        for region in (self.inc, self.incdoc):
            result = tax_lines(region, [(net, "standard") for net in nets])
            self.assertEqual([taxable + tax for taxable, tax in result], nets)


class ExemptionTests(TaxCase):
    def test_r33_exempt_exclusive(self):
        result = tax_lines(self.dom, [(1000, "standard"), (999, "reduced")], exempt=True)
        self.assertEqual(result, [(1000, 0), (999, 0)])

    def test_r33_exempt_inclusive_pays_net_of_tax(self):
        result = tax_lines(self.inc, [(1200, "standard"), (1000, "standard")],
                           exempt=True)
        self.assertEqual(result, [(1000, 0), (833, 0)])

    def test_r33_exempt_document_modes(self):
        self.assertEqual(
            tax_lines(self.doc, [(106, "standard"), (106, "standard")], exempt=True),
            [(106, 0), (106, 0)],
        )
        self.assertEqual(
            tax_lines(self.incdoc, [(1000, "standard"), (1000, "standard")],
                      exempt=True),
            [(833, 0), (834, 0)],
        )


class ShippingTaxTests(TaxCase):
    def test_r34_exclusive_shipping(self):
        self.assertEqual(shipping_tax(self.dom, 500), (500, 100))
        self.assertEqual(shipping_tax(self.doc, 900), (900, 74))

    def test_r34_inclusive_shipping(self):
        self.assertEqual(shipping_tax(self.inc, 500), (417, 83))
        self.assertEqual(shipping_tax(self.inc, 0), (0, 0))

    def test_r34_exempt_shipping(self):
        self.assertEqual(shipping_tax(self.dom, 500, exempt=True), (500, 0))
        self.assertEqual(shipping_tax(self.inc, 500, exempt=True), (417, 0))

    def test_r34_shipping_class_selects_rate(self):
        region = Region(code="SHIP", rates=dict(RATES), shipping_class="reduced")
        self.assertEqual(shipping_tax(region, 900), (900, 45))
        region.shipping_class = "zero"
        self.assertEqual(shipping_tax(region, 900), (900, 0))

    def test_r34_shipping_is_not_pooled_with_lines(self):
        lines = tax_lines(self.doc, [(106, "standard")])
        self.assertEqual(lines, [(106, 9)])
        self.assertEqual(shipping_tax(self.doc, 106), (106, 9))


if __name__ == "__main__":
    unittest.main()
