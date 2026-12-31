"""Sales orders: placement, credit holds, shipments and cancellation."""

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from .customers import (
    deposit_payments,
    deposit_unapplied,
    exceeds_credit,
    is_tax_exempt,
)
from .errors import (
    InsufficientStockError,
    InvalidStateError,
    NotFoundError,
    ValidationError,
)
from .inventory import fill_backorders
from .pricing import price_lines
from .money import apply_bps
from .serial import from_plain
from .shipping import check_method, plan_parcels, shipping_charge
from .tax import shipping_tax, tax_lines

OPEN_STATES = ("confirmed", "partially_shipped")
STATES = ("on_hold", "confirmed", "partially_shipped", "shipped", "cancelled", "closed")


@dataclass
class OrderLine:
    line_no: int
    sku: str
    qty: int
    unit_price: int
    gross: int
    tier_discount: int
    promo_discount: int
    net: int
    tax_class: str
    taxable: int
    tax: int
    qty_shipped: int = 0
    qty_cancelled: int = 0
    qty_invoiced: int = 0
    qty_returned: int = 0

    @property
    def total(self):
        return self.taxable + self.tax

    @property
    def open_qty(self):
        return self.qty - self.qty_shipped - self.qty_cancelled

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data)


@dataclass
class Order:
    id: str
    customer_id: str
    placed_on: date
    status: str
    lines: list
    promo_codes: list
    shipping_method: str
    shipping_charge: int
    shipping_tax: int
    quote_id: Optional[str] = None
    deposit_required: int = 0

    @property
    def total(self):
        return (
            sum(line.total for line in self.lines)
            + self.shipping_charge
            + self.shipping_tax
        )

    def line(self, line_no):
        for line in self.lines:
            if line.line_no == line_no:
                return line
        raise NotFoundError("order %s has no line %s" % (self.id, line_no))

    @classmethod
    def from_dict(cls, data):
        return from_plain(
            cls, data, dates=("placed_on",), nested={"lines": OrderLine.from_dict}
        )


@dataclass
class ShipmentLine:
    line_no: int
    qty: int
    cogs: int

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data)


@dataclass
class Shipment:
    id: str
    order_id: str
    warehouse: str
    shipped_on: date
    lines: list = field(default_factory=list)
    parcels: int = 0
    invoice_number: Optional[str] = None

    @property
    def cogs(self):
        return sum(line.cogs for line in self.lines)

    def line(self, line_no):
        for line in self.lines:
            if line.line_no == line_no:
                return line
        raise NotFoundError("shipment %s has no line %s" % (self.id, line_no))

    @classmethod
    def from_dict(cls, data):
        return from_plain(
            cls, data, dates=("shipped_on",), nested={"lines": ShipmentLine.from_dict}
        )


def compute_totals(store, customer, priced_lines, shipping_method):
    """Tax the lines and rate shipping as of today.

    Returns ``(line_taxes, shipping_taxable, shipping_tax)`` where
    ``line_taxes`` is a list of ``(taxable, tax)`` per line.
    """
    check_method(shipping_method)
    today = store.today
    region = store.tax.get(customer.region)
    exempt = is_tax_exempt(customer, today)
    line_taxes = tax_lines(
        region, [(line.net, line.tax_class) for line in priced_lines], exempt
    )
    weight = volume = 0
    for line in priced_lines:
        product = store.catalog.get(line.sku)
        weight += product.weight_grams * line.qty
        volume += product.volume_cm3 * line.qty
    charge = shipping_charge(
        store.config,
        weight,
        volume,
        sum(line.net for line in priced_lines),
        customer.tier,
        shipping_method,
    )
    ship_taxable, ship_tax = shipping_tax(region, charge, exempt)
    return line_taxes, ship_taxable, ship_tax


def create_order(store, customer, priced, shipping_method="standard", quote_id=None):
    """Turn a priced document into an order, applying the credit check."""
    line_taxes, ship_taxable, ship_tax = compute_totals(
        store, customer, priced.lines, shipping_method
    )
    lines = [
        OrderLine(
            line_no=line.line_no,
            sku=line.sku,
            qty=line.qty,
            unit_price=line.unit_price,
            gross=line.gross,
            tier_discount=line.tier_discount,
            promo_discount=line.promo_discount,
            net=line.net,
            tax_class=line.tax_class,
            taxable=taxable,
            tax=tax,
        )
        for line, (taxable, tax) in zip(priced.lines, line_taxes)
    ]
    order = Order(
        id=store.next_number("SO"),
        customer_id=customer.id,
        placed_on=store.today,
        status="confirmed",
        lines=lines,
        promo_codes=list(priced.promo_codes),
        shipping_method=shipping_method,
        shipping_charge=ship_taxable,
        shipping_tax=ship_tax,
        quote_id=quote_id,
    )
    order.deposit_required = apply_bps(order.total, customer.deposit_bps)
    for code in order.promo_codes:
        store.promos.get(code).used += 1
    if quote_id is not None:
        store.inventory.release(quote_id)
    if exceeds_credit(store, customer, order.total):
        order.status = "on_hold"
    store.orders[order.id] = order
    store.log(
        "order.placed",
        order.id,
        customer=customer.id,
        total=order.total,
        status=order.status,
    )
    if order.status == "on_hold":
        store.log("order.held", order.id, total=order.total)
    else:
        _allocate(store, order)
    return order


def place_order(store, customer_id, items, promo_codes=(), shipping_method="standard"):
    """Price ``items`` at today's prices and create the order."""
    customer = store.customers.get(customer_id)
    check_method(shipping_method)
    priced = price_lines(store, customer, items, promo_codes, store.today)
    return create_order(store, customer, priced, shipping_method)


