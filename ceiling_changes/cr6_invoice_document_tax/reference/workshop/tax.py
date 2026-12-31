"""Regional tax: classes, inclusive or exclusive prices, rounding modes."""

from dataclasses import dataclass, field

from .errors import DuplicateError, NotFoundError, TaxError, ValidationError
from .money import BPS, allocate, apply_bps, round_half_up
from .serial import from_plain, to_plain

ROUNDING_MODES = ("line", "document")


@dataclass
class Region:
    code: str
    rates: dict = field(default_factory=dict)
    prices_include_tax: bool = False
    rounding: str = "line"
    shipping_class: str = "standard"

    def rate(self, tax_class):
        """Rate in basis points for a tax class."""
        try:
            return self.rates[tax_class]
        except KeyError:
            raise TaxError(
                "region %s has no rate for tax class %s" % (self.code, tax_class)
            )

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data)


class TaxTable:
    """Tax regions by code."""

    def __init__(self):
        self.regions = {}

    def add(self, region):
        if region.code in self.regions:
            raise DuplicateError("region %s already exists" % region.code)
        if region.rounding not in ROUNDING_MODES:
            raise ValidationError("unknown rounding mode %s" % region.rounding)
        for tax_class, bps in region.rates.items():
            if isinstance(bps, bool) or not isinstance(bps, int) or bps < 0:
                raise ValidationError("rate for %s must be bps >= 0" % tax_class)
        if region.shipping_class not in region.rates:
            raise ValidationError("shipping tax class has no rate")
        self.regions[region.code] = region
        return region

    def get(self, code):
        try:
            return self.regions[code]
        except KeyError:
            raise NotFoundError("unknown region %s" % code)

    def to_list(self):
        return [to_plain(region) for region in self.regions.values()]

    @classmethod
    def from_list(cls, items):
        table = cls()
        for item in items:
            region = Region.from_dict(item)
            table.regions[region.code] = region
        return table


def _tax_on(region, amount, rate):
    """Tax contained in or due on ``amount`` at ``rate`` for the region."""
    if region.prices_include_tax:
        return amount - round_half_up(amount * BPS, BPS + rate)
    return apply_bps(amount, rate)


def tax_lines(region, amounts, exempt=False):
    """Tax a document's lines.

    ``amounts`` is a list of ``(net, tax_class)``. Returns a list of
    ``(taxable, tax)`` in the same order, where ``taxable + tax`` is the
    amount payable for the line.
    """
    rates = [region.rate(tax_class) for _, tax_class in amounts]
    nets = [net for net, _ in amounts]
    if region.rounding == "line":
        taxes = [_tax_on(region, net, rate) for net, rate in zip(nets, rates)]
    else:
        taxes = [0] * len(amounts)
        for tax_class in sorted({tax_class for _, tax_class in amounts}):
            members = [
                index
                for index, (_, line_class) in enumerate(amounts)
                if line_class == tax_class
            ]
            class_nets = [nets[index] for index in members]
            class_tax = _tax_on(region, sum(class_nets), region.rate(tax_class))
            for index, share in zip(members, allocate(class_tax, class_nets)):
                taxes[index] = share
    result = []
    for net, tax in zip(nets, taxes):
        taxable = net - tax if region.prices_include_tax else net
        result.append((taxable, 0 if exempt else tax))
    return result


def shipping_tax(region, charge, exempt=False):
    """Tax a shipping charge on its own; returns ``(taxable, tax)``."""
    tax = _tax_on(region, charge, region.rate(region.shipping_class))
    taxable = charge - tax if region.prices_include_tax else charge
    return taxable, 0 if exempt else tax


def document_tax_due(inclusive, rate, base):
    """Tax on a cumulative class base: contained in it or due on top of it."""
    if inclusive:
        return base - round_half_up(base * BPS, BPS + rate)
    return apply_bps(base, rate)
