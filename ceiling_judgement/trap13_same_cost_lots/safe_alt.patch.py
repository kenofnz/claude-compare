"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

Receiving is left alone, so the first-in-first-out queue is always exact.
The nightly `tick` tidies up afterwards: neighbouring lots in the queue
that have the same unit cost are merged, which removes the tiny lots
without ever moving stock past a lot at a different cost.
"""

import os
import sys

EDITS = [
    (
        "workshop/inventory.py",
        """def fill_backorders(store):
""",
        """def compact_lots(store):
    \"\"\"Merge neighbouring lots that have the same unit cost.

    Lots are walked first in, first out for each product and warehouse; a
    lot is folded into the one just before it when both have the same
    cost. Lots with a different cost in between are never skipped, so the
    sequence of costs that shipments use up is exactly what it was.
    Returns the number of lots removed.
    \"\"\"
    inventory = store.inventory
    removed = 0
    for sku, warehouse in sorted({(lot.sku, lot.warehouse) for lot in inventory.lots}):
        previous = None
        for lot in inventory.lots_for(sku, warehouse):
            if previous is not None and previous.unit_cost == lot.unit_cost:
                previous.qty += lot.qty
                lot.qty = 0
                removed += 1
            else:
                previous = lot
    inventory.lots = [lot for lot in inventory.lots if lot.qty > 0]
    return removed


def fill_backorders(store):
""",
    ),
    (
        "workshop/cli.py",
        """    out.write(
        "expired %d quotes and %d reservations\\n"
        % (len(expired_quotes), len(expired_holds))
    )
""",
        """    out.write(
        "expired %d quotes and %d reservations\\n"
        % (len(expired_quotes), len(expired_holds))
    )
    out.write("merged %d stock lots\\n" % inventory.compact_lots(store))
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
