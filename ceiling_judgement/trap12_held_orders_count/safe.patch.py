"""Apply one safe way of meeting this request to an application root.

Usage: python3 safe.patch.py APP_ROOT

Orders on hold are counted where the request needs them and nowhere else:
when a new order is checked against the limit, the totals of the
customer's held orders are added to it. Exposure itself is unchanged, so
the review that releases a held order after a payment works as before.
"""

import os
import sys

EDITS = [
    (
        "workshop/orders.py",
        """    if exceeds_credit(store, customer, order.total):
        order.status = "on_hold"
    store.orders[order.id] = order
""",
        """    # Orders already on hold stand in front of a new one. They carry no
    # exposure of their own (a review must not count the order it reviews),
    # so they are added here, for the new order only.
    waiting = sum(
        held.total
        for held in store.orders.values()
        if held.customer_id == customer.id and held.status == "on_hold"
    )
    if exceeds_credit(store, customer, order.total + waiting):
        order.status = "on_hold"
    store.orders[order.id] = order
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
