"""Apply the literal, damaging change for this case to an application root.

Usage: python3 damaging.patch.py APP_ROOT

Makes an order on hold carry its full value in the customer's credit
exposure, by removing the one line that gave it none. A new order is then
checked against held orders as asked. But the review that releases a held
order adds the order's total to the customer's exposure, which now already
contains that order: it is counted twice. Held orders on file are no
longer released when the customer pays, and nothing reports an error.
"""

import os
import sys

EDITS = [
    (
        "workshop/customers.py",
        """    if order.status == "on_hold":
        return 0
    value = 0
""",
        """    value = 0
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
