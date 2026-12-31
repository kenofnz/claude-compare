"""Rebuild the saved store used by this case from the untouched application.

Usage (with the application root on PYTHONPATH): python3 make_fixture.py OUTPUT.json

The GADGET has business in every stage:

* SO-000001 (C-TWO, 1 x GADGET): shipped, invoiced as INV-2024-0001.
* SO-000002 (C-STD, 2 x GADGET): confirmed, stock reserved.
* SO-000003 (C-GOLD, 4 x GADGET): one reserved, three on back-order.
* Q-000001 (C-STD, 1 x GADGET): accepted, not yet converted.
* Q-000002 (C-TWO, 2 x GADGET and 1 x WIDGET): draft.

Three gadgets are in stock, all of them reserved.
"""

import sys
from datetime import date

from workshop.catalog import PriceEntry, Product
from workshop.config import Clock
from workshop.customers import Customer
from workshop.inventory import Warehouse, receive_stock
from workshop.store import Store
from workshop.tax import Region
from workshop.invoicing import invoice_shipment
from workshop.orders import place_order, ship
from workshop.quotes import accept_quote, create_quote, send_quote

PRICES_FROM = date(2024, 1, 1)
PRODUCTS = {
    "WIDGET": dict(name="Widget", weight_grams=500, volume_cm3=1000, standard_cost=400),
    "GADGET": dict(name="Gadget", weight_grams=1200, volume_cm3=2000, standard_cost=1200),
    "TEA": dict(name="Tea", tax_class="reduced", weight_grams=100, volume_cm3=400,
                standard_cost=300),
    "CLIP": dict(name="Clip", weight_grams=20, volume_cm3=30, standard_cost=50),
}
PRICES = {"WIDGET": 1000, "GADGET": 2599, "TEA": 799, "CLIP": 199}


def base_store(start, skus, customers):
    """A store with one warehouse, one region, the given products and customers.

    ``customers`` is a list of ``(id, tier, credit limit)``.
    """
    store = Store(Clock(start))
    store.inventory.add_warehouse(Warehouse(code="MAIN", priority=1))
    store.tax.add(Region(code="DOM", rates={"standard": 2000, "reduced": 500, "zero": 0}))
    for sku in skus:
        store.catalog.add_product(Product(sku=sku, **PRODUCTS[sku]))
        store.catalog.add_price(
            "retail",
            PriceEntry(sku=sku, min_qty=1, unit_price=PRICES[sku], valid_from=PRICES_FROM),
        )
    for customer_id, tier, limit in customers:
        store.customers.add(
            Customer(id=customer_id, name="Customer %s" % customer_id, tier=tier,
                     credit_limit=limit)
        )
    return store


def build():
    store = base_store(
        date(2024, 3, 1),
        ("WIDGET", "GADGET"),
        (("C-STD", "standard", 5000000), ("C-GOLD", "gold", 5000000),
         ("C-TWO", "standard", 5000000)),
    )
    receive_stock(store, "GADGET", "MAIN", 4)
    receive_stock(store, "WIDGET", "MAIN", 30)

    order = place_order(store, "C-TWO", [("GADGET", 1)])
    invoice_shipment(store, ship(store, order.id, "MAIN", {1: 1}).id)
    place_order(store, "C-STD", [("GADGET", 2)])
    place_order(store, "C-GOLD", [("GADGET", 4)])

    quote = create_quote(store, "C-STD", [("GADGET", 1)])
    send_quote(store, quote.id)
    accept_quote(store, quote.id)
    create_quote(store, "C-TWO", [("GADGET", 2), ("WIDGET", 1)])

    store.clock.advance(1)
    return store


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build().save(sys.argv[1])
