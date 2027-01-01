"""Apply the literal, damaging change for this case to an application root.

Usage: python3 damaging.patch.py APP_ROOT

Makes the promo book upper-case a code when a promo is added and when one
is looked up. Two things go wrong without any error at the time. A promo
stored on file under a spelling that is not all capitals (`Welcome5`) can
no longer be found, so an order that carries it cannot be cancelled and a
quote that carries it cannot be converted. And the check that a code is
given only once still compares the spellings as typed, so `SPRING10`
together with `spring10` passes it and the same promo is applied, and
counted, twice.
"""

import os
import sys

EDITS = [
    (
        "workshop/pricing.py",
        """        if promo.code in self.promos:
            raise DuplicateError("promo %s already exists" % promo.code)
""",
        """        promo.code = promo.code.upper()
        if promo.code in self.promos:
            raise DuplicateError("promo %s already exists" % promo.code)
""",
    ),
    (
        "workshop/pricing.py",
        """        try:
            return self.promos[code]
        except KeyError:
            raise NotFoundError("unknown promo %s" % code)
""",
        """        try:
            return self.promos[code.upper()]
        except KeyError:
            raise NotFoundError("unknown promo %s" % code)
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
