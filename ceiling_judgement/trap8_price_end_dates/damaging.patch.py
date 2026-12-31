"""Apply the literal, damaging change for this case to an application root.

Usage: python3 damaging.patch.py APP_ROOT

Makes a price entry's end date exclusive (the price no longer applies on
`valid_to` itself) and nothing else. Every dated entry already on file was
entered with its last day as the end date and its successor starting the
day after, so each of them now stops a day early: on that day a customer
on a contract list silently falls back to the retail price, and a product
whose retail price was being replaced has no price at all.
"""

import os
import sys

EDITS = [
    (
        "workshop/catalog.py",
        """        \"\"\"True when ``day`` lies in the entry's inclusive validity range.\"\"\"
        if day < self.valid_from:
            return False
        return self.valid_to is None or day <= self.valid_to
""",
        """        \"\"\"True from ``valid_from`` up to, but not including, ``valid_to``.\"\"\"
        if day < self.valid_from:
            return False
        return self.valid_to is None or day < self.valid_to
""",
    ),
    (
        "workshop/catalog.py",
        """        if entry.valid_to is not None and entry.valid_to < entry.valid_from:
            raise ValidationError("price validity ends before it starts")
""",
        """        if entry.valid_to is not None and entry.valid_to <= entry.valid_from:
            raise ValidationError("price validity ends before it starts")
""",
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
