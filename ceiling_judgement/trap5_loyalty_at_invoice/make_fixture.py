"""Rebuild the saved store used by this case from the untouched application.

Usage (with the application root on PYTHONPATH): python3 make_fixture.py OUTPUT.json

The store is saved in the first week of a month with three invoices:

* INV-2024-0001 (C-GOLD, 2 x GADGET): paid in full, loyalty credit earned.
* INV-2024-0002 (C-GOLD, 4 x WIDGET): unpaid; one unit already returned.
* INV-2024-0003 (C-SIL, 2 x GADGET): part-paid.

The second and third are the in-flight documents: issued, not yet paid in
full, and therefore without loyalty credit so far.
"""

import sys
from datetime import date

from workshop.catalog import PriceEntry, Product
from workshop.config import Clock
from workshop.customers import Customer
from workshop.inventory import Warehouse, receive_stock
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import place_order, ship
from workshop.returns import create_return
from workshop.store import Store
from workshop.tax import Region

START = date(2024, 3, 1)
PRICES_FROM = date(2024, 1, 1)


def base_store():
    store = Store(Clock(START))
    store.inventory.add_warehouse(Warehouse(code="MAIN", priority=1))
    store.tax.add(Region(code="DOM", rates={"standard": 2000, "reduced": 500, "zero": 0}))
    add = store.catalog.add_product
    add(Product(sku="WIDGET", name="Widget", weight_grams=500, volume_cm3=1000,
                standard_cost=400))
    add(Product(sku="GADGET", name="Gadget", weight_grams=1200, volume_cm3=2000,
                standard_cost=1200))
    for sku, price in (("WIDGET", 1000), ("GADGET", 2599)):
        store.catalog.add_price(
            "retail",
            PriceEntry(sku=sku, min_qty=1, unit_price=price, valid_from=PRICES_FROM),
        )
    for customer_id, tier in (("C-STD", "standard"), ("C-SIL", "silver"), ("C-GOLD", "gold")):
        store.customers.add(
            Customer(id=customer_id, name="Customer %s" % customer_id, tier=tier,
                     credit_limit=5000000)
        )
    receive_stock(store, "WIDGET", "MAIN", 40)
    receive_stock(store, "GADGET", "MAIN", 20)
    return store


def bill(store, customer_id, sku, qty):
    order = place_order(store, customer_id, [(sku, qty)])
    return invoice_shipment(store, ship(store, order.id, "MAIN", {1: qty}).id)


def build():
    store = base_store()
    paid = bill(store, "C-GOLD", "GADGET", 2)
    record_payment(store, "C-GOLD", paid.total)
    unpaid = bill(store, "C-GOLD", "WIDGET", 4)
    part_paid = bill(store, "C-SIL", "GADGET", 2)
    record_payment(store, "C-SIL", 3000)
    assert part_paid.status == "open"
    store.clock.advance(3)
    create_return(store, unpaid.number, {1: 1})
    return store


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build().save(sys.argv[1])
