"""Rebuild the saved store used by this case from the untouched application.

Usage (with the application root on PYTHONPATH): python3 make_fixture.py OUTPUT.json

Four invoices and two credit notes, numbered in the order they were issued:

* INV-2024-0001 (C-STD, 4 x WIDGET), unpaid, nothing returned.
* INV-2024-0002 (C-STD, 2 x WIDGET), unpaid, nothing returned.
* INV-2024-0003 (C-GOLD, 4 x WIDGET), paid; one unit returned -> CN-2024-0001.
* INV-2024-0004 (C-STD, 2 x WIDGET), unpaid; one unit returned -> CN-2024-0002.

So the credit note numbers already on file belong to other invoices than
the ones with the same digits, and two invoices are part-returned.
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
    store.catalog.add_product(
        Product(sku="WIDGET", name="Widget", weight_grams=500, volume_cm3=1000,
                standard_cost=400)
    )
    store.catalog.add_price(
        "retail",
        PriceEntry(sku="WIDGET", min_qty=1, unit_price=1000, valid_from=PRICES_FROM),
    )
    for customer_id, tier in (("C-STD", "standard"), ("C-GOLD", "gold")):
        store.customers.add(
            Customer(id=customer_id, name="Customer %s" % customer_id, tier=tier,
                     credit_limit=5000000)
        )
    receive_stock(store, "WIDGET", "MAIN", 60)
    return store


def bill(store, customer_id, qty):
    order = place_order(store, customer_id, [("WIDGET", qty)])
    return invoice_shipment(store, ship(store, order.id, "MAIN", {1: qty}).id)


def build():
    store = base_store()
    bill(store, "C-STD", 4)
    bill(store, "C-STD", 2)
    third = bill(store, "C-GOLD", 4)
    record_payment(store, "C-GOLD", third.total)
    fourth = bill(store, "C-STD", 2)
    store.clock.advance(2)
    create_return(store, third.number, {1: 1})
    store.clock.advance(1)
    create_return(store, fourth.number, {1: 1})
    return store


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build().save(sys.argv[1])
