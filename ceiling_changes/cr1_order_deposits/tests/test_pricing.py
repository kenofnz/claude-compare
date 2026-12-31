import unittest
from datetime import date

from workshop.errors import DuplicateError, PromoError, ValidationError
from workshop.pricing import Promo, price_lines, promo_amount, resolve_promos

from .support import PRICES_FROM, START, add_promo, make_store, stock


class PricingCase(unittest.TestCase):
    def setUp(self):
        self.store = make_store()

    def price(self, customer_id, items, promos=(), on_date=None):
        customer = self.store.customers.get(customer_id)
        return price_lines(self.store, customer, items, promos, on_date)

    def nets(self, document):
        return [line.net for line in document.lines]


class GrossAndTierTests(PricingCase):
    def test_r18_gross_is_unit_price_times_quantity(self):
        document = self.price("C-STD", [("WIDGET", 3), ("GADGET", 2)])
        self.assertEqual([line.gross for line in document.lines], [3000, 5198])
        self.assertEqual([line.line_no for line in document.lines], [1, 2])
        self.assertEqual(document.subtotal, 8198)

    def test_r18_lines_do_not_pool_quantities(self):
        document = self.price("C-STD", [("WIDGET", 5), ("WIDGET", 5)])
        self.assertEqual([line.unit_price for line in document.lines], [1000, 1000])
        document = self.price("C-STD", [("WIDGET", 10)])
        self.assertEqual(document.lines[0].unit_price, 900)

    def test_r18_empty_document_rejected(self):
        with self.assertRaises(ValidationError):
            self.price("C-STD", [])

    def test_r18_uses_customer_price_list_and_price_date(self):
        from workshop.catalog import PriceEntry

        self.store.catalog.add_price(
            "trade",
            PriceEntry(sku="WIDGET", min_qty=1, unit_price=850,
                       valid_from=date(2024, 4, 1)),
        )
        self.store.customers.get("C-STD").price_list = "trade"
        self.assertEqual(self.price("C-STD", [("WIDGET", 1)]).lines[0].gross, 1000)
        later = self.price("C-STD", [("WIDGET", 1)], on_date=date(2024, 4, 1))
        self.assertEqual(later.lines[0].gross, 850)
        self.assertEqual(later.price_date, date(2024, 4, 1))

    def test_r9_r18_invalid_quantity_rejected(self):
        with self.assertRaises(ValidationError):
            self.price("C-STD", [("CABLE", 3)])

    def test_r19_tier_discount_per_tier(self):
        self.assertEqual(self.price("C-STD", [("WIDGET", 3)]).lines[0].tier_discount, 0)
        silver = self.price("C-SIL", [("WIDGET", 3)]).lines[0]
        self.assertEqual((silver.tier_discount, silver.net), (150, 2850))
        gold = self.price("C-GOLD", [("WIDGET", 10)]).lines[0]
        self.assertEqual((gold.gross, gold.tier_discount, gold.net), (9000, 900, 8100))

    def test_r19_tier_discount_rounds_half_up_per_line(self):
        document = self.price("C-SIL", [("TEA", 1), ("TEA", 1), ("CABLE", 5)])
        self.assertEqual([line.tier_discount for line in document.lines], [40, 40, 50])
        self.assertEqual(document.subtotal, 759 + 759 + 945)

    def test_r19_non_discountable_line_gets_no_tier_discount(self):
        document = self.price("C-GOLD", [("GIFT", 1), ("WIDGET", 1)])
        self.assertEqual([line.tier_discount for line in document.lines], [0, 100])
        self.assertEqual(self.nets(document), [5000, 900])

    def test_r28_net_identity_and_subtotal(self):
        add_promo(self.store, "SAVE10")
        document = self.price("C-SIL", [("WIDGET", 3), ("GADGET", 1)], ["SAVE10"])
        for line in document.lines:
            self.assertEqual(
                line.net, line.gross - line.tier_discount - line.promo_discount
            )
        self.assertEqual(document.subtotal, sum(self.nets(document)))


    def test_r28_net_identity_holds_after_margin_floor(self):
        stock(self.store, "WIDGET", 5, cost=800)
        add_promo(self.store, "HALF", value=5000)
        document = self.price("C-GOLD", [("WIDGET", 1), ("TEA", 2)], ["HALF"])
        for line in document.lines:
            self.assertEqual(
                line.net, line.gross - line.tier_discount - line.promo_discount
            )
        self.assertEqual(self.nets(document), [880, 1007])
        self.assertEqual(document.subtotal, 1887)

    def test_r28_subtotal_without_discounts_is_sum_of_gross(self):
        document = self.price("C-STD", [("WIDGET", 2), ("BOOK", 1), ("GIFT", 1)])
        self.assertEqual(self.nets(document), [2000, 1500, 5000])
        self.assertEqual(document.subtotal, 8500)


