import unittest

from workshop.errors import MoneyError
from workshop.money import (
    allocate,
    apply_bps,
    format_money,
    parse_money,
    prorate,
    prorate_step,
    require_cents,
    round_half_up,
)


class RequireCentsTests(unittest.TestCase):
    def test_r1_accepts_integers(self):
        self.assertEqual(require_cents(0), 0)
        self.assertEqual(require_cents(-250), -250)

    def test_r1_rejects_float(self):
        with self.assertRaises(MoneyError):
            require_cents(1.0)

    def test_r1_rejects_bool_and_str(self):
        for bad in (True, False, "100", None):
            with self.assertRaises(MoneyError):
                require_cents(bad)

    def test_r1_money_functions_reject_non_integers(self):
        with self.assertRaises(MoneyError):
            apply_bps(10.5, 100)
        with self.assertRaises(MoneyError):
            apply_bps(100, 2.5)
        with self.assertRaises(MoneyError):
            allocate(100, [1, 0.5])
        with self.assertRaises(MoneyError):
            prorate(100, True, 2)


class RoundingTests(unittest.TestCase):
    def test_r2_half_rounds_up(self):
        self.assertEqual(round_half_up(1, 2), 1)
        self.assertEqual(round_half_up(3, 2), 2)
        self.assertEqual(round_half_up(5, 2), 3)

    def test_r2_negative_half_rounds_away_from_zero(self):
        self.assertEqual(round_half_up(-1, 2), -1)
        self.assertEqual(round_half_up(-5, 2), -3)

    def test_r2_below_and_above_half(self):
        self.assertEqual(round_half_up(1, 3), 0)
        self.assertEqual(round_half_up(2, 3), 1)
        self.assertEqual(round_half_up(-1, 3), 0)
        self.assertEqual(round_half_up(-2, 3), -1)

    def test_r2_exact_division_and_zero(self):
        self.assertEqual(round_half_up(12, 4), 3)
        self.assertEqual(round_half_up(0, 7), 0)

    def test_r2_denominator_must_be_positive(self):
        for bad in (0, -3):
            with self.assertRaises(MoneyError):
                round_half_up(10, bad)


class BasisPointTests(unittest.TestCase):
    def test_r3_rounds_half_up(self):
        self.assertEqual(apply_bps(1005, 500), 50)
        self.assertEqual(apply_bps(1010, 500), 51)

    def test_r3_negative_amount(self):
        self.assertEqual(apply_bps(-1010, 500), -51)

    def test_r3_zero_and_full_rate(self):
        self.assertEqual(apply_bps(999, 0), 0)
        self.assertEqual(apply_bps(999, 10000), 999)

    def test_r3_negative_bps_rejected(self):
        with self.assertRaises(MoneyError):
            apply_bps(100, -1)


class AllocateTests(unittest.TestCase):
    def test_r4_equal_weights_first_index_gets_extra_cent(self):
        self.assertEqual(allocate(100, [1, 1, 1]), [34, 33, 33])

    def test_r4_largest_remainder_wins(self):
        self.assertEqual(allocate(100, [1, 2, 3]), [17, 33, 50])
        self.assertEqual(allocate(560, [3000, 2599]), [300, 260])

    def test_r4_ties_go_to_lowest_index(self):
        self.assertEqual(allocate(10, [1, 1, 1, 1]), [3, 3, 2, 2])
        self.assertEqual(allocate(1, [1, 1]), [1, 0])

    def test_r4_shares_sum_to_total(self):
        for total in (0, 1, 7, 99, 1001):
            shares = allocate(total, [3, 7, 11, 13])
            self.assertEqual(sum(shares), total)

    def test_r4_zero_weights_treated_as_equal(self):
        self.assertEqual(allocate(5, [0, 0]), [3, 2])

    def test_r4_zero_weight_among_others_gets_nothing(self):
        self.assertEqual(allocate(10, [3, 0, 7]), [3, 0, 7])
        self.assertEqual(allocate(11, [1, 0, 1]), [6, 0, 5])

    def test_r4_negative_total_mirrors_positive(self):
        self.assertEqual(allocate(-100, [1, 1, 1]), [-34, -33, -33])

    def test_r4_negative_weight_rejected(self):
        with self.assertRaises(MoneyError):
            allocate(100, [1, -1])

    def test_r4_empty_weights(self):
        self.assertEqual(allocate(0, []), [])
        with self.assertRaises(MoneyError):
            allocate(1, [])


class ProrateTests(unittest.TestCase):
    def test_r5_prorate_rounds_half_up(self):
        self.assertEqual(prorate(100, 1, 3), 33)
        self.assertEqual(prorate(100, 2, 3), 67)
        self.assertEqual(prorate(5, 1, 2), 3)

    def test_r5_prorate_bounds(self):
        self.assertEqual(prorate(100, 0, 3), 0)
        self.assertEqual(prorate(100, 3, 3), 100)
        for part, whole in ((4, 3), (-1, 3), (0, 0), (1, -2)):
            with self.assertRaises(MoneyError):
                prorate(100, part, whole)

    def test_r5_steps_are_cumulative_differences(self):
        self.assertEqual(prorate_step(100, 0, 1, 3), 33)
        self.assertEqual(prorate_step(100, 1, 1, 3), 34)
        self.assertEqual(prorate_step(100, 2, 1, 3), 33)
        self.assertEqual(prorate_step(5, 1, 1, 2), 2)

    def test_r5_steps_sum_exactly(self):
        for total in (1, 99, 100, 1234567):
            for whole in (3, 7, 12):
                pieces = [prorate_step(total, done, 1, whole) for done in range(whole)]
                self.assertEqual(sum(pieces), total)

    def test_r5_step_beyond_whole_rejected(self):
        with self.assertRaises(MoneyError):
            prorate_step(100, 2, 2, 3)


class FormatTests(unittest.TestCase):
    def test_r6_format_with_thousands(self):
        self.assertEqual(format_money(123456), "USD 1,234.56")
        self.assertEqual(format_money(100000000, "EUR"), "EUR 1,000,000.00")

    def test_r6_format_small_and_negative(self):
        self.assertEqual(format_money(0), "USD 0.00")
        self.assertEqual(format_money(5), "USD 0.05")
        self.assertEqual(format_money(-5), "-USD 0.05")
        self.assertEqual(format_money(-123456), "-USD 1,234.56")

    def test_r6_parse_forms(self):
        self.assertEqual(parse_money("12"), 1200)
        self.assertEqual(parse_money("12.3"), 1230)
        self.assertEqual(parse_money("12.34"), 1234)
        self.assertEqual(parse_money("-0.05"), -5)
        self.assertEqual(parse_money(" 7.25 "), 725)

    def test_r6_parse_rejects_malformed(self):
        for bad in ("1.234", "1,000", "", "abc", "1.", ".5", "--1", 12, None):
            with self.assertRaises(MoneyError):
                parse_money(bad)

    def test_r6_parse_and_format_round_trip(self):
        self.assertEqual(format_money(parse_money("1234.50")), "USD 1,234.50")

    def test_r1_r6_format_rejects_float(self):
        with self.assertRaises(MoneyError):
            format_money(12.5)


if __name__ == "__main__":
    unittest.main()
