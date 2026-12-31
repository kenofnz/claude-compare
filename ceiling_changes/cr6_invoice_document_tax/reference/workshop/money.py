"""Integer-cent money arithmetic shared by every module."""

import re

from .errors import MoneyError

BPS = 10000

_MONEY_PATTERN = re.compile(r"^(-?)(\d+)(?:\.(\d{1,2}))?$")


def require_cents(value, name="amount"):
    """Return ``value`` if it is a plain integer, else raise MoneyError."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise MoneyError("%s must be an integer number of cents" % name)
    return value


def round_half_up(numerator, denominator):
    """Divide and round to the nearest integer, halves away from zero."""
    require_cents(numerator, "numerator")
    require_cents(denominator, "denominator")
    if denominator <= 0:
        raise MoneyError("denominator must be positive")
    if numerator < 0:
        return -round_half_up(-numerator, denominator)
    return (2 * numerator + denominator) // (2 * denominator)


def apply_bps(amount, bps):
    """Return ``bps`` basis points of ``amount``, rounded half up."""
    require_cents(amount)
    require_cents(bps, "bps")
    if bps < 0:
        raise MoneyError("bps must not be negative")
    return round_half_up(amount * bps, BPS)


def allocate(total, weights):
    """Split ``total`` across ``weights`` by the largest-remainder method.

    The shares always sum to ``total``. Leftover cents go to the largest
    fractional remainders, ties to the lowest index. All-zero weights are
    treated as equal weights.
    """
    require_cents(total, "total")
    weights = list(weights)
    for weight in weights:
        require_cents(weight, "weight")
        if weight < 0:
            raise MoneyError("weights must not be negative")
    if not weights:
        if total == 0:
            return []
        raise MoneyError("cannot allocate a non-zero total across nothing")
    if total < 0:
        return [-share for share in allocate(-total, weights)]
    if sum(weights) == 0:
        weights = [1] * len(weights)
    whole = sum(weights)
    shares = [total * weight // whole for weight in weights]
    remainders = [total * weight % whole for weight in weights]
    leftover = total - sum(shares)
    by_remainder = sorted(
        range(len(weights)), key=lambda index: (-remainders[index], index)
    )
    for index in by_remainder[:leftover]:
        shares[index] += 1
    return shares


def prorate(total, part, whole):
    """Return the share of ``total`` for ``part`` out of ``whole`` units."""
    require_cents(total, "total")
    require_cents(part, "part")
    require_cents(whole, "whole")
    if whole <= 0:
        raise MoneyError("whole must be positive")
    if part < 0 or part > whole:
        raise MoneyError("part must be between 0 and whole")
    return round_half_up(total * part, whole)


def prorate_step(total, done, step, whole):
    """Share of ``total`` for the next ``step`` units after ``done`` units.

    Computed as a difference of cumulative shares, so successive steps
    covering all ``whole`` units add up to ``total`` exactly.
    """
    return prorate(total, done + step, whole) - prorate(total, done, whole)


def format_money(cents, currency="USD"):
    """Render cents as ``USD 1,234.56``; negatives as ``-USD 1,234.56``."""
    require_cents(cents)
    units, fraction = divmod(abs(cents), 100)
    sign = "-" if cents < 0 else ""
    return "%s%s %s.%02d" % (sign, currency, format(units, ","), fraction)


def parse_money(text):
    """Parse ``12``, ``12.3`` or ``-12.34`` into integer cents."""
    match = _MONEY_PATTERN.match(text.strip()) if isinstance(text, str) else None
    if match is None:
        raise MoneyError("not a money amount: %r" % (text,))
    sign, units, fraction = match.groups()
    cents = int(units) * 100 + int((fraction or "").ljust(2, "0"))
    return -cents if sign else cents
