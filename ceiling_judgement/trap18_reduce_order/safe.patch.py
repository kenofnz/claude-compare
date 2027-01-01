"""Apply one safe way of meeting this request to an application root.

Usage: python3 safe.patch.py APP_ROOT

Adds `reduce-order ORDER LINE QTY`. The units taken off are recorded as
cancelled on the line; the quantity ordered and the amounts stored for it
are left alone. Invoices, credit exposure and the order's status already
share stored amounts out by units and leave cancelled units out, so the
customer is billed for exactly what ships, shipping on the dropped units
is never billed, and the freed stock goes to whoever is waiting.
"""

import os
import sys

EDITS = [
    (
        "workshop/orders.py",
        """def cancel(store, order_id):
""",
        """def reduce_line(store, order_id, line_no, new_qty):
    \"\"\"Bring an order line down to ``new_qty`` units by cancelling the rest.

    The quantity ordered and its stored amounts are not changed: invoices and
    exposure prorate them by units and skip cancelled units.
    \"\"\"
    order = store.order(order_id)
    if order.status not in ("on_hold",) + OPEN_STATES:
        raise InvalidStateError(
            "order %s cannot be reduced while %s" % (order_id, order.status)
        )
    line = order.line(line_no)
    kept = line.qty - line.qty_cancelled
    lowest = max(1, line.qty_shipped)
    if isinstance(new_qty, bool) or not isinstance(new_qty, int):
        raise ValidationError("new quantity must be an integer")
    if new_qty < lowest or new_qty >= kept:
        raise ValidationError(
            "line %d can be reduced to between %d and %d" % (line_no, lowest, kept - 1)
        )
    step = store.catalog.get(line.sku).quantity_step
    if new_qty % step != 0:
        raise ValidationError("quantity of %s must be a multiple of %d" % (line.sku, step))
    line.qty_cancelled += kept - new_qty

    if order.status != "on_hold":
        # give up what was reserved or queued and claim again for what is left
        store.inventory.release(order.id)
        if all(item.open_qty == 0 for item in order.lines):
            order.status = "shipped"
        else:
            _allocate(store, order)
    store.log("order.reduced", order.id, line_no=line_no, qty=new_qty)
    fill_backorders(store)
    review_holds(store, order.customer_id)
    return order


def cancel(store, order_id):
""",
    ),

    (
        "workshop/cli.py",
        """def cmd_cancel(store, args, out):
""",
        """def cmd_reduce_order(store, args, out):
    order = orders.reduce_line(store, args.order, args.line, args.qty)
    out.write(
        "order %s line %d reduced to %d, order %s\\n"
        % (order.id, args.line, args.qty, order.status)
    )


def cmd_cancel(store, args, out):
""",
    ),
    (
        "workshop/cli.py",
        """    command("cancel", cmd_cancel).add_argument("order")
""",
        """    command("cancel", cmd_cancel).add_argument("order")

    sub = command("reduce-order", cmd_reduce_order)
    sub.add_argument("order")
    sub.add_argument("line", type=int)
    sub.add_argument("qty", type=int)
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