def _allocate(store, order):
    """Reserve stock for each line in line order; back-order any shortfall."""
    inventory = store.inventory
    for line in order.lines:
        got = inventory.allocate(
            line.sku, line.open_qty, order.id, line.line_no, store.today
        )
        if got < line.open_qty:
            inventory.add_backorder(
                line.sku, line.open_qty - got, order.id, line.line_no, order.placed_on
            )


def _confirm(store, order, override):
    order.status = "confirmed"
    store.log("order.released", order.id, override=override)
    _allocate(store, order)


def _held_order(store, order_id):
    order = store.order(order_id)
    if order.status != "on_hold":
        raise InvalidStateError("order %s is not on hold" % order_id)
    return order


def review_hold(store, order_id):
    """Release a held order if the customer's credit now covers it."""
    order = _held_order(store, order_id)
    customer = store.customers.get(order.customer_id)
    if exceeds_credit(store, customer, order.total):
        return False
    _confirm(store, order, override=False)
    return True


def release_hold(store, order_id):
    """Release a held order regardless of the credit limit."""
    order = _held_order(store, order_id)
    _confirm(store, order, override=True)
    return order


def review_holds(store, customer_id):
    """Review a customer's held orders, oldest first; return released ids."""
    held = sorted(
        (
            order
            for order in store.orders.values()
            if order.customer_id == customer_id and order.status == "on_hold"
        ),
        key=lambda order: (order.placed_on, order.id),
    )
    return [order.id for order in held if review_hold(store, order.id)]


def _shippable_order(store, order_id):
    """The order, provided its state and its deposit allow shipping."""
    order = store.order(order_id)
    if order.status not in OPEN_STATES:
        raise InvalidStateError(
            "order %s cannot ship while %s" % (order_id, order.status)
        )
    received = sum(payment.amount for payment in deposit_payments(store, order.id))
    if received < order.deposit_required:
        raise InvalidStateError(
            "order %s cannot ship before its deposit is received" % order_id
        )
    return order


def ship(store, order_id, warehouse, quantities):
    """Ship reserved quantities (``{line_no: qty}``) from one warehouse."""
    order = _shippable_order(store, order_id)
    store.inventory.warehouse(warehouse)
    if not quantities:
        raise ValidationError("a shipment needs at least one line")
    picks = []
    for line_no in sorted(quantities):
        qty = quantities[line_no]
        line = order.line(line_no)
        if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
            raise ValidationError("shipped quantity must be a positive integer")
        if qty > store.inventory.reserved_for(order.id, line_no, warehouse):
            raise InsufficientStockError(
                "line %d has less than %d reserved in %s" % (line_no, qty, warehouse)
            )
        picks.append((line, qty))
    parcels = plan_parcels(
        [
            (line.line_no, store.catalog.get(line.sku).weight_grams, qty)
            for line, qty in picks
        ],
        store.config.max_parcel_grams,
    )
    shipment = Shipment(
        id=store.next_number("SH"),
        order_id=order.id,
        warehouse=warehouse,
        shipped_on=store.today,
        parcels=len(parcels),
    )
    for line, qty in picks:
        cogs = store.inventory.consume(line.sku, warehouse, qty, order.id, line.line_no)
        line.qty_shipped += qty
        shipment.lines.append(ShipmentLine(line_no=line.line_no, qty=qty, cogs=cogs))
    if all(line.open_qty == 0 for line in order.lines):
        order.status = "shipped"
    else:
        order.status = "partially_shipped"
    store.shipments[shipment.id] = shipment
    store.log(
        "order.shipped",
        order.id,
        shipment=shipment.id,
        warehouse=warehouse,
        units=sum(qty for _, qty in picks),
        status=order.status,
    )
    return shipment


def ship_available(store, order_id):
    """Ship everything reserved, one shipment per warehouse in priority order."""
    order = _shippable_order(store, order_id)
    shipments = []
    for warehouse in store.inventory.ordered_warehouses(active_only=False):
        quantities = {}
        for line in order.lines:
            reserved = store.inventory.reserved_for(
                order.id, line.line_no, warehouse.code
            )
            if reserved > 0:
                quantities[line.line_no] = reserved
        if quantities:
            shipments.append(ship(store, order.id, warehouse.code, quantities))
    return shipments


def refund_deposit(store, order):
    """Move the deposit still held on an order to account credit."""
    refunded = 0
    for payment in deposit_payments(store, order.id):
        rest = deposit_unapplied(payment)
        payment.to_credit += rest
        refunded += rest
    if refunded > 0:
        store.customers.get(order.customer_id).account_credit += refunded
        store.log("deposit.refunded", order.id, amount=refunded)


def cancel(store, order_id):
    """Cancel an unshipped order, or close a partially shipped one."""
    order = store.order(order_id)
    if order.status in ("on_hold", "confirmed"):
        order.status = "cancelled"
        for code in order.promo_codes:
            promo = store.promos.get(code)
            promo.used = max(0, promo.used - 1)
    elif order.status == "partially_shipped":
        order.status = "closed"
    else:
        raise InvalidStateError(
            "order %s cannot be cancelled while %s" % (order_id, order.status)
        )
    cancelled = 0
    for line in order.lines:
        cancelled += line.open_qty
        line.qty_cancelled += line.open_qty
    store.inventory.release(order.id)
    store.log("order.%s" % order.status, order.id, units=cancelled)
    refund_deposit(store, order)
    fill_backorders(store)
    review_holds(store, order.customer_id)
    return order
