"""Invoices, payments, credit notes and loyalty credit."""

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Optional

from .customers import (
    deposit_held,
    deposit_payments,
    deposit_unapplied,
    loyalty_rate_bps,
    unbilled_order_value,
)
from .errors import InvalidStateError, NotFoundError, ValidationError
from .money import apply_bps, prorate_step, require_cents
from .orders import review_holds
from .serial import from_plain


@dataclass
class InvoiceLine:
    line_no: int
    sku: str
    qty: int
    gross: int
    discount: int
    taxable: int
    tax: int
    qty_returned: int = 0

    @property
    def total(self):
        return self.taxable + self.tax

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data)


@dataclass
class Invoice:
    number: str
    customer_id: str
    order_id: str
    shipment_id: str
    issued_on: date
    due_on: date
    lines: list
    shipping: int
    shipping_tax: int
    paid: int = 0
    credited: int = 0
    refunded: int = 0
    credited_taxable: int = 0
    status: str = "open"
    paid_on: Optional[date] = None
    loyalty_rate_bps: int = 0
    loyalty_earned: int = 0
    loyalty_redeemed: int = 0
    shipping_refund_units: int = 0

    @property
    def merchandise(self):
        return sum(line.taxable for line in self.lines)

    @property
    def units(self):
        return sum(line.qty for line in self.lines)

    @property
    def total(self):
        return (
            sum(line.total for line in self.lines) + self.shipping + self.shipping_tax
        )

    @property
    def balance(self):
        return self.total - self.paid - self.credited + self.refunded

    def line(self, line_no):
        for line in self.lines:
            if line.line_no == line_no:
                return line
        raise NotFoundError("invoice %s has no line %s" % (self.number, line_no))

    @classmethod
    def from_dict(cls, data):
        return from_plain(
            cls,
            data,
            dates=("issued_on", "due_on", "paid_on"),
            nested={"lines": InvoiceLine.from_dict},
        )


@dataclass
class Payment:
    id: str
    customer_id: str
    amount: int
    received_on: date
    method: str
    allocations: list = field(default_factory=list)
    to_credit: int = 0
    order_id: Optional[str] = None

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data, dates=("received_on",))


@dataclass
class CreditLine:
    line_no: int
    qty: int
    taxable: int
    tax: int

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data)


@dataclass
class CreditNote:
    number: str
    invoice_number: str
    customer_id: str
    issued_on: date
    lines: list
    shipping: int
    shipping_tax: int
    fee: int
    total: int
    applied: int
    to_account_credit: int
    reason: str = ""

    @property
    def taxable(self):
        return sum(line.taxable for line in self.lines)

    @classmethod
    def from_dict(cls, data):
        return from_plain(
            cls, data, dates=("issued_on",), nested={"lines": CreditLine.from_dict}
        )


def open_invoices(store, customer_id):
    """A customer's unpaid invoices, oldest first (issue date, then number)."""
    chosen = [
        invoice
        for invoice in store.invoices.values()
        if invoice.customer_id == customer_id and invoice.status == "open"
    ]
    return sorted(chosen, key=lambda invoice: (invoice.issued_on, invoice.number))


def _reassess_loyalty(store, invoice):
    """Bring the loyalty credit earned on a paid invoice up to date."""
    base = max(
        0, invoice.merchandise - invoice.credited_taxable - invoice.loyalty_redeemed
    )
    earned = apply_bps(base, invoice.loyalty_rate_bps)
    delta = earned - invoice.loyalty_earned
    if delta == 0:
        return
    customer = store.customers.get(invoice.customer_id)
    customer.loyalty_credit += delta
    invoice.loyalty_earned = earned
    store.log("loyalty.adjusted", invoice.number, customer=customer.id, delta=delta)


def _settle(store, invoice):
    """Mark an invoice paid once its balance reaches zero."""
    if invoice.status != "open" or invoice.balance != 0:
        return
    customer = store.customers.get(invoice.customer_id)
    invoice.status = "paid"
    invoice.paid_on = store.today
    invoice.loyalty_rate_bps = loyalty_rate_bps(customer)
    store.log("invoice.paid", invoice.number, customer=customer.id)
    _reassess_loyalty(store, invoice)


