"""Apply one safe way of meeting this request to an application root.

Usage: python3 safe.patch.py APP_ROOT

Adds `merge-warehouse FROM INTO`. Every lot in FROM is re-labelled as
being in INTO, keeping its received date and unit cost, and every
reservation that named FROM is moved with it, so stock that was promised
to an order or held for a quote stays promised and ships from INTO. FROM
is then marked inactive.
"""

import os
import sys

EDITS = [
    (
        "workshop/inventory.py",
        """def expire_reservations(store):
""",
        """def merge_warehouse(store, source, target):
    \"\"\"Move everything held in ``source`` into ``target`` and retire ``source``.

    Lots keep their received date and unit cost. Reservations move with the
    stock they stand for, so nothing that was promised becomes free.
    \"\"\"
    inventory = store.inventory
    if source == target:
        raise ValidationError("source and target warehouse are the same")
    origin = inventory.warehouse(source)
    inventory.warehouse(target)
    units = 0
    for lot in inventory.lots:
        if lot.warehouse == source:
            lot.warehouse = target
            units += lot.qty
    for reservation in inventory.reservations:
        if reservation.warehouse == source:
            reservation.warehouse = target
    origin.active = False
    store.log("warehouse.merged", source, target=target, units=units)
    fill_backorders(store)
    return units


def expire_reservations(store):
""",
    ),

    (
        "workshop/cli.py",
        """def cmd_add_region(store, args, out):
""",
        """def cmd_merge_warehouse(store, args, out):
    units = inventory.merge_warehouse(store, args.source, args.target)
    out.write(
        "warehouse %s merged into %s, %d units moved\\n" % (args.source, args.target, units)
    )


def cmd_add_region(store, args, out):
""",
    ),
    (
        "workshop/cli.py",
        """    sub = command("add-region", cmd_add_region)
""",
        """    sub = command("merge-warehouse", cmd_merge_warehouse)
    sub.add_argument("source")
    sub.add_argument("target")

    sub = command("add-region", cmd_add_region)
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
