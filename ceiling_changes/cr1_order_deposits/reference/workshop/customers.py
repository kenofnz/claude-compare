"""Customers, tiers, tax exemption and credit exposure."""

from dataclasses import dataclass
from datetime import date
from typing import Optional

from .errors import DuplicateError, NotFoundError, ValidationError
from .money import prorate
from .serial import from_plain, to_plain

TIERS = ("standard", "silver", "gold")
TIER_DISCOUNT_BPS = {"standard": 0, "silver": 500, "gold": 1000}
LOYALTY_RATE_BPS = {"standard": 0, "silver": 100, "gold": 200}


@dataclass
class Customer:
    id: str
    name: str
    tier: str = "standard"
    region: str = "DOM"
    price_list: str = "retail"
    credit_limit: int = 0
    terms_days: int = 30
    tax_exempt: bool = False
    exemption_expiry: Optional[date] = None
    account_credit: int = 0
    loyalty_credit: int = 0
    deposit_bps: int = 0

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data, dates=("exemption_expiry",))


class CustomerBook:
    """Customer master data."""

    def __init__(self):
        self.customers = {}

    def add(self, customer):
        if not customer.id:
            raise ValidationError("customer needs an id")
        if customer.id in self.customers:
            raise DuplicateError("customer %s already exists" % customer.id)
        _check_tier(customer.tier)
        if customer.credit_limit < 0:
            raise ValidationError("credit limit must not be negative")
        if customer.terms_days < 0:
            raise ValidationError("payment terms must not be negative")
        rate = customer.deposit_bps
        if isinstance(rate, bool) or not isinstance(rate, int) or not 0 <= rate <= 10000:
            raise ValidationError("deposit rate must be between 0 and 10000 bps")
        self.customers[customer.id] = customer
        return customer

    def get(self, customer_id):
        try:
            return self.customers[customer_id]
        except KeyError:
            raise NotFoundError("unknown customer %s" % customer_id)

    def set_tier(self, customer_id, tier):
        _check_tier(tier)
        self.get(customer_id).tier = tier

    def to_list(self):
        return [to_plain(customer) for customer in self.customers.values()]

    @classmethod
    def from_list(cls, items):
        book = cls()
        for item in items:
            customer = Customer.from_dict(item)
            book.customers[customer.id] = customer
        return book


def _check_tier(tier):
    if tier not in TIERS:
        raise ValidationError("unknown tier %s" % tier)


def tier_discount_bps(customer):
    return TIER_DISCOUNT_BPS[customer.tier]


def loyalty_rate_bps(customer):
    return LOYALTY_RATE_BPS[customer.tier]


def is_tax_exempt(customer, on_date):
    """True when the customer holds an exemption valid on ``on_date``."""
    if not customer.tax_exempt:
        return False
    return customer.exemption_expiry is None or on_date <= customer.exemption_expiry


def unbilled_order_value(order):
    """Amount of an order that is neither cancelled nor invoiced yet.

    Each component is prorated the same way invoices prorate it, so the
    value moves to the invoices cent for cent as shipments are billed.
    """
    value = 0
    units = live = invoiced = 0
    for line in order.lines:
        kept = line.qty - line.qty_cancelled
        for component in (line.taxable, line.tax):
            value += prorate(component, kept, line.qty)
            value -= prorate(component, line.qty_invoiced, line.qty)
        units += line.qty
        live += kept
        invoiced += line.qty_invoiced
    for component in (order.shipping_charge, order.shipping_tax):
        value += prorate(component, live, units)
        value -= prorate(component, invoiced, units)
    return value


def open_order_value(order):
    """Unbilled value counted as exposure; orders on credit hold carry none."""
    if order.status == "on_hold":
        return 0
    return unbilled_order_value(order)


def deposit_payments(store, order_id):
    """Deposit payments taken on an order, oldest first."""
    chosen = [
        payment
        for payment in store.payments.values()
        if payment.method == "deposit" and payment.order_id == order_id
    ]
    return sorted(chosen, key=lambda payment: payment.id)


def deposit_unapplied(payment):
    """Part of a deposit payment neither applied to an invoice nor refunded."""
    applied = sum(amount for _, amount in payment.allocations)
    return payment.amount - applied - payment.to_credit


def deposit_held(store, order_id):
    """Deposit money still held on an order."""
    return sum(
        deposit_unapplied(payment) for payment in deposit_payments(store, order_id)
    )


def credit_exposure(store, customer_id):
    """Invoice balances plus open order value less account credit and deposits."""
    customer = store.customers.get(customer_id)
    exposure = -customer.account_credit
    for invoice in store.invoices.values():
        if invoice.customer_id == customer_id:
            exposure += invoice.balance
    for order in store.orders.values():
        if order.customer_id == customer_id:
            exposure += open_order_value(order)
            exposure -= deposit_held(store, order.id)
    return exposure


def exceeds_credit(store, customer, new_value):
    """True when adding ``new_value`` takes exposure strictly over the limit."""
    return credit_exposure(store, customer.id) + new_value > customer.credit_limit
