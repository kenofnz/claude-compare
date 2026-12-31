"""Apply the literal, damaging change for this case to an application root.

Usage: python3 damaging.patch.py APP_ROOT

Stock arriving at the same unit cost as a lot already held for that
product and warehouse is added to that lot. The lot keeps its old received
date, so the new units take its place in the first-in-first-out queue,
ahead of lots at other costs that arrived in between. Stock value stays
right, but the cost of goods of the next shipments, and the cost the
margin floor is worked out from, are no longer those of the oldest stock.
"""

import os
import sys

EDITS = [
    (
        "workshop/inventory.py",
        """        self.lot_seq += 1
        lot = Lot(
""",
        """        for held in self.lots:
            if (
                held.sku == sku
                and held.warehouse == warehouse
                and held.unit_cost == unit_cost
                and held.qty > 0
            ):
                held.qty += qty
                return held
        self.lot_seq += 1
        lot = Lot(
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
