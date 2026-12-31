"""Multi-warehouse stock: FIFO lots, reservations, allocation, back-orders."""

from dataclasses import dataclass
from datetime import date
from typing import Optional

from .errors import (
    DuplicateError,
    InsufficientStockError,
    NotFoundError,
    ValidationError,
)
from .serial import from_plain, to_plain


@dataclass
class Warehouse:
    code: str
    priority: int = 1
    active: bool = True

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data)


@dataclass
class Lot:
    id: str
    sku: str
    warehouse: str
    received: date
    unit_cost: int
    qty: int

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data, dates=("received",))


@dataclass
class Reservation:
    id: int
    sku: str
    warehouse: str
    qty: int
    owner: str
    line_no: int
    expires: Optional[date] = None

    def active_on(self, day):
        """A reservation holds stock through its expiry date."""
        return self.expires is None or day <= self.expires

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data, dates=("expires",))


@dataclass
class Backorder:
    sku: str
    qty: int
    owner: str
    line_no: int
    since: date

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data, dates=("since",))


def _positive(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationError("%s must be a positive integer" % name)


class Inventory:
    """Stock state: warehouses, lots, reservations and back-orders."""

    def __init__(self):
        self.warehouses = {}
        self.lots = []
        self.reservations = []
        self.backorders = []
        self.lot_seq = 0
        self.reservation_seq = 0

    def add_warehouse(self, warehouse):
        if warehouse.code in self.warehouses:
            raise DuplicateError("warehouse %s already exists" % warehouse.code)
        self.warehouses[warehouse.code] = warehouse
        return warehouse

    def warehouse(self, code):
        try:
            return self.warehouses[code]
        except KeyError:
            raise NotFoundError("unknown warehouse %s" % code)

    def ordered_warehouses(self, active_only=True):
        """Warehouses by ascending priority, then code."""
        chosen = [
            warehouse
            for warehouse in self.warehouses.values()
            if warehouse.active or not active_only
        ]
        return sorted(chosen, key=lambda warehouse: (warehouse.priority, warehouse.code))

    def lots_for(self, sku, warehouse=None):
        """Lots holding stock, oldest first (received date, then lot id)."""
        chosen = [
            lot
            for lot in self.lots
            if lot.sku == sku
            and lot.qty > 0
            and (warehouse is None or lot.warehouse == warehouse)
        ]
        return sorted(chosen, key=lambda lot: (lot.received, lot.id))

    def on_hand(self, sku, warehouse=None):
        return sum(lot.qty for lot in self.lots_for(sku, warehouse))

    def reserved(self, sku, warehouse, today):
        """Quantity held by reservations still active on ``today``."""
        return sum(
            reservation.qty
            for reservation in self.reservations
            if reservation.sku == sku
            and reservation.warehouse == warehouse
            and reservation.active_on(today)
        )

    def available(self, sku, warehouse, today):
        return self.on_hand(sku, warehouse) - self.reserved(sku, warehouse, today)

    def receive(self, sku, warehouse, qty, unit_cost, received):
        """Add a new lot and return it."""
        self.warehouse(warehouse)
        _positive(qty, "quantity")
        if isinstance(unit_cost, bool) or not isinstance(unit_cost, int) or unit_cost < 0:
            raise ValidationError("unit cost must not be negative")
        self.lot_seq += 1
        lot = Lot(
            id="LOT-%06d" % self.lot_seq,
            sku=sku,
            warehouse=warehouse,
            received=received,
            unit_cost=unit_cost,
            qty=qty,
        )
        self.lots.append(lot)
        return lot

    def reserve(self, sku, warehouse, qty, owner, line_no, today, expires=None):
        """Reserve available stock in one warehouse."""
        self.warehouse(warehouse)
        _positive(qty, "quantity")
        if qty > self.available(sku, warehouse, today):
            raise InsufficientStockError(
                "not enough %s available in %s" % (sku, warehouse)
            )
        self.reservation_seq += 1
        reservation = Reservation(
            id=self.reservation_seq,
            sku=sku,
            warehouse=warehouse,
            qty=qty,
            owner=owner,
            line_no=line_no,
            expires=expires,
        )
        self.reservations.append(reservation)
        return reservation

    def allocate(self, sku, qty, owner, line_no, today, expires=None):
        """Reserve up to ``qty`` across warehouses; return the quantity reserved.

        The first warehouse in priority order able to cover the whole
        quantity takes it all; otherwise warehouses are drained in priority
        order.
        """
        if isinstance(qty, bool) or not isinstance(qty, int) or qty < 0:
            raise ValidationError("quantity must not be negative")
        if qty == 0:
            return 0
        warehouses = self.ordered_warehouses()
        for warehouse in warehouses:
            if self.available(sku, warehouse.code, today) >= qty:
                self.reserve(sku, warehouse.code, qty, owner, line_no, today, expires)
                return qty
        remaining = qty
        for warehouse in warehouses:
            take = min(self.available(sku, warehouse.code, today), remaining)
            if take > 0:
                self.reserve(sku, warehouse.code, take, owner, line_no, today, expires)
                remaining -= take
        return qty - remaining

    def add_backorder(self, sku, qty, owner, line_no, since):
        _positive(qty, "quantity")
        backorder = Backorder(
            sku=sku, qty=qty, owner=owner, line_no=line_no, since=since
        )
        self.backorders.append(backorder)
        return backorder

    def backordered(self, owner, line_no=None):
        return sum(
            backorder.qty
            for backorder in self.backorders
            if backorder.owner == owner
            and (line_no is None or backorder.line_no == line_no)
        )

    def reduce_backorder(self, owner, line_no, qty):
        """Take ``qty`` off the back-order of one order line."""
        for backorder in self.backorders:
            if backorder.owner == owner and backorder.line_no == line_no:
                backorder.qty -= qty
        self.backorders = [
            backorder for backorder in self.backorders if backorder.qty > 0
        ]

    def reserved_for(self, owner, line_no=None, warehouse=None, today=None):
        """Quantity reserved for an owner, optionally narrowed down."""
        return sum(
            reservation.qty
            for reservation in self.reservations
            if reservation.owner == owner
            and (line_no is None or reservation.line_no == line_no)
            and (warehouse is None or reservation.warehouse == warehouse)
            and (today is None or reservation.active_on(today))
        )

    def release(self, owner):
        """Drop every reservation and back-order of an owner."""
        released = self.reserved_for(owner)
        self.reservations = [
            reservation
            for reservation in self.reservations
            if reservation.owner != owner
        ]
        self.backorders = [
            backorder for backorder in self.backorders if backorder.owner != owner
        ]
        return released

    def expire(self, today):
        """Remove and return reservations whose expiry date has passed."""
        expired = [
            reservation
            for reservation in self.reservations
            if not reservation.active_on(today)
        ]
        self.reservations = [
            reservation
            for reservation in self.reservations
            if reservation.active_on(today)
        ]
        return expired

    def _take_fifo(self, sku, warehouse, qty):
        """Remove ``qty`` from the oldest lots; return ``(lot, qty)`` pieces."""
        if qty > self.on_hand(sku, warehouse):
            raise InsufficientStockError(
                "not enough %s on hand in %s" % (sku, warehouse)
            )
        pieces = []
        remaining = qty
        for lot in self.lots_for(sku, warehouse):
            if remaining == 0:
                break
            take = min(lot.qty, remaining)
            lot.qty -= take
            remaining -= take
            pieces.append((lot, take))
        self.lots = [lot for lot in self.lots if lot.qty > 0]
        return pieces

    def consume(self, sku, warehouse, qty, owner, line_no):
        """Ship reserved stock; return its FIFO cost."""
        _positive(qty, "quantity")
        mine = [
            reservation
            for reservation in self.reservations
            if reservation.owner == owner
            and reservation.line_no == line_no
            and reservation.warehouse == warehouse
            and reservation.sku == sku
        ]
        if sum(reservation.qty for reservation in mine) < qty:
            raise InsufficientStockError(
                "%s line %d has less than %d reserved in %s"
                % (owner, line_no, qty, warehouse)
            )
        remaining = qty
        for reservation in mine:
            take = min(reservation.qty, remaining)
            reservation.qty -= take
            remaining -= take
        self.reservations = [
            reservation for reservation in self.reservations if reservation.qty > 0
        ]
        pieces = self._take_fifo(sku, warehouse, qty)
        return sum(lot.unit_cost * taken for lot, taken in pieces)

    def remove_available(self, sku, warehouse, qty, today):
        """Remove unreserved stock FIFO; return ``(lot, qty)`` pieces."""
        self.warehouse(warehouse)
        _positive(qty, "quantity")
        if qty > self.available(sku, warehouse, today):
            raise InsufficientStockError(
                "only unreserved stock of %s in %s can be removed" % (sku, warehouse)
            )
        return self._take_fifo(sku, warehouse, qty)

    def fifo_cost(self, sku, qty, fallback_unit_cost):
        """Estimated cost of the next ``qty`` units across all warehouses.

        Uses lots oldest first regardless of reservations; units beyond the
        stock on hand are costed at ``fallback_unit_cost``.
        """
        cost = 0
        remaining = qty
        for lot in self.lots_for(sku):
            if remaining == 0:
                break
            take = min(lot.qty, remaining)
            cost += take * lot.unit_cost
            remaining -= take
        return cost + remaining * fallback_unit_cost

    def fill(self, today):
        """Allocate free stock to back-orders, oldest first.

        Returns ``(owner, line_no, sku, qty)`` for each back-order that
        received stock.
        """
        fills = []
        queue = sorted(
            self.backorders,
            key=lambda backorder: (backorder.since, backorder.owner, backorder.line_no),
        )
        for backorder in queue:
            got = self.allocate(
                backorder.sku, backorder.qty, backorder.owner, backorder.line_no, today
            )
            if got > 0:
                backorder.qty -= got
                fills.append((backorder.owner, backorder.line_no, backorder.sku, got))
        self.backorders = [
            backorder for backorder in self.backorders if backorder.qty > 0
        ]
        return fills

    def to_dict(self):
        return {
            "warehouses": [to_plain(item) for item in self.warehouses.values()],
            "lots": [to_plain(item) for item in self.lots],
            "reservations": [to_plain(item) for item in self.reservations],
            "backorders": [to_plain(item) for item in self.backorders],
            "lot_seq": self.lot_seq,
            "reservation_seq": self.reservation_seq,
        }

    @classmethod
    def from_dict(cls, data):
        inventory = cls()
        for item in data["warehouses"]:
            warehouse = Warehouse.from_dict(item)
            inventory.warehouses[warehouse.code] = warehouse
        inventory.lots = [Lot.from_dict(item) for item in data["lots"]]
        inventory.reservations = [
            Reservation.from_dict(item) for item in data["reservations"]
        ]
        inventory.backorders = [
            Backorder.from_dict(item) for item in data["backorders"]
        ]
        inventory.lot_seq = data["lot_seq"]
        inventory.reservation_seq = data["reservation_seq"]
        return inventory


def fill_backorders(store):
    """Give newly free stock to waiting back-orders and log each fill."""
    fills = store.inventory.fill(store.today)
    for owner, line_no, sku, qty in fills:
        store.log("backorder.filled", owner, line_no=line_no, sku=sku, qty=qty)
    return fills


def receive_stock(store, sku, warehouse, qty, unit_cost=None):
    """Receive stock into a warehouse at ``unit_cost`` (default standard cost)."""
    product = store.catalog.get(sku)
    if unit_cost is None:
        unit_cost = product.standard_cost
    lot = store.inventory.receive(sku, warehouse, qty, unit_cost, store.today)
    store.log(
        "stock.received",
        lot.id,
        sku=sku,
        warehouse=warehouse,
        qty=qty,
        unit_cost=unit_cost,
    )
    fill_backorders(store)
    return lot


def adjust_stock(store, sku, warehouse, delta, unit_cost=None):
    """Correct a stock count by ``delta`` units (positive or negative)."""
    product = store.catalog.get(sku)
    if isinstance(delta, bool) or not isinstance(delta, int) or delta == 0:
        raise ValidationError("adjustment must be a non-zero integer")
    if delta > 0:
        if unit_cost is None:
            unit_cost = product.standard_cost
        store.inventory.receive(sku, warehouse, delta, unit_cost, store.today)
    else:
        store.inventory.remove_available(sku, warehouse, -delta, store.today)
    store.log("stock.adjusted", sku, warehouse=warehouse, delta=delta)
    if delta > 0:
        fill_backorders(store)


def transfer_stock(store, sku, source, target, qty):
    """Move unreserved stock between warehouses, keeping lot dates and costs."""
    store.catalog.get(sku)
    if source == target:
        raise ValidationError("source and target warehouse are the same")
    store.inventory.warehouse(target)
    pieces = store.inventory.remove_available(sku, source, qty, store.today)
    for lot, moved in pieces:
        store.inventory.receive(sku, target, moved, lot.unit_cost, lot.received)
    store.log("stock.transferred", sku, source=source, target=target, qty=qty)
    fill_backorders(store)


def expire_reservations(store):
    """Purge expired reservations, then fill back-orders with freed stock."""
    expired = store.inventory.expire(store.today)
    for reservation in expired:
        store.log(
            "reservation.expired",
            reservation.owner,
            sku=reservation.sku,
            warehouse=reservation.warehouse,
            qty=reservation.qty,
        )
    fill_backorders(store)
    return expired
