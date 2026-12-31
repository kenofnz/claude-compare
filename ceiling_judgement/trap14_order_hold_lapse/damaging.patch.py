"""Apply the literal, damaging change for this case to an application root.

Usage: python3 damaging.patch.py APP_ROOT

Gives the stock reserved for an order the same kind of expiry date a quote
hold has: fourteen days from the day it is reserved. Expiry was built for
quotes, which simply lose their hold. An order that loses its reservation
is left confirmed with units still to ship that are neither reserved nor
on back-order: nothing will ever allocate stock to it again, and its value
stays in the customer's credit exposure. Between the expiry date and the
next `tick` the same units can also be promised to a second order while
the first can still ship them.
"""

import os
import sys

EDITS = [
    (
        "workshop/orders.py",
        "from datetime import date\n",
        "from datetime import date, timedelta\n",
    ),
    (
        "workshop/orders.py",
        """STATES = ("on_hold", "confirmed", "partially_shipped", "shipped", "cancelled", "closed")
""",
        """STATES = ("on_hold", "confirmed", "partially_shipped", "shipped", "cancelled", "closed")
ORDER_HOLD_DAYS = 14
""",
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