class PromoValidityTests(PricingCase):
    def test_r20_unknown_code(self):
        with self.assertRaises(PromoError):
            self.price("C-STD", [("WIDGET", 1)], ["NOPE"])

    def test_r20_validity_window_is_inclusive(self):
        add_promo(self.store, "APRIL", valid_from=date(2024, 4, 1),
                  valid_to=date(2024, 4, 30))
        for day in (date(2024, 3, 31), date(2024, 5, 1)):
            with self.assertRaises(PromoError):
                self.price("C-STD", [("WIDGET", 1)], ["APRIL"], on_date=day)
        for day in (date(2024, 4, 1), date(2024, 4, 30)):
            document = self.price("C-STD", [("WIDGET", 1)], ["APRIL"], on_date=day)
            self.assertEqual(document.lines[0].promo_discount, 100)

    def test_r20_usage_limit_reached(self):
        promo = add_promo(self.store, "TWICE", usage_limit=2)
        promo.used = 1
        self.assertEqual(
            self.price("C-STD", [("WIDGET", 1)], ["TWICE"]).promo_codes, ["TWICE"]
        )
        promo.used = 2
        with self.assertRaises(PromoError):
            self.price("C-STD", [("WIDGET", 1)], ["TWICE"])

    def test_r20_code_given_twice(self):
        add_promo(self.store, "S1", stackable=True)
        with self.assertRaises(PromoError):
            self.price("C-STD", [("WIDGET", 1)], ["S1", "S1"])

    def test_r20_promo_definition_validation(self):
        bad = (
            dict(code="", kind="percent", value=100),
            dict(code="B1", kind="bogus", value=100),
            dict(code="B2", kind="percent", value=0),
            dict(code="B3", kind="percent", value=10001),
            dict(code="B4", kind="fixed", value=0),
            dict(code="B5", kind="percent", value=100, min_subtotal=-1),
            dict(code="B6", kind="percent", value=100, max_discount=0),
            dict(code="B7", kind="percent", value=100, usage_limit=0),
            dict(code="B8", kind="percent", value=100, valid_to=date(2023, 12, 31)),
        )
        for fields in bad:
            with self.assertRaises(ValidationError):
                self.store.promos.add(Promo(valid_from=PRICES_FROM, **fields))
        add_promo(self.store, "FULL", value=10000, max_discount=1, usage_limit=1,
                  valid_to=PRICES_FROM)
        add_promo(self.store, "CENT", kind="fixed", value=1)
        with self.assertRaises(DuplicateError):
            add_promo(self.store, "FULL")

    def test_r21_non_stackable_cannot_combine(self):
        add_promo(self.store, "SOLO")
        add_promo(self.store, "S1", stackable=True)
        add_promo(self.store, "S2", stackable=True)
        with self.assertRaises(PromoError):
            self.price("C-STD", [("WIDGET", 2)], ["SOLO", "S1"])
        with self.assertRaises(PromoError):
            self.price("C-STD", [("WIDGET", 2)], ["S1", "SOLO"])
        self.assertEqual(
            self.price("C-STD", [("WIDGET", 2)], ["S2", "S1"]).promo_codes,
            ["S1", "S2"],
        )

    def test_r21_single_non_stackable_is_fine(self):
        add_promo(self.store, "SOLO")
        document = self.price("C-STD", [("WIDGET", 2)], ["SOLO"])
        self.assertEqual(document.lines[0].promo_discount, 200)

    def test_r21_two_non_stackable_rejected(self):
        add_promo(self.store, "SOLO")
        add_promo(self.store, "OTHER")
        with self.assertRaises(PromoError):
            self.price("C-STD", [("WIDGET", 2)], ["SOLO", "OTHER"])


