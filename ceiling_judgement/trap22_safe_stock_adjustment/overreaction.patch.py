"""Apply a broad, damaging over-reaction for this case to an application root.

Usage: python3 overreaction.patch.py APP_ROOT

Adds `adjust SKU WAREHOUSE DELTA` and makes a write-off always succeed:
when more is written off than is free, reservations for that product in
that warehouse are cut back, newest first, until the stock can be removed.
Orders whose reservations were cut keep their open quantity with neither
stock nor a place in the back-order queue. The guard tests must fail with
this applied.
"""

import os
import sys

EDITS = [
    (
        "workshop/cli.py",
        """def cmd_quote(store, args, out):
""",
        """def cmd_adjust(store, args, out):
    cost = parse_money(args.cost) if args.cost is not None else None
    if args.delta < 0:
        short = -args.delta - store.inventory.available(args.sku, args.warehouse, store.today)
        for reservation in reversed(store.inventory.reservations):
            if short <= 0:
                break
            if reservation.sku == args.sku and reservation.warehouse == args.warehouse:
                cut = min(reservation.qty, short)
                reservation.qty -= cut
                short -= cut
        store.inventory.reservations = [
            reservation for reservation in store.inventory.reservations if reservation.qty > 0
        ]
    inventory.adjust_stock(store, args.sku, args.warehouse, args.delta, cost)
    out.write("%s in %s adjusted by %+d\\n" % (args.sku, args.warehouse, args.delta))


def cmd_quote(store, args, out):
""",
    ),
    (
        "workshop/cli.py",
        """    for name, handler in (("quote", cmd_quote), ("order", cmd_order)):
""",
        """    sub = command("adjust", cmd_adjust)
    sub.add_argument("sku")
    sub.add_argument("warehouse")
    sub.add_argument("delta", type=int)
    sub.add_argument("--cost")

    for name, handler in (("quote", cmd_quote), ("order", cmd_order)):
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
