import unittest

from workshop.config import Config
from workshop.errors import ShippingError, ValidationError
from workshop.shipping import (
    band_charge,
    chargeable_grams,
    free_shipping_threshold,
    plan_parcels,
    shipping_charge,
)


class WeightTests(unittest.TestCase):
    def setUp(self):
        self.config = Config()

    def test_r61_actual_weight_when_heavier(self):
        self.assertEqual(chargeable_grams(self.config, 1000, 2000), 1000)

    def test_r61_volumetric_weight_when_bulkier(self):
        self.assertEqual(chargeable_grams(self.config, 1000, 6000), 1200)

    def test_r61_volumetric_weight_rounds_up(self):
        self.assertEqual(chargeable_grams(self.config, 0, 5001), 1001)
        self.assertEqual(chargeable_grams(self.config, 0, 5000), 1000)
        self.assertEqual(chargeable_grams(self.config, 0, 1), 1)

    def test_r61_divisor_from_config(self):
        self.config.volumetric_divisor = 4
        self.assertEqual(chargeable_grams(self.config, 100, 1000), 250)

    def test_r62_band_limits_are_inclusive(self):
        charges = [band_charge(self.config, grams)
                   for grams in (1, 1000, 1001, 5000, 5001, 20000)]
        self.assertEqual(charges, [500, 500, 900, 900, 1800, 1800])

    def test_r62_surcharge_per_started_kilogram(self):
        charges = [band_charge(self.config, grams)
                   for grams in (20001, 21000, 21001, 23500)]
        self.assertEqual(charges, [1900, 1900, 2000, 2200])

    def test_r62_zero_weight_is_free(self):
        self.assertEqual(band_charge(self.config, 0), 0)
        self.assertEqual(shipping_charge(self.config, 0, 0, 100, "standard", "express"), 0)

    def test_r62_custom_bands(self):
        self.config.shipping_bands = [[100, 50], [200, 80]]
        self.config.shipping_extra_per_kg = 7
        charges = [band_charge(self.config, grams) for grams in (100, 101, 200, 201, 1201)]
        self.assertEqual(charges, [50, 80, 80, 87, 94])


class ChargeTests(unittest.TestCase):
    def setUp(self):
        self.config = Config()

    def charge(self, merchandise, tier="standard", method="standard", weight=1500):
        return shipping_charge(self.config, weight, 0, merchandise, tier, method)

    def test_r63_free_at_exact_threshold(self):
        self.assertEqual(self.charge(19999), 900)
        self.assertEqual(self.charge(20000), 0)
        self.assertEqual(self.charge(20001), 0)

    def test_r63_gold_threshold_is_half(self):
        self.assertEqual(self.charge(9999, tier="gold"), 900)
        self.assertEqual(self.charge(10000, tier="gold"), 0)
        self.assertEqual(self.charge(10000, tier="silver"), 900)

    def test_r63_gold_half_rounds_down(self):
        self.config.free_shipping_threshold = 20001
        self.assertEqual(free_shipping_threshold(self.config, "gold"), 10000)
        self.assertEqual(free_shipping_threshold(self.config, "standard"), 20001)
        self.assertEqual(self.charge(10000, tier="gold"), 0)

    def test_r64_express_multiplier(self):
        self.assertEqual(self.charge(100, method="express", weight=500), 750)
        self.assertEqual(self.charge(100, method="express"), 1350)

    def test_r64_express_rounds_half_up(self):
        self.config.shipping_bands = [[1000, 333]]
        self.assertEqual(self.charge(100, method="express", weight=500), 500)

    def test_r64_express_is_never_free(self):
        self.assertEqual(self.charge(50000, method="express"), 1350)
        self.assertEqual(self.charge(50000, tier="gold", method="express"), 1350)

    def test_r64_unknown_method(self):
        with self.assertRaises(ValidationError):
            self.charge(100, method="drone")

    def test_r61_r62_charge_uses_chargeable_weight(self):
        self.assertEqual(shipping_charge(self.config, 900, 5005, 0, "standard", "standard"), 900)
        self.assertEqual(shipping_charge(self.config, 900, 5000, 0, "standard", "standard"), 500)


class ParcelTests(unittest.TestCase):
    def test_r65_units_fill_parcels_in_order(self):
        self.assertEqual(plan_parcels([(1, 6000, 4)], 20000), [{1: 3}, {1: 1}])

    def test_r65_parcel_can_be_filled_exactly(self):
        self.assertEqual(plan_parcels([(1, 5000, 4)], 20000), [{1: 4}])
        self.assertEqual(plan_parcels([(1, 5000, 5)], 20000), [{1: 4}, {1: 1}])

    def test_r65_lines_share_a_parcel(self):
        parcels = plan_parcels([(1, 12000, 1), (2, 5000, 3)], 20000)
        self.assertEqual(parcels, [{1: 1, 2: 1}, {2: 2}])

    def test_r65_weightless_units_always_fit(self):
        self.assertEqual(plan_parcels([(1, 0, 100)], 20000), [{1: 100}])
        self.assertEqual(plan_parcels([(1, 20000, 1), (2, 0, 3)], 20000), [{1: 1, 2: 3}])

    def test_r65_unit_at_limit_ships_alone(self):
        self.assertEqual(plan_parcels([(1, 20000, 2)], 20000), [{1: 1}, {1: 1}])

    def test_r65_unit_over_limit_rejected(self):
        with self.assertRaises(ShippingError):
            plan_parcels([(1, 20001, 1)], 20000)

    def test_r65_nothing_to_pack(self):
        self.assertEqual(plan_parcels([], 20000), [])


if __name__ == "__main__":
    unittest.main()
