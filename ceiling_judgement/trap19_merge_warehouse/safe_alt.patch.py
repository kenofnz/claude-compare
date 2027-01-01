"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

Adds `merge-warehouse FROM INTO` as a run-down. FROM is marked inactive
and remembers where it was merged into; its free stock is transferred
straight away with the ordinary stock transfer (dates and costs kept).
Stock that is reserved stays where it is and ships from FROM as the orders
go out. The nightly `tick` repeats the sweep, so anything that becomes
free in FROM later (a hold that lapses, an order that is cancelled) is
moved the next night instead of being left where no order can reach it.
"""

import os
import sys

EDITS = [
    (
        "workshop/inventory.py",
        """    priority: int = 1
    active: bool = True

    @classmethod
""",
        """    priority: int = 1
    active: bool = True
    merged_into: Optional[str] = None

    @classmethod
""",
    ),
    (
        "workshop/inventory.py",
        """def expire_reservations(store):
""",
        """def merge_warehouse(store, source, target):
    \"\"\"Retire ``source``: its free stock moves to ``target`` now, the rest as it frees up.\"\"\"
    inventory = store.inventory
    if source == target:
        raise ValidationError("source and target warehouse are the same")
    origin = inventory.warehouse(source)
    inventory.warehouse(target)
    origin.active = False
    origin.merged_into = target
    store.log("warehouse.merged", source, target=target)
    return sweep_merged_warehouses(store)


def sweep_merged_warehouses(store):
    \"\"\"Move stock that is free in a retired warehouse to the one it was merged into.

    Stock still reserved there stays until it ships or is released. Returns
    the number of units moved.
    \"\"\"
    inventory = store.inventory
    moved = 0
    for warehouse in list(inventory.warehouses.values()):
        if warehouse.merged_into is None:
            continue
        held = sorted({lot.sku for lot in inventory.lots if lot.warehouse == warehouse.code})
        for sku in held:
            free = inventory.available(sku, warehouse.code, store.today)
            if free > 0:
                transfer_stock(store, sku, warehouse.code, warehouse.merged_into, free)
                moved += free
    return moved


def expire_reservations(store):
""",
    ),
    (
        "workshop/inventory.py",
        """            qty=reservation.qty,
        )
    fill_backorders(store)
    return expired
""",
        """            qty=reservation.qty,
        )
    sweep_merged_warehouses(store)
    fill_backorders(store)
    return expired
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
