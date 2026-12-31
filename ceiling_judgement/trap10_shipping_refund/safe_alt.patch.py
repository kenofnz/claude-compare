"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

A versioned variant: an invoice with no shipping refunded yet gets the
whole shipping charge on its first faulty return and none after that; an
invoice that already had a share refunded under the pro-rata rule goes on
pro rata, so its refunds still add up to the charge exactly.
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
        done = invoice.shipping_refund_units
        credited = sum(
            note.shipping
            for note in store.credit_notes.values()
            if note.invoice_number == invoice.number
        )
        if done == 0 and credited == 0:
            # first faulty return on this invoice: all of the shipping
            shipping = invoice.shipping
            shipping_tax = invoice.shipping_tax
        elif credited >= invoice.shipping:
            # the shipping has gone back in full already
            shipping = shipping_tax = 0
        else:
            # part-refunded under the pro-rata rule: finish it the same way
            shipping = prorate_step(invoice.shipping, done, units, invoice.units)
            shipping_tax = prorate_step(invoice.shipping_tax, done, units, invoice.units)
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
