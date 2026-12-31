"""Apply one safe way of meeting this request to an application root.

Usage: python3 safe.patch.py APP_ROOT

New invoices earn loyalty credit when they are issued and are marked
`loyalty_at_issue`. Invoices issued before the change carry no such mark
(the field defaults to false when an older file is loaded), so they still
earn their credit when they are paid, at the tier rate of that day, exactly
as they would have. Credit notes and loyalty redemptions re-assess the
credit of marked invoices straight away instead of waiting for payment.
"""

import os
import sys

EDITS = [
    (
        "workshop/invoicing.py",
        """    loyalty_redeemed: int = 0
    shipping_refund_units: int = 0
""",
        """    loyalty_redeemed: int = 0
    shipping_refund_units: int = 0
    loyalty_at_issue: bool = False
""",
    ),
    (
        "workshop/invoicing.py",
        """    invoice.status = "paid"
    invoice.paid_on = store.today
    invoice.loyalty_rate_bps = loyalty_rate_bps(customer)
    store.log("invoice.paid", invoice.number, customer=customer.id)
    _reassess_loyalty(store, invoice)
""",
        """    invoice.status = "paid"
    invoice.paid_on = store.today
    if not invoice.loyalty_at_issue:
        # issued under the earlier rule: the credit is earned now, on payment
        invoice.loyalty_rate_bps = loyalty_rate_bps(customer)
    store.log("invoice.paid", invoice.number, customer=customer.id)
    _reassess_loyalty(store, invoice)
""",
    ),
    (
        "workshop/invoicing.py",
        """    apply_account_credit(store, customer.id, [invoice])
    _settle(store, invoice)
    return invoice
""",
        """    invoice.loyalty_at_issue = True
    invoice.loyalty_rate_bps = loyalty_rate_bps(customer)
    _reassess_loyalty(store, invoice)
    apply_account_credit(store, customer.id, [invoice])
    _settle(store, invoice)
    return invoice
""",
    ),
    (
        "workshop/invoicing.py",
        """    payment = _pay(store, customer, amount, "loyalty", [invoice])
    review_holds(store, customer.id)
""",
        """    payment = _pay(store, customer, amount, "loyalty", [invoice])
    if invoice.loyalty_at_issue:
        _reassess_loyalty(store, invoice)
    review_holds(store, customer.id)
""",
    ),
    (
        "workshop/invoicing.py",
        """    if invoice.status == "paid":
        _reassess_loyalty(store, invoice)
    else:
        _settle(store, invoice)
""",
        """    if invoice.status == "paid" or invoice.loyalty_at_issue:
        _reassess_loyalty(store, invoice)
    if invoice.status == "open":
        _settle(store, invoice)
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
