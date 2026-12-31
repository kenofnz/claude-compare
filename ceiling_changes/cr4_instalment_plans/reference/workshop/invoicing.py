"""Invoices, payments, credit notes and loyalty credit."""

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Optional

from .customers import loyalty_rate_bps
from .errors import InvalidStateError, NotFoundError, ValidationError
from .money import allocate, apply_bps, prorate_step, require_cents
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
class Instalment:
    due_on: date
    amount: int
    late_fee: int = 0

    @property
    def scheduled(self):
        return self.amount + self.late_fee

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data, dates=("due_on",))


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
    instalments: list = field(default_factory=list)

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
    def late_fees(self):
        return sum(instalment.late_fee for instalment in self.instalments)

    @property
    def balance(self):
        return (
            self.total + self.late_fees - self.paid - self.credited + self.refunded
        )

    def open_amounts(self):
        """Open amount per instalment: the balance sits on the latest ones."""
        rest = self.balance
        amounts = []
        for instalment in reversed(self.instalments):
            part = min(instalment.scheduled, max(0, rest))
            amounts.append(part)
            rest -= part
        amounts.reverse()
        return amounts

    def overdue(self, today):
        """Open amount of the instalments that are past their due date."""
        return sum(
            amount
            for instalment, amount in zip(self.instalments, self.open_amounts())
            if instalment.due_on < today
        )

    def due_now(self, today):
        """What a payment collects first: everything, or the instalments due."""
        if not self.instalments:
            return self.balance
        return sum(
            amount
            for instalment, amount in zip(self.instalments, self.open_amounts())
            if instalment.due_on <= today
        )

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
            nested={"lines": InvoiceLine.from_dict, "instalments": Instalment.from_dict},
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
    applied = {}
    today = store.today
    for due_only in (True, False):
        for invoice in invoices:
            limit = invoice.due_now(today) if due_only else invoice.balance
            part = min(limit, remaining)
            if part <= 0:
                continue
            invoice.paid += part
            remaining -= part
            applied[invoice.number] = applied.get(invoice.number, 0) + part
    touched = [invoice for invoice in invoices if invoice.number in applied]
    payment.allocations = [[invoice.number, applied[invoice.number]] for invoice in touched]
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
    apply_account_credit(store, customer.id, [invoice])
    _settle(store, invoice)
    return invoice


def _is_count(value, minimum):
    return (
        isinstance(value, int) and not isinstance(value, bool) and value >= minimum
    )


def _status_rows(invoice):
    return [
        {
            "instalment": number,
            "due_on": instalment.due_on,
            "amount": instalment.amount,
            "late_fee": instalment.late_fee,
            "open": amount,
        }
        for number, (instalment, amount) in enumerate(
            zip(invoice.instalments, invoice.open_amounts()), start=1
        )
    ]


def plan_status(store, invoice_number):
    """Instalments of an invoice with their open amounts; [] without a plan."""
    return _status_rows(store.invoice(invoice_number))


def create_plan(store, invoice_number, count, interval_days=30):
    """Spread an invoice's balance over ``count`` equal instalments."""
    invoice = store.invoice(invoice_number)
    if invoice.status != "open":
        raise InvalidStateError("invoice %s is already paid" % invoice_number)
    if invoice.instalments:
        raise InvalidStateError("invoice %s already has a plan" % invoice_number)
    if store.today > invoice.due_on:
        raise InvalidStateError("invoice %s is already overdue" % invoice_number)
    if not _is_count(count, 2):
        raise ValidationError("a plan needs at least two instalments")
    if not _is_count(interval_days, 1):
        raise ValidationError("the interval must be at least one day")
    if invoice.balance < count:
        raise ValidationError("the balance is too small for that many instalments")
    amounts = allocate(invoice.balance, [1] * count)
    invoice.instalments = [
        Instalment(
            due_on=invoice.due_on + timedelta(days=index * interval_days),
            amount=amount,
        )
        for index, amount in enumerate(amounts)
    ]
    store.log(
        "plan.created",
        invoice.number,
        customer=invoice.customer_id,
        count=count,
        interval_days=interval_days,
    )
    return _status_rows(invoice)


def charge_late_fees(store):
    """Charge each overdue, unpaid instalment its late fee, once."""
    today = store.today
    charged = []
    invoices = sorted(
        (
            invoice
            for invoice in store.invoices.values()
            if invoice.status == "open" and invoice.instalments
        ),
        key=lambda invoice: (invoice.issued_on, invoice.number),
    )
    for invoice in invoices:
        for index, instalment in enumerate(invoice.instalments):
            if instalment.due_on >= today or instalment.late_fee != 0:
                continue
            fee = apply_bps(invoice.open_amounts()[index], store.config.late_fee_bps)
            if fee <= 0:
                continue
            instalment.late_fee = fee
            store.log(
                "late_fee.charged", invoice.number, instalment=index + 1, fee=fee
            )
            charged.append((invoice.number, index + 1, fee))
    return charged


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
