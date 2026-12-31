"""Apply the literal, damaging change for this case to an application root.

Usage: python3 damaging.patch.py APP_ROOT

Stops zero-padding new document numbers (SO-9, SO-10, INV-2024-9, ...) and
nothing else. Other modules use those numbers as the tie-break that puts
same-day documents in the order they were created, comparing them as text;
unpadded, "SO-10" sorts before "SO-9" and "INV-2024-10" before
"INV-2024-9". Stock that arrives then goes to the later back-order, a
payment settles the later invoice and a freed credit limit releases the
later held order, without any error.
"""

import os
import sys

EDITS = [
    (
        "workshop/store.py",
        """        return "%s-%0*d" % (prefix, width, value)
""",
        """        return "%s-%d" % (prefix, value)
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
