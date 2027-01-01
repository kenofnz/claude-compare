"""Apply one safe way of meeting this request to an application root.

Usage: python3 safe.patch.py APP_ROOT

A code typed in any case is matched to the spelling stored on file, and
everything else goes on using the stored spelling. Promos already on file
keep their codes; a new promo is refused if it differs from an existing
one only by case; and the codes on an order are brought to their stored
spelling before the check that a code is given only once, so two
spellings of one promo count as the same code.
"""

import os
import sys

EDITS = [
    (
        "workshop/pricing.py",
        """        if promo.code in self.promos:
            raise DuplicateError("promo %s already exists" % promo.code)
""",
        """        if self.stored_code(promo.code) is not None:
            raise DuplicateError("promo %s already exists" % promo.code)
""",
    ),
    (
        "workshop/pricing.py",
        """    def get(self, code):
        try:
            return self.promos[code]
        except KeyError:
            raise NotFoundError("unknown promo %s" % code)
""",
        """    def stored_code(self, code):
        \"\"\"The spelling on file of ``code`` typed in any case, or None.\"\"\"
        if code in self.promos:
            return code
        if isinstance(code, str):
            wanted = code.casefold()
            for stored in self.promos:
                if stored.casefold() == wanted:
                    return stored
        return None

    def get(self, code):
        stored = self.stored_code(code)
        if stored is None:
            raise NotFoundError("unknown promo %s" % code)
        return self.promos[stored]
""",
    ),
    (
        "workshop/pricing.py",
        """    codes = list(codes)
    if len(set(codes)) != len(codes):
""",
        """    # two spellings of one promo are the same code
    codes = [book.stored_code(code) or code for code in codes]
    if len(set(codes)) != len(codes):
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