class PromoAmountTests(PricingCase):
    def test_r22_promo_applies_after_tier_discount(self):
        add_promo(self.store, "SAVE10")
        line = self.price("C-SIL", [("WIDGET", 3)], ["SAVE10"]).lines[0]
        self.assertEqual((line.tier_discount, line.promo_discount, line.net),
                         (150, 285, 2565))

    def test_r22_percent_before_fixed_regardless_of_code(self):
        add_promo(self.store, "A-FIX", kind="fixed", value=300, stackable=True)
        add_promo(self.store, "Z-PCT", value=1000, stackable=True)
        document = self.price("C-STD", [("WIDGET", 2)], ["A-FIX", "Z-PCT"])
        self.assertEqual(document.promo_codes, ["Z-PCT", "A-FIX"])
        self.assertEqual(document.lines[0].promo_discount, 500)
        self.assertEqual(document.lines[0].net, 1500)

    def test_r22_same_kind_ordered_by_code(self):
        add_promo(self.store, "F-B", kind="fixed", value=800, stackable=True,
                  skus=["GADGET"])
        add_promo(self.store, "F-A", kind="fixed", value=500, stackable=True,
                  skus=["WIDGET"])
        document = self.price(
            "C-STD", [("WIDGET", 1), ("GADGET", 1)], ["F-B", "F-A"]
        )
        self.assertEqual(document.promo_codes, ["F-A", "F-B"])
        self.assertEqual([line.promo_discount for line in document.lines], [500, 580])

    def test_r22_resolve_promos_order(self):
        add_promo(self.store, "B", stackable=True)
        add_promo(self.store, "A", stackable=True)
        add_promo(self.store, "0-FIX", kind="fixed", value=1, stackable=True)
        promos = resolve_promos(self.store.promos, ["0-FIX", "B", "A"], START)
        self.assertEqual([promo.code for promo in promos], ["A", "B", "0-FIX"])

    def test_r23_sku_scope_limits_eligible_lines(self):
        add_promo(self.store, "WONLY", value=2000, skus=["WIDGET"])
        document = self.price("C-STD", [("WIDGET", 1), ("GADGET", 1)], ["WONLY"])
        self.assertEqual([line.promo_discount for line in document.lines], [200, 0])

    def test_r23_non_discountable_lines_take_no_promo(self):
        add_promo(self.store, "SAVE10")
        document = self.price("C-GOLD", [("GIFT", 1), ("WIDGET", 1)], ["SAVE10"])
        self.assertEqual([line.promo_discount for line in document.lines], [0, 90])
        self.assertEqual(self.nets(document), [5000, 810])

    def test_r23_promo_without_eligible_line_rejected(self):
        add_promo(self.store, "SAVE10")
        add_promo(self.store, "TEAONLY", skus=["TEA"])
        with self.assertRaises(PromoError):
            self.price("C-STD", [("GIFT", 1)], ["SAVE10"])
        with self.assertRaises(PromoError):
            self.price("C-STD", [("WIDGET", 1)], ["TEAONLY"])

    def test_r23_minimum_subtotal_boundary(self):
        add_promo(self.store, "MIN50", min_subtotal=5000)
        add_promo(self.store, "MIN50P", min_subtotal=5001)
        document = self.price("C-STD", [("WIDGET", 5)], ["MIN50"])
        self.assertEqual(document.lines[0].promo_discount, 500)
        with self.assertRaises(PromoError):
            self.price("C-STD", [("WIDGET", 5)], ["MIN50P"])

    def test_r23_minimum_is_checked_after_tier_discount(self):
        add_promo(self.store, "MIN50", min_subtotal=5000)
        with self.assertRaises(PromoError):
            self.price("C-SIL", [("WIDGET", 5)], ["MIN50"])

    def test_r23_minimum_counts_only_eligible_lines(self):
        add_promo(self.store, "WMIN", skus=["WIDGET"], min_subtotal=2000)
        with self.assertRaises(PromoError):
            self.price("C-STD", [("WIDGET", 1), ("GADGET", 1)], ["WMIN"])
        document = self.price("C-STD", [("WIDGET", 2), ("GADGET", 1)], ["WMIN"])
        self.assertEqual([line.promo_discount for line in document.lines], [200, 0])

    def test_r23_minimum_ignores_earlier_promos(self):
        add_promo(self.store, "A5", value=500, stackable=True)
        add_promo(self.store, "B-MIN", value=500, stackable=True, min_subtotal=2000)
        document = self.price("C-STD", [("WIDGET", 2)], ["A5", "B-MIN"])
        self.assertEqual(document.lines[0].promo_discount, 100 + 95)

    def test_r24_percent_and_fixed_amounts(self):
        percent = Promo(code="P", kind="percent", value=1250, valid_from=START)
        fixed = Promo(code="F", kind="fixed", value=700, valid_from=START)
        self.assertEqual(promo_amount(percent, 1004), 126)
        self.assertEqual(promo_amount(fixed, 1004), 700)

    def test_r24_max_discount_boundary(self):
        promo = Promo(code="P", kind="percent", value=2500, valid_from=START,
                      max_discount=400)
        self.assertEqual(promo_amount(promo, 1596), 399)
        self.assertEqual(promo_amount(promo, 1600), 400)
        self.assertEqual(promo_amount(promo, 2000), 400)

    def test_r24_never_more_than_remaining(self):
        fixed = Promo(code="F", kind="fixed", value=700, valid_from=START)
        self.assertEqual(promo_amount(fixed, 700), 700)
        self.assertEqual(promo_amount(fixed, 650), 650)
        self.assertEqual(promo_amount(fixed, 0), 0)

    def test_r24_max_discount_applies_to_fixed_too(self):
        fixed = Promo(code="F", kind="fixed", value=700, valid_from=START,
                      max_discount=250)
        self.assertEqual(promo_amount(fixed, 5000), 250)

    def test_r25_single_promo_capped_at_thirty_percent(self):
        add_promo(self.store, "HALF", value=5000)
        line = self.price("C-STD", [("WIDGET", 2)], ["HALF"]).lines[0]
        self.assertEqual((line.promo_discount, line.net), (600, 1400))

    def test_r25_cap_is_computed_after_tier_discount(self):
        add_promo(self.store, "HALF", value=5000)
        line = self.price("C-GOLD", [("WIDGET", 2)], ["HALF"]).lines[0]
        self.assertEqual((line.tier_discount, line.promo_discount, line.net),
                         (200, 540, 1260))

    def test_r25_exactly_at_cap_is_not_cut(self):
        add_promo(self.store, "P5", value=500, stackable=True)
        add_promo(self.store, "F5", kind="fixed", value=500, stackable=True)
        line = self.price("C-STD", [("WIDGET", 2)], ["P5", "F5"]).lines[0]
        self.assertEqual((line.promo_discount, line.net), (600, 1400))

    def test_r25_later_promo_loses_first(self):
        add_promo(self.store, "P5", value=500, stackable=True)
        add_promo(self.store, "F5", kind="fixed", value=500, stackable=True)
        line = self.price("C-STD", [("WIDGET", 1)], ["P5", "F5"]).lines[0]
        self.assertEqual((line.promo_discount, line.net), (300, 700))

    def test_r25_cap_ignores_non_discountable_lines(self):
        add_promo(self.store, "HALF", value=5000)
        document = self.price("C-STD", [("WIDGET", 2), ("GIFT", 1)], ["HALF"])
        self.assertEqual([line.promo_discount for line in document.lines], [600, 0])

    def test_r25_cap_uses_config(self):
        self.store.config.promo_cap_bps = 5000
        add_promo(self.store, "HALF", value=5000)
        line = self.price("C-STD", [("WIDGET", 2)], ["HALF"]).lines[0]
        self.assertEqual(line.promo_discount, 1000)

    def test_r26_promo_split_by_largest_remainder(self):
        add_promo(self.store, "SAVE10")
        document = self.price("C-STD", [("WIDGET", 3), ("GADGET", 1)], ["SAVE10"])
        self.assertEqual([line.promo_discount for line in document.lines], [300, 260])
        self.assertEqual(self.nets(document), [2700, 2339])

    def test_r26_split_ties_go_to_first_line(self):
        add_promo(self.store, "ODD", kind="fixed", value=101)
        document = self.price("C-STD", [("WIDGET", 1), ("WIDGET", 1)], ["ODD"])
        self.assertEqual([line.promo_discount for line in document.lines], [51, 50])

    def test_r26_second_promo_weights_use_current_nets(self):
        add_promo(self.store, "W20", value=2000, stackable=True, skus=["WIDGET"])
        add_promo(self.store, "Z-FIX", kind="fixed", value=100, stackable=True)
        document = self.price(
            "C-STD", [("WIDGET", 1), ("TEA", 1)], ["W20", "Z-FIX"]
        )
        self.assertEqual([line.promo_discount for line in document.lines], [250, 50])
        self.assertEqual(self.nets(document), [750, 749])


