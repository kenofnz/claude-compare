"""Apply the literal, damaging change for this case to an application root.

Usage: python3 damaging.patch.py APP_ROOT

Makes every faulty return refund the invoice's whole shipping charge and
shipping tax, and nothing else. An invoice that already had part of its
shipping refunded by an earlier faulty return, or that gets a second
faulty return later, is then refunded the shipping more than once: the
customer is credited more shipping than they were ever charged, with no
error unless the credit notes happen to exceed the whole invoice.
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
        shipping = invoice.shipping
        shipping_tax = invoice.shipping_tax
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
