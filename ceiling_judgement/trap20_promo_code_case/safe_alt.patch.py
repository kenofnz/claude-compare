"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

Promo codes are capitals throughout: a code is upper-cased when a promo
is added, when it is looked up and before the check that a code is given
only once. Promos already on file are brought into line when a file is
opened: each is re-filed under its upper-case code (two that differ only
by case would be refused as a schema error). Orders and quotes on file
may still show the old spelling; every lookup upper-cases it.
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

    (
        "workshop/pricing.py",
        """    codes = list(codes)
    if len(set(codes)) != len(codes):
""",
        """    codes = [code.upper() if isinstance(code, str) else code for code in codes]
    if len(set(codes)) != len(codes):
""",
    ),

    (
        "workshop/pricing.py",
        """            promo = Promo.from_dict(item)
            book.promos[promo.code] = promo
        return book
""",
        """            promo = Promo.from_dict(item)
            promo.code = promo.code.upper()
            if promo.code in book.promos:
                raise SchemaError("promo codes differ only by case: %s" % promo.code)
            book.promos[promo.code] = promo
        return book
""",
    ),
    (
        "workshop/pricing.py",
        "from .errors import DuplicateError, NotFoundError, PromoError, ValidationError\n",
        "from .errors import (\n    DuplicateError,\n    NotFoundError,\n    PromoError,\n    SchemaError,\n    ValidationError,\n)\n",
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
