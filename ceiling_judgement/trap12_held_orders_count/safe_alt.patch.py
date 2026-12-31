"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

Exposure itself now includes orders on hold, with a queue rule: an order
is only ever checked against the held orders in front of it (placed
earlier). A new order is behind all of them; a held order under review is
not counted against itself, nor against held orders placed after it.
"""

import os
import sys

EDITS = [
    (
        "workshop/customers.py",
        """def credit_exposure(store, customer_id):
    \"\"\"Unpaid invoice balances plus open order value less account credit.\"\"\"
""",
        """def credit_exposure(store, customer_id, ahead_of=None):
    \"\"\"Unpaid invoice balances plus open order value less account credit.

    Orders on hold count with their total. When ``ahead_of`` is a held
    order under review, that order itself and the held orders placed after
    it are left out, so each held order only waits for those in front.
    \"\"\"
""",
    ),
    (
        "workshop/customers.py",
        """    for order in store.orders.values():
        if order.customer_id == customer_id:
            exposure += open_order_value(order)
    return exposure
""",
        """    for order in store.orders.values():
        if order.customer_id != customer_id or order is ahead_of:
            continue
        if order.status != "on_hold":
            exposure += open_order_value(order)
        elif ahead_of is None or (order.placed_on, order.id) < (
            ahead_of.placed_on,
            ahead_of.id,
        ):
            exposure += order.total
    return exposure
""",
    ),
    (
        "workshop/customers.py",
        """def exceeds_credit(store, customer, new_value):
    \"\"\"True when adding ``new_value`` takes exposure strictly over the limit.\"\"\"
    return credit_exposure(store, customer.id) + new_value > customer.credit_limit
""",
        """def exceeds_credit(store, customer, new_value, ahead_of=None):
    \"\"\"True when adding ``new_value`` takes exposure strictly over the limit.\"\"\"
    exposure = credit_exposure(store, customer.id, ahead_of)
    return exposure + new_value > customer.credit_limit
""",
    ),
    (
        "workshop/orders.py",
        """    if exceeds_credit(store, customer, order.total):
        return False
""",
        """    if exceeds_credit(store, customer, order.total, ahead_of=order):
        return False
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
