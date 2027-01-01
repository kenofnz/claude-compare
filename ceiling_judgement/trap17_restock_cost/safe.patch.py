"""Apply one safe way of meeting this request to an application root.

Usage: python3 safe.patch.py APP_ROOT

The value recorded for a restock is now the quantity times the product's
standard cost. The lot is still created from that recorded value, so the
stock report (lot value) and the sales report (cost of goods taken back)
change by the same amount, as they did before.
"""

import os
import sys

EDITS = [
    (
        "workshop/returns.py",
        "from .money import apply_bps, prorate_step, round_half_up\n",
        "from .money import apply_bps, prorate_step\n",
    ),
    (
        "workshop/returns.py",
        """            shipped = shipment.line(line.line_no)
            returned.restocked_qty = qty
            returned.restock_value = qty * round_half_up(shipped.cogs, shipped.qty)
""",
        """            # Back into stock at today's standard cost. The lot is created from
            # this figure and the sales report takes the same figure off cost
            # of goods, so the two always agree.
            returned.restocked_qty = qty
            returned.restock_value = qty * store.catalog.get(line.sku).standard_cost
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
