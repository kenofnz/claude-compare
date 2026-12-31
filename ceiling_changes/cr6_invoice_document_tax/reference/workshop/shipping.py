"""Shipping charges by weight band and parcel planning."""

from .errors import ShippingError, ValidationError
from .money import apply_bps

METHODS = ("standard", "express")


def check_method(method):
    if method not in METHODS:
        raise ValidationError("unknown shipping method %s" % method)
    return method


def _ceil_div(value, divisor):
    return -(-value // divisor)


def chargeable_grams(config, weight_grams, volume_cm3):
    """Greater of actual weight and volumetric weight (rounded up)."""
    volumetric = _ceil_div(volume_cm3, config.volumetric_divisor)
    return max(weight_grams, volumetric)


def band_charge(config, grams):
    """Charge for a chargeable weight from the configured bands."""
    if grams <= 0:
        return 0
    for max_grams, charge in config.shipping_bands:
        if grams <= max_grams:
            return charge
    last_max, last_charge = config.shipping_bands[-1]
    extra_kg = _ceil_div(grams - last_max, 1000)
    return last_charge + extra_kg * config.shipping_extra_per_kg


def free_shipping_threshold(config, tier):
    """Merchandise subtotal from which standard shipping is free."""
    if tier == "gold":
        return config.free_shipping_threshold // 2
    return config.free_shipping_threshold


def shipping_charge(config, weight_grams, volume_cm3, merchandise, tier, method):
    """Shipping charge for an order."""
    check_method(method)
    charge = band_charge(config, chargeable_grams(config, weight_grams, volume_cm3))
    if method == "express":
        return apply_bps(charge, config.express_multiplier_bps)
    if merchandise >= free_shipping_threshold(config, tier):
        return 0
    return charge


def plan_parcels(units, max_grams):
    """Pack units into parcels of at most ``max_grams``.

    ``units`` is a list of ``(line_no, unit_grams, qty)``. Lines are packed
    in the order given; a parcel is closed as soon as the next unit does
    not fit. Returns one ``{line_no: qty}`` dict per parcel.
    """
    parcels = []
    current = {}
    weight = 0
    for line_no, unit_grams, qty in units:
        if unit_grams > max_grams:
            raise ShippingError(
                "a unit of line %d exceeds the parcel weight limit" % line_no
            )
        remaining = qty
        while remaining > 0:
            if unit_grams == 0:
                fit = remaining
            else:
                fit = min(remaining, (max_grams - weight) // unit_grams)
            if fit == 0:
                parcels.append(current)
                current = {}
                weight = 0
                continue
            current[line_no] = current.get(line_no, 0) + fit
            weight += fit * unit_grams
            remaining -= fit
    if current:
        parcels.append(current)
    return parcels
