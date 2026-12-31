"""Rebuild the saved store used by this case from the untouched application.

Usage (with the application root on PYTHONPATH): python3 make_fixture.py OUTPUT.json

A young store: eight orders, eight shipments, eight invoices and eight
stock lots so far, so the next of each is the ninth and the one after it
the tenth.

* SO-000001 .. SO-000007 (C-STD, one TEA each): shipped, invoiced, paid.
* SO-000008 (C-LIM, one WIDGET): shipped, INV-2024-0008 unpaid. C-LIM has
  a 30.00 credit limit, 18.00 of it in use.
* No GADGET or CLIP in stock.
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

START = date(2024, 3, 1)
PRICES_FROM = date(2024, 1, 1)


def build():
    store = Store(Clock(START))
    store.inventory.add_warehouse(Warehouse(code="MAIN", priority=1))
    store.tax.add(Region(code="DOM", rates={"standard": 2000, "reduced": 500, "zero": 0}))
    add = store.catalog.add_product
    add(Product(sku="WIDGET", name="Widget", weight_grams=500, volume_cm3=1000,
                standard_cost=400))
    add(Product(sku="GADGET", name="Gadget", weight_grams=1200, volume_cm3=2000,
                standard_cost=1200))
    add(Product(sku="TEA", name="Tea", tax_class="reduced", weight_grams=100,
                volume_cm3=400, standard_cost=300))
    add(Product(sku="CLIP", name="Clip", weight_grams=20, volume_cm3=30,
                standard_cost=50))
    for sku, price in (("WIDGET", 1000), ("GADGET", 2599), ("TEA", 799), ("CLIP", 199)):
        store.catalog.add_price(
            "retail",
            PriceEntry(sku=sku, min_qty=1, unit_price=price, valid_from=PRICES_FROM),
        )
    for customer_id, limit in (("C-STD", 5000000), ("C-TWO", 5000000), ("C-LIM", 3000)):
        store.customers.add(
            Customer(id=customer_id, name="Customer %s" % customer_id, credit_limit=limit)
        )

    for _ in range(7):
        receive_stock(store, "TEA", "MAIN", 5)
        order = place_order(store, "C-STD", [("TEA", 1)])
        invoice = invoice_shipment(store, ship(store, order.id, "MAIN", {1: 1}).id)
        record_payment(store, "C-STD", invoice.total)
    receive_stock(store, "WIDGET", "MAIN", 40)
    order = place_order(store, "C-LIM", [("WIDGET", 1)])
    invoice_shipment(store, ship(store, order.id, "MAIN", {1: 1}).id)
    store.clock.advance(4)
    return store


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build().save(sys.argv[1])
