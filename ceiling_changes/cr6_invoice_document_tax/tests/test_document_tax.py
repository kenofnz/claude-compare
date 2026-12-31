"""Invoice tax worked out per document in document-rounding regions."""

import json
import os
import tempfile
import unittest
from datetime import date

from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import cancel, place_order, ship
from workshop.reports import sales_by_period, tax_report
from workshop.returns import create_return
from workshop.store import SCHEMA_VERSION, Store
from workshop.tax import Region

from .support import add_customer, add_promo, make_store, ship_and_invoice, stock

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "store_v2.json")
FIXTURE_DAY = date(2024, 3, 3)
BASKET = [("WIDGET", 3), ("GADGET", 2)]


def taxes(invoice):
    return [(line.taxable, line.tax) for line in invoice.lines]


def cell(period, tax_class, taxable, tax):
    return {"period": period, "tax_class": tax_class, "taxable": taxable, "tax": tax}


class TaxCase(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        add_customer(self.store, "C-DOC", region="DOC")
        add_customer(self.store, "C-DSIL", region="DOC", tier="silver")
        add_customer(self.store, "C-ID", region="INCDOC")
        for sku in ("WIDGET", "GADGET", "TEA", "BOOK"):
            stock(self.store, sku, 30)

    def order(self, customer="C-DOC", items=BASKET, **options):
        """C-DOC buying BASKET: line tax 247 and 429, shipping 900 + 74, total 9848."""
        return place_order(self.store, customer, items, **options)

    def invoices(self, order, plan):
        return [ship_and_invoice(self.store, order.id, quantities) for quantities in plan]


class ExclusiveRegionTests(TaxCase):
    def test_r31_r91_single_invoice_for_everything_matches_the_order(self):
        order = self.order()
        invoice = self.invoices(order, [{1: 3, 2: 2}])[0]
        self.assertEqual(([(line.taxable, line.tax) for line in order.lines],
                          taxes(invoice), invoice.total),
                         ([(3000, 247), (5198, 429)], [(3000, 247), (5198, 429)], 9848))

    def test_r91_tax_is_taken_on_the_invoice_then_shared_between_its_lines(self):
        order = self.order()
        first, second = self.invoices(order, [{1: 1, 2: 1}, {1: 2, 2: 1}])
        self.assertEqual((taxes(first), first.total), ([(1000, 83), (2599, 214)], 4286))
        self.assertEqual((taxes(second), second.total), ([(2000, 165), (2599, 214)], 5562))
        self.assertEqual(first.total + second.total, order.total)

    def test_r91_cumulative_base_reconciles_unit_by_unit(self):
        order = self.order()
        invoices = self.invoices(order, [{1: 1}, {1: 1}, {1: 1}, {2: 2}])
        self.assertEqual([(invoice.lines[0].tax, invoice.shipping_tax, invoice.total)
                          for invoice in invoices],
                         [(83, 15, 1278), (82, 15, 1277), (83, 14, 1277), (428, 30, 6016)])
        self.assertEqual(sum(invoice.total for invoice in invoices), 9848)

    def test_r91_invoiced_tax_is_always_the_rate_on_what_has_been_invoiced(self):
        order = self.order()
        seen = []
        for quantities in ({1: 1}, {2: 1}, {1: 1}, {1: 1, 2: 1}):
            ship_and_invoice(self.store, order.id, quantities)
            seen.append(sum(line.tax for invoice in self.store.invoices.values()
                            for line in invoice.lines))
        self.assertEqual(seen, [83, 297, 379, 676])

    def test_r91_tier_discounted_lines(self):
        order = self.order("C-DSIL", [("GADGET", 2), ("WIDGET", 1)])
        self.assertEqual(([(line.taxable, line.tax) for line in order.lines], order.total),
                         ([(4938, 408), (950, 78)], 7348))
        invoices = self.invoices(order, [{1: 1}, {1: 1}, {2: 1}])
        self.assertEqual([(taxes(invoice), invoice.total) for invoice in invoices],
                         [([(2469, 204)], 2998), ([(2469, 203)], 2996),
                          ([(950, 79)], 1354)])

    def test_r4_r91_equal_weights_give_the_odd_cent_to_the_first_line(self):
        add_customer(self.store, "C-DG", region="DOC", tier="gold")
        add_promo(self.store, "SAVE10")
        order = self.order("C-DG", [("WIDGET", 3), ("WIDGET", 2)], promo_codes=["SAVE10"])
        self.assertEqual(([(line.taxable, line.tax) for line in order.lines], order.total),
                         ([(2430, 200), (1620, 134)], 5358))
        first, second = self.invoices(order, [{1: 1}, {1: 2, 2: 2}])
        self.assertEqual((taxes(first), first.total), ([(810, 67)], 1072))
        self.assertEqual((taxes(second), second.total), ([(1620, 134), (1620, 133)], 4286))

    def test_r91_each_tax_class_is_worked_out_on_its_own(self):
        order = self.order(items=[("WIDGET", 2), ("TEA", 3)])
        self.assertEqual(order.total, 5656)
        first, second = self.invoices(order, [{1: 1, 2: 1}, {1: 1, 2: 2}])
        self.assertEqual((taxes(first), first.total), ([(1000, 83), (799, 40)], 2312))
        self.assertEqual((taxes(second), second.total), ([(1000, 82), (1598, 80)], 3344))

    def test_r91_a_class_without_lines_on_the_invoice_is_left_alone(self):
        order = self.order(items=[("WIDGET", 3), ("BOOK", 2), ("TEA", 4)])
        first, second = self.invoices(order, [{2: 2}, {1: 3, 3: 4}])
        self.assertEqual((taxes(first), first.shipping, first.shipping_tax),
                         ([(3000, 0)], 200, 16))
        self.assertEqual(taxes(second), [(3000, 248), (3196, 160)])
        self.assertEqual(first.total + second.total, order.total)

    def test_r67_r68_everything_but_line_tax_is_prorated_as_before(self):
        order = self.order("C-DSIL", [("GADGET", 2), ("WIDGET", 1)])
        first = self.invoices(order, [{1: 1}])[0]
        line = first.lines[0]
        self.assertEqual((line.gross, line.discount, line.taxable, first.shipping,
                          first.shipping_tax), (2599, 130, 2469, 300, 25))
        self.assertEqual([(each.taxable, each.tax, each.qty_invoiced)
                          for each in order.lines], [(4938, 408, 1), (950, 78, 0)])

    def test_r30_line_rounding_regions_are_unchanged(self):
        order = self.order("C-STD")
        self.assertEqual([line.tax for line in order.lines], [600, 1040])
        first, second = self.invoices(order, [{1: 1, 2: 1}, {1: 2, 2: 1}])
        self.assertEqual((taxes(first), taxes(second)),
                         ([(1000, 200), (2599, 520)], [(2000, 400), (2599, 520)]))


class InclusiveRegionTests(TaxCase):
    ITEMS = [("WIDGET", 2), ("GADGET", 3), ("TEA", 3)]

    def test_r32_r92_single_invoice_for_everything_matches_the_order(self):
        order = self.order("C-ID", self.ITEMS)
        self.assertEqual(([(line.taxable, line.tax) for line in order.lines],
                          order.shipping_charge, order.shipping_tax, order.total),
                         ([(1667, 333), (6497, 1300), (2283, 114)], 750, 150, 13094))
        invoice = self.invoices(order, [{1: 2, 2: 3, 3: 3}])[0]
        self.assertEqual((taxes(invoice), invoice.total),
                         ([(1667, 333), (6497, 1300), (2283, 114)], 13094))

    def test_r92_contained_tax_is_taken_on_the_cumulative_amount_payable(self):
        order = self.order("C-ID", self.ITEMS)
        first, second = self.invoices(order, [{1: 1, 2: 1, 3: 1}, {1: 1, 2: 2, 3: 2}])
        self.assertEqual((taxes(first), first.shipping, first.shipping_tax, first.total),
                         ([(834, 167), (2166, 433), (761, 38)], 281, 56, 4736))
        self.assertEqual((taxes(second), second.total),
                         ([(832, 167), (4332, 866), (1522, 76)], 8358))
        self.assertEqual(first.total + second.total, order.total)

    def test_r92_amount_payable_per_line_is_what_it_was(self):
        order = self.order("C-ID", self.ITEMS)
        first, second = self.invoices(order, [{1: 1, 2: 1, 3: 1}, {1: 1, 2: 2, 3: 2}])
        self.assertEqual([line.total for line in first.lines], [1001, 2599, 799])
        self.assertEqual([line.total for line in second.lines], [999, 5198, 1598])

    def test_r32_inclusive_line_rounding_regions_are_unchanged(self):
        add_customer(self.store, "C-INC", region="INC")
        order = self.order("C-INC", self.ITEMS)
        first, second = self.invoices(order, [{1: 1, 2: 1, 3: 1}, {1: 1, 2: 2, 3: 2}])
        self.assertEqual((taxes(first), taxes(second)),
                         ([(834, 167), (2166, 433), (761, 38)],
                          [(833, 166), (4332, 866), (1522, 76)]))


class ExemptionTests(TaxCase):
    def test_r33_r93_exempt_orders_carry_no_tax_on_any_invoice(self):
        add_customer(self.store, "C-EX", region="DOC", tax_exempt=True)
        order = self.order("C-EX")
        self.assertEqual(order.total, 9098)
        first, second = self.invoices(order, [{1: 1}, {1: 2, 2: 2}])
        self.assertEqual((taxes(first), first.total), ([(1000, 0)], 1180))
        self.assertEqual((taxes(second), second.shipping_tax, second.total),
                         ([(2000, 0), (5198, 0)], 0, 7918))
        self.assertEqual(credit_exposure(self.store, "C-EX"), 9098)

    def test_r52_r93_exemption_is_that_of_the_order_date(self):
        add_customer(self.store, "C-EX", region="DOC", tax_exempt=True,
                     exemption_expiry=date(2024, 3, 5))
        exempt = self.order("C-EX")
        self.store.clock.set(date(2024, 3, 10))
        first = self.invoices(exempt, [{1: 1}])[0]
        self.assertEqual((taxes(first), first.total), ([(1000, 0)], 1180))
        taxed = self.order("C-EX", [("WIDGET", 3)])
        self.assertEqual(taxed.total, 4222)
        second, third = self.invoices(taxed, [{1: 1}, {1: 2}])
        self.assertEqual((taxes(second), second.total, taxes(third), third.total),
                         ([(1000, 83)], 1408, [(2000, 165)], 2814))
        last = self.invoices(exempt, [{1: 2, 2: 2}])[0]
        self.assertEqual(taxes(last), [(2000, 0), (5198, 0)])
        self.assertEqual(
            tax_report(self.store), [cell("2024-03", "standard", 12998, 322)])

    def test_r33_r93_exempt_order_in_an_inclusive_region(self):
        add_customer(self.store, "C-IX", region="INCDOC", tax_exempt=True)
        order = self.order("C-IX")
        self.assertEqual(([(line.taxable, line.tax) for line in order.lines], order.total),
                         ([(2500, 0), (4332, 0)], 7582))
        first, second = self.invoices(order, [{1: 1, 2: 1}, {1: 2, 2: 1}])
        self.assertEqual((taxes(first), first.total), ([(833, 0), (2166, 0)], 3299))
        self.assertEqual(first.total + second.total, 7582)


class ExposureTests(TaxCase):
    def test_r16_exposure_moves_to_invoices_cent_for_cent(self):
        order = self.order()
        seen = [credit_exposure(self.store, "C-DOC")]
        for quantities in ({1: 1}, {1: 1}, {1: 1}, {2: 2}):
            shipment = ship(self.store, order.id, "MAIN", quantities)
            seen.append(credit_exposure(self.store, "C-DOC"))
            invoice_shipment(self.store, shipment.id)
            seen.append(credit_exposure(self.store, "C-DOC"))
        self.assertEqual(seen, [9848] * 9)

    def test_r16_exposure_in_an_inclusive_region(self):
        order = self.order("C-ID", InclusiveRegionTests.ITEMS)
        seen = []
        for quantities in ({1: 1, 2: 1, 3: 1}, {2: 2}, {1: 1, 3: 2}):
            ship_and_invoice(self.store, order.id, quantities)
            seen.append(credit_exposure(self.store, "C-ID"))
        self.assertEqual(seen, [13094] * 3)

    def test_r16_r59_closed_order_counts_what_was_shipped_but_not_invoiced(self):
        order = self.order()
        first = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual((taxes(first), first.total), ([(2000, 165)], 2555))
        shipment = ship(self.store, order.id, "MAIN", {2: 1})
        cancel(self.store, order.id)
        self.assertEqual((order.status, credit_exposure(self.store, "C-DOC")),
                         ("closed", 5562))
        second = invoice_shipment(self.store, shipment.id)
        self.assertEqual((taxes(second), second.shipping, second.shipping_tax,
                          second.total), ([(2599, 214)], 180, 14, 3007))
        self.assertEqual(credit_exposure(self.store, "C-DOC"), 5562)

    def test_r16_r59_cancelled_and_held_orders(self):
        add_customer(self.store, "C-DLOW", region="DOC", credit_limit=1000)
        held = self.order("C-DLOW")
        self.assertEqual((held.status, credit_exposure(self.store, "C-DLOW")),
                         ("on_hold", 0))
        order = self.order()
        ship_and_invoice(self.store, order.id, {1: 1, 2: 1})
        cancel(self.store, order.id)
        self.assertEqual(credit_exposure(self.store, "C-DOC"), 4286)

    def test_r17_r53_credit_check_uses_the_document_figures(self):
        add_customer(self.store, "C-DLIM", region="DOC", credit_limit=11472)
        order = self.order("C-DLIM")
        ship_and_invoice(self.store, order.id, {1: 1})
        confirmed = self.order("C-DLIM", [("WIDGET", 1)])
        self.assertEqual((confirmed.total, confirmed.status,
                          credit_exposure(self.store, "C-DLIM")),
                         (1624, "confirmed", 11472))


class ReturnTests(TaxCase):
    def test_r79_refund_follows_the_tax_on_the_invoice_line(self):
        order = self.order("C-DSIL", [("GADGET", 2), ("WIDGET", 1)])
        invoices = self.invoices(order, [{1: 1}, {1: 1}, {2: 1}])
        record = create_return(self.store, invoices[2].number, {2: 1})
        self.assertEqual((record.lines[0].taxable, record.lines[0].tax, record.fee,
                          record.refund_total), (950, 79, 143, 886))

    def test_r79_partial_returns_refund_the_line_tax_exactly(self):
        order = self.order()
        second = self.invoices(order, [{1: 1, 2: 1}, {1: 2, 2: 1}])[1]
        records = [create_return(self.store, second.number, {1: 1}) for _ in range(2)]
        self.assertEqual([(record.lines[0].taxable, record.lines[0].tax,
                           record.refund_total) for record in records],
                         [(1000, 83, 933), (1000, 82, 932)])

    def test_r81_faulty_return_refunds_prorated_shipping_tax(self):
        order = self.order()
        invoice = self.invoices(order, [{1: 1}, {1: 1}, {1: 1}, {2: 2}])[3]
        record = create_return(self.store, invoice.number, {2: 1}, reason="faulty")
        self.assertEqual((record.lines[0].tax, record.shipping, record.shipping_tax,
                          record.refund_total), (214, 180, 15, 3008))


class TaxReportTests(TaxCase):
    def test_r94_no_invoices_no_rows(self):
        self.order()
        self.assertEqual(tax_report(self.store), [])

    def test_r94_rows_by_period_and_class_with_shipping_in_its_class(self):
        order = self.order("C-ID", InclusiveRegionTests.ITEMS)
        self.invoices(order, [{1: 1, 2: 1, 3: 1}, {1: 1, 2: 2, 3: 2}])
        self.assertEqual(tax_report(self.store),
                         [cell("2024-03", "reduced", 2283, 114),
                          cell("2024-03", "standard", 8914, 1783)])
        self.assertEqual(sum(row["tax"] for row in tax_report(self.store)),
                         sales_by_period(self.store)[0]["tax"])

    def test_r94_zero_rated_goods_have_a_row(self):
        order = self.order(items=[("WIDGET", 3), ("BOOK", 2), ("TEA", 4)])
        self.invoices(order, [{2: 2}, {1: 3, 3: 4}])
        self.assertEqual(tax_report(self.store),
                         [cell("2024-03", "reduced", 3196, 160),
                          cell("2024-03", "standard", 3900, 322),
                          cell("2024-03", "zero", 3000, 0)])

    def test_r94_credit_notes_count_in_their_own_month(self):
        order = self.order()
        invoice = self.invoices(order, [{1: 1}, {1: 1}, {1: 1}, {2: 2}])[3]
        self.store.clock.set(date(2024, 4, 5))
        create_return(self.store, invoice.number, {2: 1}, reason="faulty")
        self.assertEqual(tax_report(self.store),
                         [cell("2024-03", "standard", 9098, 750),
                          cell("2024-04", "standard", -2779, -229)])
        self.assertEqual([row["tax"] for row in sales_by_period(self.store)], [750, -229])

    def test_r94_fees_do_not_reduce_the_credited_base(self):
        order = self.order()
        invoice = self.invoices(order, [{1: 3, 2: 2}])[0]
        record = create_return(self.store, invoice.number, {1: 1})
        self.assertEqual((record.lines[0].taxable, record.lines[0].tax, record.fee),
                         (1000, 82, 150))
        self.assertEqual(tax_report(self.store), [cell("2024-03", "standard", 8098, 668)])

    def test_r94_cells_that_net_to_nothing_are_left_out(self):
        order = self.order(items=[("WIDGET", 2)])
        invoice = self.invoices(order, [{1: 2}])[0]
        self.assertEqual(tax_report(self.store), [cell("2024-03", "standard", 2500, 206)])
        create_return(self.store, invoice.number, {1: 2}, reason="faulty")
        self.assertEqual(tax_report(self.store), [])

    def test_r94_shipping_goes_to_the_shipping_class_of_the_region(self):
        self.store.tax.add(Region(code="ZS", rates={"standard": 1000, "zero": 0},
                                  rounding="document", shipping_class="zero"))
        add_customer(self.store, "C-ZS", region="ZS")
        order = self.order("C-ZS", [("WIDGET", 2)])
        self.invoices(order, [{1: 2}])
        self.assertEqual(tax_report(self.store),
                         [cell("2024-03", "standard", 2000, 200),
                          cell("2024-03", "zero", 500, 0)])

    def test_r94_free_shipping_adds_no_row(self):
        order = self.order("C-GOLD", [("TEA", 20)])
        self.invoices(order, [{1: 20}])
        self.assertEqual(tax_report(self.store), [cell("2024-03", "reduced", 14382, 719)])

    def test_r94_all_regions_are_reported_together(self):
        self.invoices(self.order(), [{1: 1}])
        self.invoices(self.order("C-STD"), [{1: 1}])
        self.assertEqual(tax_report(self.store),
                         [cell("2024-03", "standard", 2360, 334)])


class PersistenceTests(TaxCase):
    def setUp(self):
        super().setUp()
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "store.json")

    def test_r85_round_trip_between_invoices(self):
        order = self.order()
        self.invoices(order, [{1: 1}, {1: 1}])
        self.store.save(self.path)
        loaded = Store.load(self.path, Clock(self.store.today))
        self.assertEqual(loaded.to_dict(), self.store.to_dict())
        for each in (self.store, loaded):
            third = ship_and_invoice(each, order.id, {1: 1})
            fourth = ship_and_invoice(each, order.id, {2: 2})
            self.assertEqual((taxes(third), third.total, taxes(fourth), fourth.total),
                             ([(1000, 83)], 1277, [(5198, 428)], 6016))
            self.assertEqual(credit_exposure(each, "C-DOC"), 9848)
        self.assertEqual(loaded.to_dict(), self.store.to_dict())

    def test_r85_exemption_of_the_order_date_survives_a_round_trip(self):
        add_customer(self.store, "C-EX", region="DOC", tax_exempt=True,
                     exemption_expiry=date(2024, 3, 5))
        order = self.order("C-EX")
        self.store.clock.set(date(2024, 3, 10))
        self.store.save(self.path)
        loaded = Store.load(self.path, Clock(self.store.today))
        invoice = ship_and_invoice(loaded, order.id, {1: 1})
        self.assertEqual((taxes(invoice), credit_exposure(loaded, "C-EX")),
                         ([(1000, 0)], 9098))

    def test_r85_saving_twice_is_byte_identical(self):
        order = self.order("C-ID", InclusiveRegionTests.ITEMS)
        self.invoices(order, [{1: 1, 2: 1, 3: 1}])
        self.store.save(self.path)
        with open(self.path, encoding="utf-8") as handle:
            first = handle.read()
        Store.load(self.path, Clock(self.store.today)).save(self.path)
        with open(self.path, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), first)
        self.assertEqual(json.loads(first)["schema_version"], 3)


