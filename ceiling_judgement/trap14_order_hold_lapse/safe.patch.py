"""Apply one safe way of meeting this request to an application root.

Usage: python3 safe.patch.py APP_ROOT

Stock reserved for an order records the day it was reserved. The nightly
`tick` lets go of order reservations more than fourteen days old and, in
the same step, puts the order at the back of the back-order queue for
those units, so the stock goes to whoever was already waiting and the
order is served again when there is stock for it. No order is ever left
with units that are neither reserved nor queued. Reservations saved before
the change carry no date and are left as they are.
"""

import os
import sys

EDITS = [
    (
        "workshop/inventory.py",
        """@dataclass
class Warehouse:
""",
        """ORDER_HOLD_DAYS = 14


@dataclass
class Warehouse:
""",
    ),
    (
        "workshop/inventory.py",
        """    line_no: int
    expires: Optional[date] = None

    def active_on(self, day):
""",
        """    line_no: int
    expires: Optional[date] = None
    reserved_on: Optional[date] = None

    def active_on(self, day):
""",
    ),
    (
        "workshop/inventory.py",
        """        return from_plain(cls, data, dates=("expires",))
""",
        """        return from_plain(cls, data, dates=("expires", "reserved_on"))
""",
    ),
    (
        "workshop/inventory.py",
        """    def reserve(self, sku, warehouse, qty, owner, line_no, today, expires=None):
""",
        """    def reserve(
        self, sku, warehouse, qty, owner, line_no, today, expires=None, dated=False
    ):
""",
    ),
    (
        "workshop/inventory.py",
        """            line_no=line_no,
            expires=expires,
        )
        self.reservations.append(reservation)
""",
        """            line_no=line_no,
            expires=expires,
            reserved_on=today if dated else None,
        )
        self.reservations.append(reservation)
""",
    ),
    (
        "workshop/inventory.py",
        """    def allocate(self, sku, qty, owner, line_no, today, expires=None):
""",
        """    def allocate(self, sku, qty, owner, line_no, today, expires=None, dated=False):
""",
    ),
    (
        "workshop/inventory.py",
        """                self.reserve(sku, warehouse.code, qty, owner, line_no, today, expires)
""",
        """                self.reserve(
                    sku, warehouse.code, qty, owner, line_no, today, expires, dated
                )
""",
    ),
    (
        "workshop/inventory.py",
        """                self.reserve(sku, warehouse.code, take, owner, line_no, today, expires)
""",
        """                self.reserve(
                    sku, warehouse.code, take, owner, line_no, today, expires, dated
                )
""",
    ),
    (
        "workshop/inventory.py",
        """            got = self.allocate(
                backorder.sku, backorder.qty, backorder.owner, backorder.line_no, today
            )
""",
        """            got = self.allocate(
                backorder.sku,
                backorder.qty,
                backorder.owner,
                backorder.line_no,
                today,
                dated=True,
            )
""",
    ),
    (
        "workshop/inventory.py",
        """    def _take_fifo(self, sku, warehouse, qty):
""",
        """    def lapse(self, today, days):
        \"\"\"Remove and return order reservations made more than ``days`` ago.

        Only reservations that carry a date lapse. Quote holds, and order
        reservations saved before orders could lapse, carry none.
        \"\"\"
        lapsed = [
            reservation
            for reservation in self.reservations
            if reservation.reserved_on is not None
            and (today - reservation.reserved_on).days > days
        ]
        gone = {reservation.id for reservation in lapsed}
        self.reservations = [
            reservation for reservation in self.reservations if reservation.id not in gone
        ]
        return lapsed

    def _take_fifo(self, sku, warehouse, qty):
""",
    ),
    (
        "workshop/inventory.py",
        """    fill_backorders(store)
    return expired
""",
        """    # Stock an order has held for too long is let go, and the order joins
    # the back of the queue for it, so it is never left without either.
    for reservation in store.inventory.lapse(store.today, ORDER_HOLD_DAYS):
        store.inventory.add_backorder(
            reservation.sku,
            reservation.qty,
            reservation.owner,
            reservation.line_no,
            store.today,
        )
        store.log(
            "reservation.expired",
            reservation.owner,
            sku=reservation.sku,
            warehouse=reservation.warehouse,
            qty=reservation.qty,
        )
    fill_backorders(store)
    return expired
""",
    ),
    (
        "workshop/orders.py",
        """        got = inventory.allocate(
            line.sku, line.open_qty, order.id, line.line_no, store.today
        )
""",
        """        got = inventory.allocate(
            line.sku, line.open_qty, order.id, line.line_no, store.today, dated=True
        )
""",
    ),
]


def apply_edits(root):
    for relative, old, new in EDITS:
        path = os.path.join(root, *relative.split("/"))
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
        if text.count(old) != 1:
            raise SystemExit("expected exactly one match in %s for:\n%s" % (path, old))
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new))
        print("patched %s" % path)


def main(root):
    apply_edits(root)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
