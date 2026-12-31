"""Injected clock and tunable business settings."""

from dataclasses import dataclass, field
from datetime import date, timedelta

from .errors import ValidationError
from .serial import from_plain


class Clock:
    """The only source of the current date; it never moves backwards."""

    def __init__(self, today):
        if not isinstance(today, date):
            raise ValidationError("clock needs a date")
        self._today = today

    def today(self):
        return self._today

    def advance(self, days=1):
        """Move the clock forward by a whole, non-negative number of days."""
        if isinstance(days, bool) or not isinstance(days, int) or days < 0:
            raise ValidationError("clock can only advance by days >= 0")
        self._today = self._today + timedelta(days=days)
        return self._today

    def set(self, day):
        """Jump to ``day``, which may not be earlier than the current date."""
        if not isinstance(day, date) or day < self._today:
            raise ValidationError("clock cannot move backwards")
        self._today = day
        return self._today


def default_shipping_bands():
    return [[1000, 500], [5000, 900], [20000, 1800]]


@dataclass
class Config:
    """Business settings persisted with the store."""

    currency: str = "USD"
    min_margin_bps: int = 1000
    promo_cap_bps: int = 3000
    quote_validity_days: int = 30
    hold_days: int = 7
    return_window_days: int = 30
    gold_return_extra_days: int = 15
    faulty_window_days: int = 365
    restocking_fee_bps: int = 1500
    damaged_fee_bps: int = 5000
    contract_restocking_fee_bps: int = 2500
    shipping_bands: list = field(default_factory=default_shipping_bands)
    shipping_extra_per_kg: int = 100
    free_shipping_threshold: int = 20000
    express_multiplier_bps: int = 15000
    max_parcel_grams: int = 20000
    volumetric_divisor: int = 5

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data)
