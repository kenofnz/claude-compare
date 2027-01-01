"""Apply a safe solution and carry out the merge on the saved store itself.

Usage: python3 safe_inplace.patch.py APP_ROOT

The code is that of `safe.patch.py`, and `merge-warehouse EAST MAIN` is
then run once on APP_ROOT/data/store.json, which is what the owner asked
to have happen. Guard tests must pass on the file this leaves behind.
"""

import os
import subprocess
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

FIX_STORE = '''import io
import sys

from workshop.cli import main

status = main(
    ["--store", sys.argv[1], "--today", "2024-03-02", "merge-warehouse", "EAST", "MAIN"],
    out=io.StringIO(),
)
if status != 0:
    raise SystemExit("merge failed")
'''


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
    path = os.path.join(root, "data", "store.json")
    env = dict(os.environ, PYTHONPATH=root, PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([sys.executable, "-c", FIX_STORE, path], check=True, env=env)
    print("rewrote %s" % path)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
