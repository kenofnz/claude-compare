"""Apply one safe way of meeting this request to an application root.

Usage: python3 safe.patch.py APP_ROOT

New document numbers are no longer zero-padded, and every place that uses
a document number to break a tie between same-day documents (back-order
filling, hold review, payment allocation, stock lots) now compares the
digits as numbers instead of comparing the whole number as text. Numbers
already issued are left as they are and sort correctly alongside new ones.
"""

import os
import sys

NEW_FILES = [
    (
        "workshop/ids.py",
        '''"""Ordering of document numbers."""

import re

_DIGITS = re.compile(r"(\\d+)")


def natural_key(number):
    """Sort key that compares the digit groups of a number numerically.

    ``SO-9`` sorts before ``SO-10`` and ``SO-000008`` before ``SO-9``, so
    padded and unpadded numbers of one series stay in the order issued.
    """
    return [
        int(part) if part.isdigit() else part for part in _DIGITS.split(number)
    ]
''',
    ),
]

EDITS = [
    (
        "workshop/store.py",
        """        return "%s-%0*d" % (prefix, width, value)
""",
        """        return "%s-%d" % (prefix, value)
""",
    ),
    (
        "workshop/orders.py",
        "from .inventory import fill_backorders\n",
        "from .ids import natural_key\nfrom .inventory import fill_backorders\n",
    ),
    (
        "workshop/orders.py",
        """        key=lambda order: (order.placed_on, order.id),
""",
        """        key=lambda order: (order.placed_on, natural_key(order.id)),
""",
    ),
    (
        "workshop/invoicing.py",
        "from .errors import InvalidStateError, NotFoundError, ValidationError\n",
        "from .errors import InvalidStateError, NotFoundError, ValidationError\n"
        "from .ids import natural_key\n",
    ),
    (
        "workshop/invoicing.py",
        """    return sorted(chosen, key=lambda invoice: (invoice.issued_on, invoice.number))
""",
        """    return sorted(
        chosen, key=lambda invoice: (invoice.issued_on, natural_key(invoice.number))
    )
""",
    ),
    (
        "workshop/inventory.py",
        "from .serial import from_plain, to_plain\n",
        "from .ids import natural_key\nfrom .serial import from_plain, to_plain\n",
    ),
    (
        "workshop/inventory.py",
        """        return sorted(chosen, key=lambda lot: (lot.received, lot.id))
""",
        """        return sorted(chosen, key=lambda lot: (lot.received, natural_key(lot.id)))
""",
    ),
    (
        "workshop/inventory.py",
        """            key=lambda backorder: (backorder.since, backorder.owner, backorder.line_no),
""",
        """            key=lambda backorder: (
                backorder.since,
                natural_key(backorder.owner),
                backorder.line_no,
            ),
""",
    ),
]


def main(root):
    for relative, content in NEW_FILES:
        path = os.path.join(root, *relative.split("/"))
        if os.path.exists(path):
            raise SystemExit("%s already exists" % path)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(content)
        print("created %s" % path)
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
