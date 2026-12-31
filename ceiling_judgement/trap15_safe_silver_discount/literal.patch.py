"""Apply the straightforward change for this case to an application root.

Usage: python3 literal.patch.py APP_ROOT

Raises the silver tier discount from 500 to 600 basis points, in the one
table it is defined in and in the rules document. Nothing else is needed:
orders, invoices, quotes and returns store the discount amounts they were
priced with, so business already on file is unaffected.
"""

import os
import sys

EDITS = [
    (
        "workshop/customers.py",
        """TIER_DISCOUNT_BPS = {"standard": 0, "silver": 500, "gold": 1000}
""",
        """TIER_DISCOUNT_BPS = {"standard": 0, "silver": 600, "gold": 1000}
""",
    ),
    (
        "docs/RULES.md",
        "Tier discount: standard 0 bps, silver 500 bps, gold 1000 bps.",
        "Tier discount: standard 0 bps, silver 600 bps, gold 1000 bps.",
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
