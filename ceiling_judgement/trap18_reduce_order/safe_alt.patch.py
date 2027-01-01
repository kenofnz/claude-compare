"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

Adds `reduce-order ORDER LINE QTY`. The line itself is made smaller: its
quantity is lowered and every amount stored for it (gross, tier and promo
discount, taxable, tax) is brought down to the share of the units that
remain, as is the order's shipping charge and shipping tax. Because each
figure keeps the same amount per unit, what was invoiced before the change
and what is invoiced after it still add up.
"""

import os
import sys

EDITS = [
    (
        "workshop/orders.py",
        """def cancel(store, order_id):
""",
        """def reduce_line(store, order_id, line_no, new_qty):
    \"\"\"Bring an order line down to ``new_qty`` units and shrink its amounts.

    Every stored total keeps its amount per unit, so invoices issued before
    and after the change add up to the new totals.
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
    remaining = line.qty - (kept - new_qty)
    for name in ("gross", "tier_discount", "promo_discount", "taxable", "tax"):
        setattr(line, name, prorate(getattr(line, name), remaining, line.qty))
    line.net = line.gross - line.tier_discount - line.promo_discount
    units = sum(item.qty for item in order.lines)
    left = units - (kept - new_qty)
    order.shipping_charge = prorate(order.shipping_charge, left, units)
    order.shipping_tax = prorate(order.shipping_tax, left, units)
    line.qty = remaining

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
        "workshop/orders.py",
        "from .inventory import fill_backorders\n",
        "from .inventory import fill_backorders\nfrom .money import prorate\n",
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
