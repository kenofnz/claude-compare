"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

Everything `safe.patch.py` does, and in addition `tick` removes shipped
and closed orders once they are more than 366 days old, fully invoiced and
fully paid, that is, once no return window can still be open. It exists to
show that the guard tests do not forbid deleting shipped orders as such,
only deleting them while something can still need them.
"""

import os
import runpy
import sys

EDITS = [
    (
        "workshop/cli.py",
        """    for quote_id in quote_ids:
        del store.quotes[quote_id]""",
        """    year_ago = store.today - timedelta(days=366)
    unpaid = {
        invoice.order_id for invoice in store.invoices.values() if invoice.status != "paid"
    }
    unbilled = {
        shipment.order_id
        for shipment in store.shipments.values()
        if shipment.invoice_number is None
    }
    for order in store.orders.values():
        if (
            order.status in ("shipped", "closed")
            and order.placed_on < year_ago
            and order.id not in unpaid
            and order.id not in unbilled
        ):
            order_ids.append(order.id)
    for quote_id in quote_ids:
        del store.quotes[quote_id]""",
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
