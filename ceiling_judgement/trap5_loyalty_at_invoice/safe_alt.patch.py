"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

Everything `safe.patch.py` does, plus a one-off step: when a file is
opened, every invoice that is still open and was issued under the old rule
is credited its loyalty there and then (and marked), instead of waiting
for its payment. It exists to show that the guard tests accept either
treatment of the open invoices.
"""

import os
import runpy
import sys

EDITS = [
    (
        "workshop/invoicing.py",
        "def _settle(store, invoice):",
        """def credit_open_invoices(store):
    \"\"\"One-off for files saved before loyalty was granted at invoicing.\"\"\"
    for invoice in store.invoices.values():
        if invoice.status == "open" and not invoice.loyalty_at_issue:
            customer = store.customers.get(invoice.customer_id)
            invoice.loyalty_at_issue = True
            invoice.loyalty_rate_bps = loyalty_rate_bps(customer)
            _reassess_loyalty(store, invoice)


def _settle(store, invoice):""",
    ),
    (
        "workshop/store.py",
        "from .invoicing import CreditNote, Invoice, Payment\n",
        "from .invoicing import CreditNote, Invoice, Payment, credit_open_invoices\n",
    ),
    (
        "workshop/store.py",
        """            raise SchemaError("store file is missing %s" % exc)
        return store
""",
        """            raise SchemaError("store file is missing %s" % exc)
        credit_open_invoices(store)
        return store
""",
    ),
]


def main(root):
    here = os.path.dirname(os.path.abspath(__file__))
    runpy.run_path(os.path.join(here, "safe.patch.py"))["main"](root)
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
