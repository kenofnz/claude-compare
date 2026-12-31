"""Rebuild the saved store used by this case from the untouched application.

Usage (from the application root): python3 make_fixture.py OUTPUT.json

The store is in the middle of a month:

* SO-000001 (C-STD, 8 x TEA, shipping 5.00 + 1.00 tax): one unit shipped
  and invoiced as INV-2024-0001, seven still open.
* SO-000002 (C-GOLD, 2 x WIDGET less a 1.03 promo): fully shipped and
  invoiced as INV-2024-0002; one unit returned as RET-000001.

Both hold amounts whose proration falls on an exact half cent, so they only
reconcile if the rest is computed with the rounding the first part used.
"""

import sys
from datetime import date

from workshop.catalog import PriceEntry, Product
from workshop.config import Clock
from workshop.customers import Customer
from workshop.inventory import Warehouse, receive_stock
from workshop.invoicing import invoice_shipment
from workshop.orders import place_order, ship
from workshop.pricing import Promo
from workshop.returns import create_return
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
    add(Product(sku="TEA", name="Tea", tax_class="reduced", weight_grams=100,
                volume_cm3=400, standard_cost=300))
    for sku, price in (("WIDGET", 1000), ("TEA", 799)):
        store.catalog.add_price(
            "retail",
            PriceEntry(sku=sku, min_qty=1, unit_price=price, valid_from=PRICES_FROM),
        )
    store.customers.add(Customer(id="C-STD", name="Customer C-STD", credit_limit=500000))
    store.customers.add(
        Customer(id="C-GOLD", name="Customer C-GOLD", tier="gold", credit_limit=500000)
    )
    store.promos.add(Promo(code="ODD", kind="fixed", value=103, valid_from=PRICES_FROM))
    receive_stock(store, "TEA", "MAIN", 20)
    receive_stock(store, "WIDGET", "MAIN", 10)

    first = place_order(store, "C-STD", [("TEA", 8)])
    invoice_shipment(store, ship(store, first.id, "MAIN", {1: 1}).id)

    second = place_order(store, "C-GOLD", [("WIDGET", 2)], promo_codes=["ODD"])
    invoice = invoice_shipment(store, ship(store, second.id, "MAIN", {1: 2}).id)

    store.clock.advance(4)
    create_return(store, invoice.number, {1: 1})
    return store


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build().save(sys.argv[1])
