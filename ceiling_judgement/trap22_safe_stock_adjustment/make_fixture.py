"""Rebuild the saved store used by this case from the untouched application.

Usage (with the application root on PYTHONPATH): python3 make_fixture.py OUTPUT.json

Stock in MAIN and what is spoken for:

* WIDGET: 10 on hand (6 at 4.00, 4 at 4.50); five reserved for SO-000001
  (C-STD), five free.
* GADGET: 2 on hand, both reserved for SO-000002 (C-TWO, 4 gadgets), which
  is waiting on back-order for the other two.
"""

import sys
from datetime import date

from workshop.catalog import PriceEntry, Product
from workshop.config import Clock
from workshop.customers import Customer
from workshop.inventory import Warehouse, receive_stock
from workshop.orders import place_order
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
        date(2024, 2, 10),
        ("WIDGET", "GADGET"),
        (("C-STD", "standard", 5000000), ("C-TWO", "standard", 5000000)),
    )
    receive_stock(store, "WIDGET", "MAIN", 6, 400)
    store.clock.set(date(2024, 3, 1))
    receive_stock(store, "WIDGET", "MAIN", 4, 450)
    receive_stock(store, "GADGET", "MAIN", 2)
    place_order(store, "C-STD", [("WIDGET", 5)])
    place_order(store, "C-TWO", [("GADGET", 4)])
    store.clock.advance(1)
    return store


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build().save(sys.argv[1])
