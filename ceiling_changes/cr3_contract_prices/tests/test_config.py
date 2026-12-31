import unittest
from datetime import date

from workshop.config import Clock, Config
from workshop.errors import SchemaError, ValidationError
from workshop.serial import to_plain


class ClockTests(unittest.TestCase):
    def test_r7_advance_moves_forward(self):
        clock = Clock(date(2024, 2, 28))
        self.assertEqual(clock.advance(2), date(2024, 3, 1))
        self.assertEqual(clock.today(), date(2024, 3, 1))

    def test_r7_advance_zero_is_allowed(self):
        clock = Clock(date(2024, 3, 1))
        clock.advance(0)
        self.assertEqual(clock.today(), date(2024, 3, 1))

    def test_r7_advance_default_is_one_day(self):
        clock = Clock(date(2024, 12, 31))
        clock.advance()
        self.assertEqual(clock.today(), date(2025, 1, 1))

    def test_r7_advance_negative_rejected(self):
        clock = Clock(date(2024, 3, 1))
        for bad in (-1, 1.5, True, "2"):
            with self.assertRaises(ValidationError):
                clock.advance(bad)
        self.assertEqual(clock.today(), date(2024, 3, 1))

    def test_r7_set_same_day_or_later(self):
        clock = Clock(date(2024, 3, 1))
        clock.set(date(2024, 3, 1))
        clock.set(date(2024, 3, 9))
        self.assertEqual(clock.today(), date(2024, 3, 9))

    def test_r7_set_backwards_rejected(self):
        clock = Clock(date(2024, 3, 1))
        with self.assertRaises(ValidationError):
            clock.set(date(2024, 2, 29))
        self.assertEqual(clock.today(), date(2024, 3, 1))

    def test_r7_clock_needs_a_date(self):
        with self.assertRaises(ValidationError):
            Clock("2024-03-01")


class ConfigTests(unittest.TestCase):
    def test_r85_config_round_trip(self):
        config = Config(currency="EUR", hold_days=3, shipping_bands=[[500, 100]])
        self.assertEqual(Config.from_dict(to_plain(config)), config)

    def test_r86_config_unknown_field_rejected(self):
        with self.assertRaises(SchemaError):
            Config.from_dict({"currency": "USD", "colour": "red"})

    def test_r85_config_defaults_are_independent(self):
        first, second = Config(), Config()
        first.shipping_bands.append([30000, 2500])
        self.assertEqual(len(second.shipping_bands), 3)


    def test_r27_r62_r64_r77_default_settings(self):
        self.assertEqual(
            to_plain(Config()),
            {
                "currency": "USD",
                "min_margin_bps": 1000,
                "promo_cap_bps": 3000,
                "quote_validity_days": 30,
                "hold_days": 7,
                "return_window_days": 30,
                "gold_return_extra_days": 15,
                "faulty_window_days": 365,
                "restocking_fee_bps": 1500,
                "damaged_fee_bps": 5000,
                "contract_restocking_fee_bps": 2500,
                "shipping_bands": [[1000, 500], [5000, 900], [20000, 1800]],
                "shipping_extra_per_kg": 100,
                "free_shipping_threshold": 20000,
                "express_multiplier_bps": 15000,
                "max_parcel_grams": 20000,
                "volumetric_divisor": 5,
            },
        )

if __name__ == "__main__":
    unittest.main()