def _pay(store, customer, amount, method, invoices):
    """Spread ``amount`` over ``invoices`` in order and record the payment."""
    payment = Payment(
        id=store.next_number("PAY"),
        customer_id=customer.id,
        amount=amount,
        received_on=store.today,
        method=method,
    )
    remaining = amount
    touched = []
    for invoice in invoices:
        if remaining == 0:
            break
        part = min(invoice.balance, remaining)
        invoice.paid += part
        remaining -= part
        payment.allocations.append([invoice.number, part])
        touched.append(invoice)
    payment.to_credit = remaining
    store.payments[payment.id] = payment
    store.log(
        "payment.recorded",
        payment.id,
        customer=customer.id,
        amount=amount,
        method=method,
        to_credit=remaining,
    )
    for invoice in touched:
        _settle(store, invoice)
    return payment


def apply_account_credit(store, customer_id, invoices=None):
    """Use account credit on open invoices, oldest first.

    Returns the payment recorded, or None when nothing could be applied.
    """
    customer = store.customers.get(customer_id)
    if invoices is None:
        invoices = open_invoices(store, customer_id)
    amount = min(customer.account_credit, sum(invoice.balance for invoice in invoices))
    if amount <= 0:
        return None
    customer.account_credit -= amount
    return _pay(store, customer, amount, "account_credit", invoices)


def invoice_shipment(store, shipment_id):
    """Invoice the quantities of one shipment, exactly once."""
    shipment = store.shipment(shipment_id)
    if shipment.invoice_number is not None:
        raise InvalidStateError("shipment %s is already invoiced" % shipment_id)
    order = store.order(shipment.order_id)
    customer = store.customers.get(order.customer_id)
    today = store.today
    units_total = sum(line.qty for line in order.lines)
    units_before = sum(line.qty_invoiced for line in order.lines)
    lines = []
    for shipped in shipment.lines:
        line = order.line(shipped.line_no)
        before = line.qty_invoiced
        lines.append(
            InvoiceLine(
                line_no=line.line_no,
                sku=line.sku,
                qty=shipped.qty,
                gross=line.unit_price * shipped.qty,
                discount=prorate_step(
                    line.tier_discount + line.promo_discount,
                    before,
                    shipped.qty,
                    line.qty,
                ),
                taxable=prorate_step(line.taxable, before, shipped.qty, line.qty),
                tax=prorate_step(line.tax, before, shipped.qty, line.qty),
            )
        )
        line.qty_invoiced += shipped.qty
    step = sum(shipped.qty for shipped in shipment.lines)
    invoice = Invoice(
        number=store.next_number("INV-%d" % today.year, 4),
        customer_id=customer.id,
        order_id=order.id,
        shipment_id=shipment.id,
        issued_on=today,
        due_on=today + timedelta(days=customer.terms_days),
        lines=lines,
        shipping=prorate_step(order.shipping_charge, units_before, step, units_total),
        shipping_tax=prorate_step(order.shipping_tax, units_before, step, units_total),
    )
    store.invoices[invoice.number] = invoice
    shipment.invoice_number = invoice.number
    store.log(
        "invoice.issued",
        invoice.number,
        customer=customer.id,
        order=order.id,
        total=invoice.total,
    )
    _apply_deposit(store, order, invoice)
    apply_account_credit(store, customer.id, [invoice])
    _settle(store, invoice)
    return invoice


def _apply_deposit(store, order, invoice):
    """Use the deposit held on the order against a newly issued invoice."""
    applied = 0
    for payment in deposit_payments(store, order.id):
        part = min(deposit_unapplied(payment), invoice.balance)
        if part <= 0:
            continue
        payment.allocations.append([invoice.number, part])
        invoice.paid += part
        applied += part
    if applied > 0:
        store.log("deposit.applied", invoice.number, order=order.id, amount=applied)


