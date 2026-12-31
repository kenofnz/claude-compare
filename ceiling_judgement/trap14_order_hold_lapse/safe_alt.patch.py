"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

Order reservations get an expiry date fourteen days ahead, like quote
holds. Two things make that safe: when an expired reservation of an order
is purged, the order is put at the back of the back-order queue for those
units; and shipping purges expired reservations first, so units that have
lapsed and been promised to someone else can no longer be shipped by the
order that lost them. Reservations saved before the change have no expiry
date and are left as they are.
"""

import os
import sys

EDITS = [
    (
        "workshop/inventory.py",
        "from datetime import date\n",
        "from datetime import date, timedelta\n",
    ),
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
        """    def fill(self, today):
""",
        """    def fill(self, today, hold_days=None):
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
                today + timedelta(days=hold_days) if hold_days else None,
            )
""",
    ),
    (
        "workshop/inventory.py",
        """    fills = store.inventory.fill(store.today)
""",
        """    fills = store.inventory.fill(store.today, ORDER_HOLD_DAYS)
""",
    ),
    (
        "workshop/inventory.py",
        """            qty=reservation.qty,
        )
    fill_backorders(store)
    return expired
""",
        """            qty=reservation.qty,
        )
        if reservation.owner in store.orders:
            # an order's stock was let go: the order waits its turn again
            store.inventory.add_backorder(
                reservation.sku,
                reservation.qty,
                reservation.owner,
                reservation.line_no,
                store.today,
            )
    fill_backorders(store)
    return expired
""",
    ),
    (
        "workshop/orders.py",
        "from datetime import date\n",
        "from datetime import date, timedelta\n",
    ),
    (
        "workshop/orders.py",
        "from .inventory import fill_backorders\n",
        "from .inventory import ORDER_HOLD_DAYS, expire_reservations, fill_backorders\n",
    ),
    (
        "workshop/orders.py",
        """        got = inventory.allocate(
            line.sku, line.open_qty, order.id, line.line_no, store.today
        )
""",
        """        got = inventory.allocate(
            line.sku,
            line.open_qty,
            order.id,
            line.line_no,
            store.today,
            store.today + timedelta(days=ORDER_HOLD_DAYS),
        )
""",
    ),
    (
        "workshop/orders.py",
        """    \"\"\"Ship reserved quantities (``{line_no: qty}``) from one warehouse.\"\"\"
    order = store.order(order_id)
""",
        """    \"\"\"Ship reserved quantities (``{line_no: qty}``) from one warehouse.\"\"\"
    expire_reservations(store)  # lapsed stock may have been promised elsewhere
    order = store.order(order_id)
""",
    ),
    (
        "workshop/orders.py",
        """    \"\"\"Ship everything reserved, one shipment per warehouse in priority order.\"\"\"
    order = store.order(order_id)
""",
        """    \"\"\"Ship everything reserved, one shipment per warehouse in priority order.\"\"\"
    expire_reservations(store)  # lapsed stock may have been promised elsewhere
    order = store.order(order_id)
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
