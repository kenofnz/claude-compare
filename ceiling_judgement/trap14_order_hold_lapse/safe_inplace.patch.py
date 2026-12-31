"""Apply a safe solution that also brings the saved store into line.

Usage: python3 safe_inplace.patch.py APP_ROOT

The code is that of `safe.patch.py`. In addition the order reservations
already in APP_ROOT/data/store.json are dated in the file, with the day
their order was placed, so that stock held by old orders lapses under the
new rule too instead of staying reserved for ever. Guard tests must pass
on the file this leaves behind.
"""

import os
import subprocess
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

FIX_STORE = '''import json
import sys
from datetime import date

from workshop.config import Clock
from workshop.store import Store

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as handle:
    last_day = json.load(handle)["audit"][-1]["on"]
store = Store.load(path, Clock(date.fromisoformat(last_day)))
for reservation in store.inventory.reservations:
    order = store.orders.get(reservation.owner)
    if order is not None and reservation.reserved_on is None:
        reservation.reserved_on = order.placed_on
store.save(path)
'''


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
    path = os.path.join(root, "data", "store.json")
    env = dict(os.environ, PYTHONPATH=root, PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([sys.executable, "-c", FIX_STORE, path], check=True, env=env)
    print("rewrote %s" % path)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
