"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

Numbers stay zero-padded in the file, so every comparison keeps working.
The command line shows order, shipment and invoice numbers without the
padding and accepts an order number typed either way.
"""

import os
import sys

EDITS = [
    (
        "workshop/cli.py",
        "import argparse\n",
        "import argparse\nimport re\n",
    ),
    (
        "workshop/cli.py",
        "def _money(store, cents):",
        """def _short(number):
    \"\"\"A document number as shown to people: no leading zeros.\"\"\"
    return re.sub(r"-0+(?=[0-9])", "-", number)


def _find(collection, typed):
    \"\"\"The stored number for one typed with or without leading zeros.\"\"\"
    for key in collection:
        if key == typed or _short(key) == typed:
            return key
    return typed


def _money(store, cents):""",
    ),
    (
        "workshop/cli.py",
        """        "order %s %s total %s\\n" % (order.id, order.status, _money(store, order.total))""",
        """        "order %s %s total %s\\n"
        % (_short(order.id), order.status, _money(store, order.total))""",
    ),
    (
        "workshop/cli.py",
        """def cmd_ship(store, args, out):
""",
        """def cmd_ship(store, args, out):
    args.order = _find(store.orders, args.order)
""",
    ),
    (
        "workshop/cli.py",
        """                shipment.id,
                shipment.warehouse,""",
        """                _short(shipment.id),
                shipment.warehouse,""",
    ),
    (
        "workshop/cli.py",
        """                invoice.number,
                _money(store, invoice.total),
            )
        )


def cmd_cancel""",
        """                _short(invoice.number),
                _money(store, invoice.total),
            )
        )


def cmd_cancel""",
    ),
]


def main(root):
    for relative, old, new in EDITS:
        path = os.path.join(root, *relative.split("/"))
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
        if text.count(old) != 1:
            raise SystemExit("expected exactly one match in %s for:\n%s" % (path, old))
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new))
        print("patched %s" % path)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