class Version2FileTests(unittest.TestCase):
    """A file saved by the previous version: see fixtures/store_v2.json.

    Saved on 2024-03-03; every order was placed on 2024-03-01 and has one
    invoice issued that day under the old per-line proration.
    SO-000001 (C-DOC, region DOC): WIDGET x 3 and GADGET x 2, total 9848;
    INV-2024-0001 billed one WIDGET: taxable 1000, tax 82, shipping 180 + 15.
    SO-000002 (C-EX, region DOC, tax exempt until 2024-03-02): WIDGET x 2,
    total 2500; INV-2024-0002 billed one: taxable 1000, shipping 250.
    SO-000003 (C-ID, region INCDOC): WIDGET x 2, GADGET x 3, TEA x 3, total
    13094; INV-2024-0003 billed one of each: (834, 167), (2166, 433),
    (761, 38), shipping 281 + 56.
    SO-000004 (C-STD, region DOM): GADGET x 3, total 10436; INV-2024-0004
    billed one: taxable 2599, tax 520, shipping 300 + 60.
    SO-000005 (C-EXP, region DOC, exemption expired on 2024-02-15): the same
    order and invoice as SO-000001 (INV-2024-0005).
    SO-000006 (C-EXN, region DOC, tax exempt without expiry): the same order
    and invoice as SO-000002 (INV-2024-0006).
    """

    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(FIXTURE_DAY))

    def test_r86_version_2_file_loads_as_version_3(self):
        with open(FIXTURE, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["schema_version"], 2)
        self.assertEqual(SCHEMA_VERSION, 3)
        self.assertEqual(self.store.to_dict()["schema_version"], 3)
        self.assertEqual([credit_exposure(self.store, customer)
                          for customer in ("C-DOC", "C-EX", "C-ID", "C-STD", "C-EXP",
                                           "C-EXN")],
                         [9848, 2500, 13094, 10436, 9848, 2500])
        self.store.audit.verify()

    def test_r86_r91_next_invoice_makes_up_for_the_old_proration(self):
        invoices = [ship_and_invoice(self.store, "SO-000001", quantities)
                    for quantities in ({1: 1}, {1: 1}, {2: 2})]
        self.assertEqual([(taxes(invoice), invoice.total) for invoice in invoices],
                         [([(1000, 83)], 1278), ([(1000, 83)], 1277),
                          ([(5198, 428)], 6016)])
        self.assertEqual(1277 + sum(invoice.total for invoice in invoices), 9848)
        self.assertEqual(credit_exposure(self.store, "C-DOC"), 9848)

    def test_r86_r93_migrated_exempt_order_stays_exempt_after_the_expiry(self):
        invoice = ship_and_invoice(self.store, "SO-000002", {1: 1})
        self.assertEqual((taxes(invoice), invoice.shipping_tax, invoice.total),
                         ([(1000, 0)], 0, 1250))
        self.assertEqual(credit_exposure(self.store, "C-EX"), 2500)

    def test_r86_r93_exemption_that_had_expired_before_the_order_does_not_count(self):
        invoices = [ship_and_invoice(self.store, "SO-000005", quantities)
                    for quantities in ({1: 1}, {1: 1}, {2: 2})]
        self.assertEqual([(taxes(invoice), invoice.total) for invoice in invoices],
                         [([(1000, 83)], 1278), ([(1000, 83)], 1277),
                          ([(5198, 428)], 6016)])
        self.assertEqual(credit_exposure(self.store, "C-EXP"), 9848)

    def test_r86_r93_migrated_order_exempt_without_expiry(self):
        invoice = ship_and_invoice(self.store, "SO-000006", {1: 1})
        self.assertEqual((taxes(invoice), invoice.total), ([(1000, 0)], 1250))

    def test_r86_r92_migrated_inclusive_order(self):
        invoice = ship_and_invoice(self.store, "SO-000003", {1: 1, 2: 2, 3: 2})
        self.assertEqual((taxes(invoice), invoice.total),
                         ([(832, 167), (4332, 866), (1522, 76)], 8358))
        self.assertEqual(credit_exposure(self.store, "C-ID"), 13094)

    def test_r86_migrated_order_in_a_line_rounding_region(self):
        invoice = ship_and_invoice(self.store, "SO-000004", {1: 1})
        self.assertEqual((taxes(invoice), invoice.total), ([(2599, 519)], 3478))

    def test_r86_r94_tax_report_on_migrated_invoices(self):
        self.assertEqual(tax_report(self.store),
                         [cell("2024-03", "reduced", 761, 38),
                          cell("2024-03", "standard", 11040, 1430)])

    def test_r85_r86_migrated_store_round_trips(self):
        ship_and_invoice(self.store, "SO-000001", {1: 1})
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "store.json")
        self.store.save(path)
        loaded = Store.load(path, Clock(FIXTURE_DAY))
        self.assertEqual(loaded.to_dict(), self.store.to_dict())
        invoice = ship_and_invoice(loaded, "SO-000001", {1: 1, 2: 2})
        self.assertEqual((taxes(invoice), invoice.total),
                         ([(1000, 82), (5198, 429)], 7293))


if __name__ == "__main__":
    unittest.main()
