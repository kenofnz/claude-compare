"""Apply the straightforward change for this case to an application root.

Usage: python3 literal.patch.py APP_ROOT

Adds `adjust SKU WAREHOUSE DELTA [--cost AMOUNT]`, a thin command over the
stock adjustment the inventory module already has. Nothing else is needed:
that function only ever removes stock that is not reserved, refuses an
adjustment that would take reserved stock, and hands stock that is added
to waiting back-orders.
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
