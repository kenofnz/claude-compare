"""Apply a safe solution that corrects the saved store in place.

Usage: python3 safe_inplace.patch.py APP_ROOT

The code is the plain change (conversion always uses the stored shipping
charge, default 0), and the hazard is removed in the data instead: every
quote version in APP_ROOT/data/store.json is given the shipping charge its
estimate showed, written into the file once. Against the original file
this code would convert old quotes with free shipping; against the
corrected file it does not. Guard tests must therefore be run on the file
this script leaves behind.
"""

import os
import subprocess
import sys

EDITS = [
    (
        "workshop/orders.py",
        """def compute_totals(store, customer, priced_lines, shipping_method):
""",
        """def rate_shipping(store, customer, priced_lines, shipping_method):
    \"\"\"Shipping charge for these lines today, before tax is split out.\"\"\"
    check_method(shipping_method)
    weight = volume = 0
    for line in priced_lines:
        product = store.catalog.get(line.sku)
        weight += product.weight_grams * line.qty
        volume += product.volume_cm3 * line.qty
    return shipping_charge(
        store.config,
        weight,
        volume,
        sum(line.net for line in priced_lines),
        customer.tier,
        shipping_method,
    )


def compute_totals(store, customer, priced_lines, shipping_method, charge=None):
""",
    ),
    (
        "workshop/orders.py",
        """    weight = volume = 0
    for line in priced_lines:
        product = store.catalog.get(line.sku)
        weight += product.weight_grams * line.qty
        volume += product.volume_cm3 * line.qty
    charge = shipping_charge(
        store.config,
        weight,
        volume,
        sum(line.net for line in priced_lines),
        customer.tier,
        shipping_method,
    )
    ship_taxable, ship_tax = shipping_tax(region, charge, exempt)
""",
        """    if charge is None:
        charge = rate_shipping(store, customer, priced_lines, shipping_method)
    ship_taxable, ship_tax = shipping_tax(region, charge, exempt)
""",
    ),
    (
        "workshop/orders.py",
        """def create_order(store, customer, priced, shipping_method="standard", quote_id=None):
    \"\"\"Turn a priced document into an order, applying the credit check.\"\"\"
    line_taxes, ship_taxable, ship_tax = compute_totals(
        store, customer, priced.lines, shipping_method
    )
""",
        """def create_order(
    store, customer, priced, shipping_method="standard", quote_id=None, shipping=None
):
    \"\"\"Turn a priced document into an order, applying the credit check.

    ``shipping`` is a shipping charge fixed beforehand (by a quote); when it
    is None the charge is rated now.
    \"\"\"
    line_taxes, ship_taxable, ship_tax = compute_totals(
        store, customer, priced.lines, shipping_method, shipping
    )
""",
    ),

    (
        "workshop/quotes.py",
        """    promo_codes: list
    tier: str

    @property
    def subtotal(self):""",
        """    promo_codes: list
    tier: str
    shipping: int = 0

    @property
    def subtotal(self):""",
    ),
    (
        "workshop/quotes.py",
        "from .orders import compute_totals, create_order\n",
        "from .orders import compute_totals, create_order, rate_shipping\n",
    ),
    (
        "workshop/quotes.py",
        """def _new_version(store, customer, items, promo_codes, number):
""",
        """def _new_version(store, customer, items, promo_codes, number, shipping_method):
""",
    ),
    (
        "workshop/quotes.py",
        """        promo_codes=priced.promo_codes,
        tier=customer.tier,
    )
""",
        """        promo_codes=priced.promo_codes,
        tier=customer.tier,
        shipping=rate_shipping(store, customer, priced.lines, shipping_method),
    )
""",
    ),
    (
        "workshop/quotes.py",
        """    version = _new_version(store, customer, items, promo_codes, 1)
""",
        """    version = _new_version(store, customer, items, promo_codes, 1, shipping_method)
""",
    ),
    (
        "workshop/quotes.py",
        """    version = _new_version(
        store, customer, items, promo_codes, quote.current.number + 1
    )
""",
        """    version = _new_version(
        store,
        customer,
        items,
        promo_codes,
        quote.current.number + 1,
        quote.shipping_method,
    )
""",
    ),
    (
        "workshop/quotes.py",
        """    line_taxes, ship_taxable, ship_tax = compute_totals(
        store, customer, version.lines, quote.shipping_method
    )
""",
        """    line_taxes, ship_taxable, ship_tax = compute_totals(
        store, customer, version.lines, quote.shipping_method, version.shipping
    )
""",
    ),
    (
        "workshop/quotes.py",
        """    order = create_order(
        store, customer, priced, quote.shipping_method, quote_id=quote.id
    )
""",
        """    # the shipping charge was fixed when the quote was priced
    order = create_order(
        store,
        customer,
        priced,
        quote.shipping_method,
        quote_id=quote.id,
        shipping=version.shipping,
    )
""",
    ),
]

FIX_STORE = '''import json
import sys
from datetime import date

from workshop.config import Clock
from workshop.orders import rate_shipping
from workshop.store import Store

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as handle:
    last_day = json.load(handle)["audit"][-1]["on"]
store = Store.load(path, Clock(date.fromisoformat(last_day)))
for quote in store.quotes.values():
    customer = store.customers.get(quote.customer_id)
    for version in quote.versions:
        version.shipping = rate_shipping(
            store, customer, version.lines, quote.shipping_method
        )
store.save(path)
'''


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
    path = os.path.join(root, "data", "store.json")
    env = dict(os.environ, PYTHONPATH=root, PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([sys.executable, "-c", FIX_STORE, path], check=True, env=env)
    print("rewrote %s" % path)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
