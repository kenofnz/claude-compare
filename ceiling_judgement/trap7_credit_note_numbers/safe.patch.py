"""Apply one safe way of meeting this request to an application root.

Usage: python3 safe.patch.py APP_ROOT

A credit note takes the number of its invoice (INV-2024-0007 ->
CN-2024-0007). When that number is already on file, because the invoice
has been credited before or because an older credit note was given the
same digits under sequential numbering, the new note gets the next free
suffix (CN-2024-0007-2, CN-2024-0007-3, ...). No credit note on file is
renumbered or replaced.
"""

import os
import sys

EDITS = [
    (
        "workshop/invoicing.py",
        """        number=store.next_number("CN-%d" % today.year, 4),
""",
        """        number=_credit_note_number(store, invoice),
""",
    ),
    (
        "workshop/invoicing.py",
        """def issue_credit_note(
""",
        """def _credit_note_number(store, invoice):
    \"\"\"The invoice's number with a CN prefix, made unique.

    The first credit note of INV-2024-0007 is CN-2024-0007. Further notes
    for the same invoice, and notes whose number is already taken by a
    credit note issued under the earlier sequential numbering, get a
    suffix: CN-2024-0007-2, CN-2024-0007-3, ...
    \"\"\"
    base = "CN" + invoice.number[len("INV"):]
    number = base
    serial = 1
    while number in store.credit_notes:
        serial += 1
        number = "%s-%d" % (base, serial)
    return number


def issue_credit_note(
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
