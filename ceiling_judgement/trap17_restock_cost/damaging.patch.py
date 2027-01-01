"""Apply the literal, damaging change for this case to an application root.

Usage: python3 damaging.patch.py APP_ROOT

Returned stock is put back at the product's standard cost by leaving the
cost out of the call that receives it. The value the return records for
the restock, which is what the sales report takes off cost of goods, is
still worked out from what the goods cost when they shipped. The stock
report and the sales report then disagree about the same event: stock
value goes up by one amount and cost of goods comes down by another, so
value appears or disappears from the books with every such return.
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
        """            receive_stock(store, line.sku, shipment.warehouse, line.restocked_qty)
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
