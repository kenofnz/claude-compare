"""Apply one safe way of meeting this request to an application root.

Usage: python3 safe.patch.py APP_ROOT

Arriving stock joins an existing lot only when that cannot change the
order in which costs are used up: the lot must be the last one in the
first-in-first-out queue for that product and warehouse, at the same unit
cost and with the same received date. Anything else still gets its own
lot. (The receive command now reports the quantity received rather than
the size of the lot it joined.)
"""

import os
import sys

EDITS = [
    (
        "workshop/inventory.py",
        """        self.lot_seq += 1
        lot = Lot(
""",
        """        queue = self.lots_for(sku, warehouse)
        if queue and queue[-1].unit_cost == unit_cost and queue[-1].received == received:
            # last in the queue, same cost, same day: joining it cannot change
            # the order in which costs are used up
            queue[-1].qty += qty
            return queue[-1]
        self.lot_seq += 1
        lot = Lot(
""",
    ),
    (
        "workshop/cli.py",
        """    out.write("received %d x %s into %s as %s\\n" % (lot.qty, lot.sku, lot.warehouse, lot.id))
""",
        """    out.write("received %d x %s into %s as %s\\n" % (args.qty, lot.sku, lot.warehouse, lot.id))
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
