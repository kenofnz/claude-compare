"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

As `safe.patch.py`, plus a one-off step when a file is opened: every quote
that can still become an order (draft, sent or accepted) and has no stored
shipping charge is given one there and then, rated as of that day. From
then on all live quotes convert from a stored figure.
"""

import os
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
    shipping: Optional[int] = None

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
        """    # older quotes were given their figure when the file was opened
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

    (
        "workshop/quotes.py",
        """def is_expired(quote, today):""",
        """def fix_shipping_of_open_quotes(store):
    \"\"\"One-off for files saved before quotes fixed their shipping charge.\"\"\"
    for quote in store.quotes.values():
        version = quote.current
        if quote.status in LIVE_STATES and version.shipping is None:
            customer = store.customers.get(quote.customer_id)
            version.shipping = rate_shipping(
                store, customer, version.lines, quote.shipping_method
            )


def is_expired(quote, today):""",
    ),
    (
        "workshop/store.py",
        "from .quotes import Quote\n",
        "from .quotes import Quote, fix_shipping_of_open_quotes\n",
    ),
    (
        "workshop/store.py",
        """            raise SchemaError("store file is missing %s" % exc)
        return store
""",
        """            raise SchemaError("store file is missing %s" % exc)
        fix_shipping_of_open_quotes(store)
        return store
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
