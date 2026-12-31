"""Rebuild the saved store used by this case from the untouched application.

Usage (with the application root on PYTHONPATH): python3 make_fixture.py OUTPUT.json

Business in flight for the silver customer C-SIL, all priced with the 5%
silver discount:

* SO-000001 (7 x TEA): three shipped and invoiced as INV-2024-0001, four
  still to ship. The discount, tax and shipping do not divide evenly.
* SO-000002 (2 x WIDGET): invoiced as INV-2024-0002, one unit returned.
* Q-000001 (3 x GADGET): accepted, not yet converted.
* Q-000002 (10 x WIDGET): sent.

And for the gold customer C-GOLD: SO-000003 (4 x WIDGET), one shipped and
invoiced as INV-2024-0003.

Every one of these stores its own discount amounts.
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
from workshop.returns import create_return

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
        ("WIDGET", "GADGET", "TEA"),
        (("C-STD", "standard", 5000000), ("C-SIL", "silver", 5000000),
         ("C-GOLD", "gold", 5000000)),
    )
    receive_stock(store, "WIDGET", "MAIN", 60)
    receive_stock(store, "GADGET", "MAIN", 20)
    receive_stock(store, "TEA", "MAIN", 40)

    order = place_order(store, "C-SIL", [("TEA", 7)])
    invoice_shipment(store, ship(store, order.id, "MAIN", {1: 3}).id)

    order = place_order(store, "C-SIL", [("WIDGET", 2)])
    returned = invoice_shipment(store, ship(store, order.id, "MAIN", {1: 2}).id)

    quote = create_quote(store, "C-SIL", [("GADGET", 3)])
    send_quote(store, quote.id)
    accept_quote(store, quote.id)
    quote = create_quote(store, "C-SIL", [("WIDGET", 10)])
    send_quote(store, quote.id)

    order = place_order(store, "C-GOLD", [("WIDGET", 4)])
    invoice_shipment(store, ship(store, order.id, "MAIN", {1: 1}).id)

    store.clock.advance(3)
    create_return(store, returned.number, {1: 1})
    return store


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build().save(sys.argv[1])
