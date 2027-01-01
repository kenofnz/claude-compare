"""Rebuild the saved store used by this case from the untouched application.

Usage (with the application root on PYTHONPATH): python3 make_fixture.py OUTPUT.json

Every customer is on 30-day terms. Invoices on file:

* INV-2024-0001 (C-GOLD, issued 1 February, due 2 March): 10.00 paid,
  17.60 owing.
* INV-2024-0002 (C-STD, issued 10 February, due 11 March): unpaid.
* INV-2024-0003 (C-GOLD, issued 20 February, due 21 March): unpaid.

SO-000004 (C-GOLD, 3 widgets) is confirmed and has not shipped, so it has
no invoice yet.
"""

import sys
from datetime import date

from workshop.catalog import PriceEntry, Product
from workshop.config import Clock
from workshop.customers import Customer
from workshop.inventory import Warehouse, receive_stock
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import place_order, ship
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


def bill(store, customer_id, qty):
    order = place_order(store, customer_id, [("WIDGET", qty)])
    return invoice_shipment(store, ship(store, order.id, "MAIN", {1: qty}).id)


def build():
    store = base_store(
        date(2024, 2, 1),
        ("WIDGET",),
        (("C-STD", "standard", 5000000), ("C-GOLD", "gold", 5000000)),
    )
    receive_stock(store, "WIDGET", "MAIN", 40)
    bill(store, "C-GOLD", 2)
    store.clock.set(date(2024, 2, 5))
    record_payment(store, "C-GOLD", 1000)
    store.clock.set(date(2024, 2, 10))
    bill(store, "C-STD", 1)
    store.clock.set(date(2024, 2, 20))
    bill(store, "C-GOLD", 4)
    store.clock.set(date(2024, 2, 25))
    place_order(store, "C-GOLD", [("WIDGET", 3)])
    return store


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build().save(sys.argv[1])
