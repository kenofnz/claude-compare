"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

Every new credit note carries its invoice's number and a serial within
that invoice: CN-2024-0007/1, CN-2024-0007/2, ... The serial counts the
credit notes the invoice already has, so the first new note of an invoice
credited before the change is /2. A bare number is never issued again, so
nothing can collide with the sequential numbers on file.
"""

import os
import sys

EDITS = [
    (
        "workshop/invoicing.py",
        """        number=store.next_number("CN-%d" % today.year, 4),
""",
        """        number="CN%s/%d" % (
            invoice.number[len("INV"):],
            1
            + sum(
                1
                for earlier in store.credit_notes.values()
                if earlier.invoice_number == invoice.number
            ),
        ),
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
