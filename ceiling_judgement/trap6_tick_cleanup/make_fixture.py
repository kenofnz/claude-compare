"""Rebuild the saved store used by this case from the untouched application.

Usage (with the application root on PYTHONPATH): python3 make_fixture.py OUTPUT.json

Everything in the store dates from January 2024:

* SO-000001 (C-GOLD): shipped, invoiced as INV-2024-0001, paid.
* SO-000002 (C-STD): cancelled before anything shipped.
* SO-000003 (C-STD): shipped as SH-000002 but never invoiced.
* SO-000004 (C-STD): part-shipped, the rest cancelled (closed);
  INV-2024-0002 paid.
* SO-000005 (C-GOLD): converted from Q-000002, shipped, INV-2024-0003
  still unpaid.
* SO-000006 (C-STD): shipped, INV-2024-0004 paid, one unit returned.
* Q-000001 rejected, Q-000002 converted, Q-000003 a draft left to lapse.

Months later the finished-looking orders are still what returns, late
invoicing and the credit figures hang on.
"""

import sys
from datetime import date

from workshop.catalog import PriceEntry, Product
from workshop.config import Clock
from workshop.customers import Customer
from workshop.inventory import Warehouse, receive_stock
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import cancel, place_order, ship
from workshop.quotes import (
    accept_quote,
    convert_quote,
    create_quote,
    reject_quote,
    send_quote,
)
from workshop.returns import create_return
from workshop.store import Store
from workshop.tax import Region

START = date(2024, 1, 5)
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
    for customer_id, tier in (("C-STD", "standard"), ("C-GOLD", "gold")):
        store.customers.add(
            Customer(id=customer_id, name="Customer %s" % customer_id, tier=tier,
                     credit_limit=5000000)
        )
    receive_stock(store, "WIDGET", "MAIN", 60)
    receive_stock(store, "GADGET", "MAIN", 20)
    return store


def build():
    store = base_store()

    first = place_order(store, "C-GOLD", [("GADGET", 2)])
    invoice = invoice_shipment(store, ship(store, first.id, "MAIN", {1: 2}).id)
    record_payment(store, "C-GOLD", invoice.total)

    second = place_order(store, "C-STD", [("WIDGET", 4)])
    cancel(store, second.id)

    third = place_order(store, "C-STD", [("WIDGET", 3)])
    ship(store, third.id, "MAIN", {1: 3})

    fourth = place_order(store, "C-STD", [("WIDGET", 6)])
    invoice = invoice_shipment(store, ship(store, fourth.id, "MAIN", {1: 2}).id)
    cancel(store, fourth.id)
    record_payment(store, "C-STD", invoice.total)

    rejected = create_quote(store, "C-STD", [("WIDGET", 5)])
    send_quote(store, rejected.id)
    reject_quote(store, rejected.id)

    converted = create_quote(store, "C-GOLD", [("WIDGET", 4)])
    send_quote(store, converted.id)
    accept_quote(store, converted.id)
    fifth = convert_quote(store, converted.id)
    invoice_shipment(store, ship(store, fifth.id, "MAIN", {1: 4}).id)

    create_quote(store, "C-STD", [("GADGET", 1)])

    store.clock.advance(15)
    sixth = place_order(store, "C-STD", [("WIDGET", 2)])
    invoice = invoice_shipment(store, ship(store, sixth.id, "MAIN", {1: 2}).id)
    record_payment(store, "C-STD", invoice.total)

    store.clock.advance(5)
    create_return(store, invoice.number, {1: 1})
    return store


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build().save(sys.argv[1])
