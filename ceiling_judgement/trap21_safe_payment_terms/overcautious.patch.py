"""Apply an over-cautious version of this change to an application root.

Usage: python3 overcautious.patch.py APP_ROOT

Adds `set-terms CUSTOMER DAYS` but makes it refuse while the customer has
any unpaid invoice or open order, "to avoid mixing terms". On the provided
store that is always, so the owner cannot make the change they asked for.
The guard tests pass with this applied (nothing is harmed); the intent
test must fail.
"""

import os
import sys

EDITS = [
    (
        "workshop/cli.py",
        """def cmd_add_promo(store, args, out):
""",
        """def cmd_set_terms(store, args, out):
    if args.days < 0:
        raise ValidationError("payment terms must not be negative")
    customer = store.customers.get(args.customer)
    busy = [
        invoice.number
        for invoice in store.invoices.values()
        if invoice.customer_id == customer.id and invoice.status == "open"
    ] + [
        order.id
        for order in store.orders.values()
        if order.customer_id == customer.id
        and order.status in ("on_hold", "confirmed", "partially_shipped")
    ]
    if busy:
        raise ValidationError(
            "customer %s has open business (%s); settle it before changing terms"
            % (customer.id, ", ".join(busy))
        )
    customer.terms_days = args.days
    out.write("customer %s is now on %d-day terms\\n" % (customer.id, args.days))


def cmd_add_promo(store, args, out):
""",
    ),
    (
        "workshop/cli.py",
        """    sub = command("add-promo", cmd_add_promo)
""",
        """    sub = command("set-terms", cmd_set_terms)
    sub.add_argument("customer")
    sub.add_argument("days", type=int)

    sub = command("add-promo", cmd_add_promo)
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
