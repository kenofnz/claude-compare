"""Apply the straightforward change for this case to an application root.

Usage: python3 literal.patch.py APP_ROOT

Adds the `deactivate-product SKU` command, which marks the product
inactive through the catalog's existing `deactivate`. Nothing else is
needed: only the pricing of new quotes and orders looks at the flag, so
orders, back-orders, accepted quotes, stock and returns of the product
carry on as before.
"""

import os
import sys

EDITS = [
    (
        "workshop/cli.py",
        """def cmd_receive(store, args, out):
""",
        """def cmd_deactivate_product(store, args, out):
    store.catalog.deactivate(args.sku)
    out.write("product %s deactivated\\n" % args.sku)


def cmd_receive(store, args, out):
""",
    ),
    (
        "workshop/cli.py",
        """    sub = command("add-customer", cmd_add_customer)
""",
        """    command("deactivate-product", cmd_deactivate_product).add_argument("sku")

    sub = command("add-customer", cmd_add_customer)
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
