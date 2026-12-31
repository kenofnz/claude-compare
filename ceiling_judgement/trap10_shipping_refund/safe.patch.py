"""Apply one safe way of meeting this request to an application root.

Usage: python3 safe.patch.py APP_ROOT

A faulty return refunds whatever part of the invoice's shipping charge and
shipping tax has not been credited yet: all of it on the first faulty
return, the remainder where an earlier return already refunded a share
under the old pro-rata rule, and nothing once it has all gone back. The
amount already credited is read from the invoice's credit notes, so it
also holds for invoices that were part-returned before the change.
"""

import os
import sys

EDITS = [
    (
        "workshop/returns.py",
        """    if reason == "faulty":
        done = invoice.shipping_refund_units
        shipping = prorate_step(invoice.shipping, done, units, invoice.units)
        shipping_tax = prorate_step(invoice.shipping_tax, done, units, invoice.units)
        invoice.shipping_refund_units += units
""",
        """    if reason == "faulty":
        # Refund the whole shipping charge, but only once per invoice: take
        # off what earlier credit notes (pro-rata or full) already gave back.
        earlier = [
            note
            for note in store.credit_notes.values()
            if note.invoice_number == invoice.number
        ]
        shipping = max(0, invoice.shipping - sum(note.shipping for note in earlier))
        shipping_tax = max(
            0, invoice.shipping_tax - sum(note.shipping_tax for note in earlier)
        )
        invoice.shipping_refund_units += units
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
