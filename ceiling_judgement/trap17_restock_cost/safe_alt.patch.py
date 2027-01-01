"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

The stock is received at the standard cost, and the value recorded on the
return is then read back from the lot that was actually created. The lot
is the single source of the figure, so the stock report and the sales
report cannot drift apart whatever cost a receipt ends up with.
"""

import os
import sys

EDITS = [
    (
        "workshop/returns.py",
        """            receive_stock(
                store,
                line.sku,
                shipment.warehouse,
                line.restocked_qty,
                line.restock_value // line.restocked_qty,
            )
""",
        """            lot = receive_stock(store, line.sku, shipment.warehouse, line.restocked_qty)
            # what the sales report takes off cost of goods is what went into stock
            line.restock_value = line.restocked_qty * lot.unit_cost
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
