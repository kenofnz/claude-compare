"""Customer returns: windows, refunds, restocking fees and restocking."""

from dataclasses import dataclass
from datetime import date

from .errors import ReturnWindowError, ValidationError
from .inventory import receive_stock
from .invoicing import CreditLine, issue_credit_note
from .money import apply_bps, prorate_step, round_half_up
from .serial import from_plain

REASONS = ("unwanted", "faulty")
CONDITIONS = ("resalable", "damaged")


@dataclass
class ReturnLine:
    line_no: int
    sku: str
    qty: int
    taxable: int
    tax: int
    fee: int
    restocked_qty: int = 0
    restock_value: int = 0

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data)


@dataclass
class Return:
    id: str
    invoice_number: str
    customer_id: str
    created_on: date
    reason: str
    condition: str
    lines: list
    shipping: int
    shipping_tax: int
    fee: int
    refund_total: int
    credit_note_number: str

    @property
    def restock_value(self):
        return sum(line.restock_value for line in self.lines)

    @classmethod
    def from_dict(cls, data):
        return from_plain(
            cls, data, dates=("created_on",), nested={"lines": ReturnLine.from_dict}
        )


def return_window_days(config, customer, reason):
    """Days after the invoice date during which a return is accepted."""
    if reason == "faulty":
        return config.faulty_window_days
    if customer.tier == "gold":
        return config.return_window_days + config.gold_return_extra_days
    return config.return_window_days


def fee_bps(config, reason, condition, contract=False):
    """Restocking fee rate for a returned line."""
    if reason == "faulty":
        return 0
    if condition == "damaged":
        return config.damaged_fee_bps
    if contract:
        return config.contract_restocking_fee_bps
    return config.restocking_fee_bps


def create_return(
    store, invoice_number, quantities, reason="unwanted", condition="resalable"
):
    """Return goods billed on an invoice (``{line_no: qty}``) and credit them."""
    invoice = store.invoice(invoice_number)
    customer = store.customers.get(invoice.customer_id)
    if reason not in REASONS:
        raise ValidationError("unknown return reason %s" % reason)
    if condition not in CONDITIONS:
        raise ValidationError("unknown return condition %s" % condition)
    if not quantities:
        raise ValidationError("a return needs at least one line")
    today = store.today
    window = return_window_days(store.config, customer, reason)
    if (today - invoice.issued_on).days > window:
        raise ReturnWindowError(
            "invoice %s is outside the %d-day return window" % (invoice_number, window)
        )
    picks = []
    for line_no in sorted(quantities):
        qty = quantities[line_no]
        line = invoice.line(line_no)
        if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
            raise ValidationError("returned quantity must be a positive integer")
        if qty > line.qty - line.qty_returned:
            raise ValidationError(
                "line %d has only %d left to return"
                % (line_no, line.qty - line.qty_returned)
            )
        picks.append((line, qty))

    restock = reason == "unwanted" and condition == "resalable"
    shipment = store.shipment(invoice.shipment_id)
    order = store.order(invoice.order_id)
    lines = []
    for line, qty in picks:
        taxable = prorate_step(line.taxable, line.qty_returned, qty, line.qty)
        tax = prorate_step(line.tax, line.qty_returned, qty, line.qty)
        rate = fee_bps(
            store.config, reason, condition, line.contract_id is not None
        )
        returned = ReturnLine(
            line_no=line.line_no,
            sku=line.sku,
            qty=qty,
            taxable=taxable,
            tax=tax,
            fee=apply_bps(taxable, rate),
        )
        if restock:
            shipped = shipment.line(line.line_no)
            returned.restocked_qty = qty
            returned.restock_value = qty * round_half_up(shipped.cogs, shipped.qty)
        lines.append(returned)

    units = sum(qty for _, qty in picks)
    shipping = shipping_tax = 0
    if reason == "faulty":
        done = invoice.shipping_refund_units
        shipping = prorate_step(invoice.shipping, done, units, invoice.units)
        shipping_tax = prorate_step(invoice.shipping_tax, done, units, invoice.units)
        invoice.shipping_refund_units += units
    fee = sum(line.fee for line in lines)
    note = issue_credit_note(
        store,
        invoice.number,
        lines=[
            CreditLine(line_no=line.line_no, qty=line.qty, taxable=line.taxable, tax=line.tax)
            for line in lines
        ],
        shipping=shipping,
        shipping_tax=shipping_tax,
        fee=fee,
        reason="return:%s" % reason,
    )
    for line, qty in picks:
        line.qty_returned += qty
        order.line(line.line_no).qty_returned += qty
    record = Return(
        id=store.next_number("RET"),
        invoice_number=invoice.number,
        customer_id=customer.id,
        created_on=today,
        reason=reason,
        condition=condition,
        lines=lines,
        shipping=shipping,
        shipping_tax=shipping_tax,
        fee=fee,
        refund_total=note.total,
        credit_note_number=note.number,
    )
    store.returns[record.id] = record
    store.log(
        "return.created",
        record.id,
        invoice=invoice.number,
        units=units,
        refund=note.total,
        reason=reason,
        condition=condition,
    )
    for line in lines:
        if line.restocked_qty:
            receive_stock(
                store,
                line.sku,
                shipment.warehouse,
                line.restocked_qty,
                line.restock_value // line.restocked_qty,
            )
    return record