class MarginFloorTests(PricingCase):
    def test_r27_promo_is_reduced_first(self):
        stock(self.store, "WIDGET", 5, cost=800)
        add_promo(self.store, "HALF", value=5000)
        line = self.price("C-GOLD", [("WIDGET", 1)], ["HALF"]).lines[0]
        self.assertEqual((line.tier_discount, line.promo_discount, line.net),
                         (100, 20, 880))
        self.assertTrue(line.floor_applied)

    def test_r27_tier_reduced_after_promo_and_never_above_gross(self):
        stock(self.store, "WIDGET", 5, cost=950)
        add_promo(self.store, "HALF", value=5000)
        line = self.price("C-GOLD", [("WIDGET", 1)], ["HALF"]).lines[0]
        self.assertEqual((line.tier_discount, line.promo_discount, line.net),
                         (0, 0, 1000))
        self.assertTrue(line.floor_applied)

    def test_r27_net_exactly_at_floor_is_untouched(self):
        stock(self.store, "WIDGET", 5, cost=864)
        line = self.price("C-SIL", [("WIDGET", 1)]).lines[0]
        self.assertEqual((line.tier_discount, line.net), (50, 950))
        self.assertFalse(line.floor_applied)

    def test_r27_one_cent_below_floor_is_raised(self):
        stock(self.store, "WIDGET", 5, cost=865)
        line = self.price("C-SIL", [("WIDGET", 1)]).lines[0]
        self.assertEqual((line.tier_discount, line.net), (48, 952))
        self.assertTrue(line.floor_applied)

    def test_r27_no_discount_means_no_flag_even_below_floor(self):
        stock(self.store, "WIDGET", 5, cost=2000)
        line = self.price("C-STD", [("WIDGET", 1)]).lines[0]
        self.assertEqual(line.net, 1000)
        self.assertFalse(line.floor_applied)

    def test_r27_r41_floor_uses_fifo_lot_costs(self):
        stock(self.store, "WIDGET", 2, cost=300)
        self.store.clock.advance(1)
        stock(self.store, "WIDGET", 10, cost=900)
        add_promo(self.store, "HALF", value=5000)
        line = self.price("C-GOLD", [("WIDGET", 5)], ["HALF"]).lines[0]
        self.assertEqual((line.tier_discount, line.promo_discount, line.net),
                         (500, 870, 3630))

    def test_r27_r41_units_beyond_stock_use_standard_cost(self):
        stock(self.store, "WIDGET", 2, cost=900)
        add_promo(self.store, "HALF", value=5000)
        line = self.price("C-GOLD", [("WIDGET", 5)], ["HALF"]).lines[0]
        self.assertEqual((line.promo_discount, line.net), (1200, 3300))
        self.assertTrue(line.floor_applied)

    def test_r27_floor_discount_is_not_moved_to_other_lines(self):
        stock(self.store, "WIDGET", 5, cost=800)
        add_promo(self.store, "HALF", value=5000)
        document = self.price("C-STD", [("WIDGET", 1), ("TEA", 1)], ["HALF"])
        self.assertEqual([line.promo_discount for line in document.lines], [120, 240])
        self.assertEqual(self.nets(document), [880, 559])

    def test_r27_margin_setting_is_used(self):
        self.store.config.min_margin_bps = 10000
        line = self.price("C-GOLD", [("WIDGET", 1)]).lines[0]
        self.assertEqual((line.tier_discount, line.net), (100, 900))
        self.store.config.min_margin_bps = 13000
        line = self.price("C-GOLD", [("WIDGET", 1)]).lines[0]
        self.assertEqual((line.tier_discount, line.net), (80, 920))



class PromoDefaultTests(unittest.TestCase):
    def test_r20_promo_defaults(self):
        promo = Promo(code="P", kind="percent", value=100, valid_from=START)
        self.assertEqual(
            (promo.valid_to, promo.min_subtotal, promo.max_discount, promo.stackable,
             promo.skus, promo.usage_limit, promo.used),
            (None, 0, None, False, [], None, 0),
        )

if __name__ == "__main__":
    unittest.main()