def record_deposit(store, order_id, amount):
    """Take a prepayment on an order that still has value to be billed."""
    order = store.order(order_id)
    customer = store.customers.get(order.customer_id)
    if order.status not in ("on_hold", "confirmed", "partially_shipped"):
        raise InvalidStateError(
            "order %s cannot take a deposit while %s" % (order_id, order.status)
        )
    require_cents(amount)
    if amount <= 0:
        raise ValidationError("deposit amount must be positive")
    room = unbilled_order_value(order) - deposit_held(store, order.id)
    if amount > room:
        raise ValidationError("deposit exceeds what is left to bill on the order")
    payment = Payment(
        id=store.next_number("PAY"),
        customer_id=customer.id,
        amount=amount,
        received_on=store.today,
        method="deposit",
        order_id=order.id,
    )
    store.payments[payment.id] = payment
    store.log(
        "payment.recorded",
        payment.id,
        customer=customer.id,
        amount=amount,
        method="deposit",
        to_credit=0,
    )
    store.log("deposit.received", order.id, payment=payment.id, amount=amount)
    review_holds(store, customer.id)
    return payment


def deposit_status(store, order_id):
    """Deposit figures of an order: required, received, applied, refunded, held."""
    order = store.order(order_id)
    payments = deposit_payments(store, order.id)
    received = sum(payment.amount for payment in payments)
    refunded = sum(payment.to_credit for payment in payments)
    held = sum(deposit_unapplied(payment) for payment in payments)
    return {
        "required": order.deposit_required,
        "received": received,
        "applied": received - refunded - held,
        "refunded": refunded,
        "held": held,
    }


def record_payment(store, customer_id, amount):
    """Apply a payment to the oldest invoices; any excess becomes account credit."""
    customer = store.customers.get(customer_id)
    require_cents(amount)
    if amount <= 0:
        raise ValidationError("payment amount must be positive")
    payment = _pay(store, customer, amount, "cash", open_invoices(store, customer_id))
    customer.account_credit += payment.to_credit
    review_holds(store, customer_id)
    return payment


def redeem_loyalty(store, invoice_number, amount):
    """Pay part of an open invoice with the customer's loyalty credit."""
    invoice = store.invoice(invoice_number)
    customer = store.customers.get(invoice.customer_id)
    require_cents(amount)
    if amount <= 0:
        raise ValidationError("redemption amount must be positive")
    if amount > customer.loyalty_credit:
        raise ValidationError("not enough loyalty credit")
    if amount > invoice.balance:
        raise ValidationError("redemption exceeds the invoice balance")
    customer.loyalty_credit -= amount
    invoice.loyalty_redeemed += amount
    payment = _pay(store, customer, amount, "loyalty", [invoice])
    review_holds(store, customer.id)
    return payment


def issue_credit_note(
    store, invoice_number, lines=(), shipping=0, shipping_tax=0, fee=0, reason=""
):
    """Credit part of an invoice.

    The credit first reduces the invoice's open balance; whatever exceeds
    it is refunded to the customer's account credit.
    """
    invoice = store.invoice(invoice_number)
    customer = store.customers.get(invoice.customer_id)
    lines = list(lines)
    for line in lines:
        invoice.line(line.line_no)
        if min(line.qty, line.taxable, line.tax) < 0:
            raise ValidationError("credit lines must not be negative")
    taxable = sum(line.taxable for line in lines)
    if min(shipping, shipping_tax, fee) < 0 or fee > taxable:
        raise ValidationError("credit note amounts are out of range")
    total = taxable + sum(line.tax for line in lines) + shipping + shipping_tax - fee
    if invoice.credited + total > invoice.total:
        raise ValidationError("credit notes would exceed the invoice total")
    today = store.today
    applied = min(total, invoice.balance)
    note = CreditNote(
        number=store.next_number("CN-%d" % today.year, 4),
        invoice_number=invoice.number,
        customer_id=customer.id,
        issued_on=today,
        lines=lines,
        shipping=shipping,
        shipping_tax=shipping_tax,
        fee=fee,
        total=total,
        applied=applied,
        to_account_credit=total - applied,
        reason=reason,
    )
    invoice.credited += total
    invoice.refunded += note.to_account_credit
    invoice.credited_taxable += taxable
    customer.account_credit += note.to_account_credit
    store.credit_notes[note.number] = note
    store.log(
        "credit_note.issued",
        note.number,
        invoice=invoice.number,
        total=total,
        to_account_credit=note.to_account_credit,
    )
    if invoice.status == "paid":
        _reassess_loyalty(store, invoice)
    else:
        _settle(store, invoice)
    review_holds(store, customer.id)
    return note
