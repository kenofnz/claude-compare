"""Quotes: versions, expiry, acceptance and conversion to orders."""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Optional

from .errors import InvalidStateError, QuoteExpiredError
from .inventory import fill_backorders
from .orders import compute_totals, create_order
from .pricing import PricedDocument, PricedLine, price_lines
from .serial import from_plain
from .shipping import check_method

LIVE_STATES = ("draft", "sent", "accepted")
REVISABLE_STATES = ("draft", "sent", "expired")


@dataclass
class QuoteVersion:
    number: int
    created_on: date
    valid_until: date
    lines: list
    promo_codes: list
    tier: str

    @property
    def subtotal(self):
        return sum(line.net for line in self.lines)

    @classmethod
    def from_dict(cls, data):
        return from_plain(
            cls,
            data,
            dates=("created_on", "valid_until"),
            nested={"lines": PricedLine.from_dict},
        )


@dataclass
class Quote:
    id: str
    customer_id: str
    status: str
    versions: list
    hold_stock: bool = False
    shipping_method: str = "standard"
    order_id: Optional[str] = None

    @property
    def current(self):
        return self.versions[-1]

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data, nested={"versions": QuoteVersion.from_dict})


def _new_version(store, customer, items, promo_codes, number):
    today = store.today
    priced = price_lines(store, customer, items, promo_codes, today)
    return QuoteVersion(
        number=number,
        created_on=today,
        valid_until=today + timedelta(days=store.config.quote_validity_days),
        lines=priced.lines,
        promo_codes=priced.promo_codes,
        tier=customer.tier,
    )


def _hold(store, quote):
    """Reserve what is available for the quote's lines until the hold lapses."""
    if not quote.hold_stock:
        return
    today = store.today
    expires = min(
        quote.current.valid_until, today + timedelta(days=store.config.hold_days)
    )
    for line in quote.current.lines:
        store.inventory.allocate(
            line.sku, line.singles, quote.id, line.line_no, today, expires,
            multiple=line.pack_size,
        )


def is_expired(quote, today):
    """A quote is valid through its ``valid_until`` date."""
    return today > quote.current.valid_until


def _expire(store, quote):
    quote.status = "expired"
    store.inventory.release(quote.id)
    store.log("quote.expired", quote.id, version=quote.current.number)
    fill_backorders(store)


def _require_live(store, quote):
    if is_expired(quote, store.today):
        _expire(store, quote)
        raise QuoteExpiredError("quote %s has expired" % quote.id)


def _require_status(quote, allowed, action):
    if quote.status not in allowed:
        raise InvalidStateError(
            "quote %s cannot be %s while %s" % (quote.id, action, quote.status)
        )


def create_quote(
    store, customer_id, items, promo_codes=(), hold_stock=False,
    shipping_method="standard",
):
    """Create a draft quote priced at today's prices."""
    customer = store.customers.get(customer_id)
    check_method(shipping_method)
    version = _new_version(store, customer, items, promo_codes, 1)
    quote = Quote(
        id=store.next_number("Q"),
        customer_id=customer_id,
        status="draft",
        versions=[version],
        hold_stock=hold_stock,
        shipping_method=shipping_method,
    )
    store.quotes[quote.id] = quote
    _hold(store, quote)
    store.log(
        "quote.created", quote.id, customer=customer_id, subtotal=version.subtotal
    )
    return quote


def revise_quote(store, quote_id, items, promo_codes=()):
    """Add a new version priced today; the quote returns to draft."""
    quote = store.quote(quote_id)
    _require_status(quote, REVISABLE_STATES, "revised")
    customer = store.customers.get(quote.customer_id)
    version = _new_version(
        store, customer, items, promo_codes, quote.current.number + 1
    )
    store.inventory.release(quote.id)
    quote.versions.append(version)
    quote.status = "draft"
    _hold(store, quote)
    store.log(
        "quote.revised", quote.id, version=version.number, subtotal=version.subtotal
    )
    fill_backorders(store)
    return quote


def send_quote(store, quote_id):
    quote = store.quote(quote_id)
    _require_status(quote, ("draft",), "sent")
    _require_live(store, quote)
    quote.status = "sent"
    store.log("quote.sent", quote.id, version=quote.current.number)
    return quote


def accept_quote(store, quote_id):
    quote = store.quote(quote_id)
    _require_status(quote, ("sent",), "accepted")
    _require_live(store, quote)
    quote.status = "accepted"
    store.log("quote.accepted", quote.id, version=quote.current.number)
    return quote


def reject_quote(store, quote_id):
    quote = store.quote(quote_id)
    _require_status(quote, ("sent",), "rejected")
    quote.status = "rejected"
    store.inventory.release(quote.id)
    store.log("quote.rejected", quote.id, version=quote.current.number)
    fill_backorders(store)
    return quote


def expire_quotes(store):
    """Mark every live quote past its validity as expired; return their ids."""
    expired = []
    for quote in list(store.quotes.values()):
        if quote.status in LIVE_STATES and is_expired(quote, store.today):
            _expire(store, quote)
            expired.append(quote.id)
    return expired


def quote_totals(store, quote_id):
    """Estimated totals of the current version, taxed and rated as of today."""
    quote = store.quote(quote_id)
    customer = store.customers.get(quote.customer_id)
    version = quote.current
    line_taxes, ship_taxable, ship_tax = compute_totals(
        store, customer, version.lines, quote.shipping_method
    )
    taxable = sum(amount for amount, _ in line_taxes)
    tax = sum(amount for _, amount in line_taxes)
    return {
        "subtotal": version.subtotal,
        "taxable": taxable,
        "tax": tax,
        "shipping": ship_taxable,
        "shipping_tax": ship_tax,
        "total": taxable + tax + ship_taxable + ship_tax,
    }


def convert_quote(store, quote_id):
    """Create an order from an accepted quote at its locked prices."""
    quote = store.quote(quote_id)
    _require_status(quote, ("accepted",), "converted")
    _require_live(store, quote)
    customer = store.customers.get(quote.customer_id)
    version = quote.current
    priced = PricedDocument(
        lines=[replace(line) for line in version.lines],
        promo_codes=list(version.promo_codes),
        price_date=version.created_on,
    )
    order = create_order(
        store, customer, priced, quote.shipping_method, quote_id=quote.id
    )
    quote.status = "converted"
    quote.order_id = order.id
    store.log("quote.converted", quote.id, order=order.id)
    fill_backorders(store)
    return order
