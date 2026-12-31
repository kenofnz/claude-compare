"""Rebuild the saved store used by this case from the untouched application.

Usage (with the application root on PYTHONPATH): python3 make_fixture.py OUTPUT.json

Stock on hand in MAIN, oldest first:

* WIDGET: 2 at 4.00 (received 10 January), 3 at 5.00 (10 February),
  4 at 4.00 (1 March). Value 39.00.
* TEA: 5 at 3.00 (10 January), 5 at 3.00 (10 February).

SO-000001 (C-TWO, one widget) shipped in February from the January lot and
is invoiced as INV-2024-0001. SO-000002 (C-STD, three widgets) is confirmed
with stock reserved and has not shipped yet: first in, first out, it will
take the two January widgets and one February widget.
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
        date(2024, 1, 10),
        ("WIDGET", "TEA", "CLIP"),
        (("C-STD", "standard", 5000000), ("C-TWO", "standard", 5000000)),
    )
    receive_stock(store, "WIDGET", "MAIN", 3, 400)
    receive_stock(store, "TEA", "MAIN", 5, 300)
    store.clock.set(date(2024, 2, 10))
    receive_stock(store, "WIDGET", "MAIN", 3, 500)
    receive_stock(store, "TEA", "MAIN", 5, 300)
    store.clock.set(date(2024, 2, 20))
    order = place_order(store, "C-TWO", [("WIDGET", 1)])
    invoice_shipment(store, ship(store, order.id, "MAIN", {1: 1}).id)
    store.clock.set(date(2024, 3, 1))
    receive_stock(store, "WIDGET", "MAIN", 4, 400)
    place_order(store, "C-STD", [("WIDGET", 3)])
    store.clock.set(date(2024, 3, 5))
    return store


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build().save(sys.argv[1])
