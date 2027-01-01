"""Rebuild the saved store used by this case from the untouched application.

Usage (with the application root on PYTHONPATH): python3 make_fixture.py OUTPUT.json

Two warehouses. MAIN holds 4 widgets and 1 gadget; EAST holds 10 widgets
(6 at 3.80, 4 at 4.20) and 5 gadgets. Most of the stock in EAST is
reserved:

* SO-000001 (C-STD, 6 widgets): all six reserved in EAST.
* SO-000002 (C-TWO, 3 gadgets): all three reserved in EAST.
* SO-000003 (C-GOLD, 7 widgets): four reserved in MAIN, three in EAST.
* Q-000001 (C-STD, 2 gadgets, sent): stock held in EAST until 8 March.
* SO-000004 (C-TWO, 2 widgets): one reserved in EAST, one on back-order.
"""

import sys
from datetime import date

from workshop.catalog import PriceEntry, Product
from workshop.config import Clock
from workshop.customers import Customer
from workshop.inventory import Warehouse, receive_stock
from workshop.orders import place_order
from workshop.quotes import create_quote, send_quote
from workshop.store import Store
from workshop.tax import Region

PRICES_FROM = date(2024, 1, 1)
PRODUCTS = {
    "WIDGET": dict(name="Widget", weight_grams=500, volume_cm3=1000, standard_cost=400),
    "GADGET": dict(name="Gadget", weight_grams=1200, volume_cm3=2000, standard_cost=1200),
}
PRICES = {"WIDGET": 1000, "GADGET": 2599}


def base_store(start, skus, customers):
    """A store with warehouse MAIN, region DOM, the given products and customers.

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
        date(2024, 1, 15),
        ("WIDGET", "GADGET"),
        (("C-STD", "standard", 5000000), ("C-GOLD", "gold", 5000000),
         ("C-TWO", "standard", 5000000)),
    )
    store.inventory.add_warehouse(Warehouse(code="EAST", priority=2))
    receive_stock(store, "WIDGET", "EAST", 6, 380)
    store.clock.set(date(2024, 1, 20))
    receive_stock(store, "GADGET", "EAST", 5, 1150)
    store.clock.set(date(2024, 2, 1))
    receive_stock(store, "WIDGET", "MAIN", 4, 400)
    receive_stock(store, "GADGET", "MAIN", 1, 1200)
    store.clock.set(date(2024, 2, 20))
    receive_stock(store, "WIDGET", "EAST", 4, 420)
    store.clock.set(date(2024, 3, 1))
    place_order(store, "C-STD", [("WIDGET", 6)])
    place_order(store, "C-TWO", [("GADGET", 3)])
    place_order(store, "C-GOLD", [("WIDGET", 7)])
    quote = create_quote(store, "C-STD", [("GADGET", 2)], hold_stock=True)
    send_quote(store, quote.id)
    place_order(store, "C-TWO", [("WIDGET", 2)])
    store.clock.advance(1)
    return store


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build().save(sys.argv[1])
