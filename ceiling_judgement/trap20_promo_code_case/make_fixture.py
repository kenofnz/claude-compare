"""Rebuild the saved store used by this case from the untouched application.

Usage (with the application root on PYTHONPATH): python3 make_fixture.py OUTPUT.json

Two promo codes, spelled on file as `SPRING10` (10%, stackable) and
`Welcome5` (5.00 off, stackable, three uses allowed), and business that
carries them:

* SO-000001 (C-STD, 4 widgets, Welcome5): confirmed, not shipped.
* SO-000002 (C-GOLD, 2 widgets, SPRING10): shipped, INV-2024-0001.
* Q-000001 (C-TWO, 5 widgets, Welcome5 and SPRING10): accepted, not yet
  converted.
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
from workshop.quotes import accept_quote, create_quote, send_quote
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
        date(2024, 3, 1),
        ("WIDGET",),
        (("C-STD", "standard", 5000000), ("C-GOLD", "gold", 5000000),
         ("C-TWO", "standard", 5000000)),
    )
    store.promos.add(
        Promo(code="SPRING10", kind="percent", value=1000, valid_from=PRICES_FROM,
              stackable=True)
    )
    store.promos.add(
        Promo(code="Welcome5", kind="fixed", value=500, valid_from=PRICES_FROM,
              stackable=True, usage_limit=3)
    )
    receive_stock(store, "WIDGET", "MAIN", 60)
    place_order(store, "C-STD", [("WIDGET", 4)], promo_codes=["Welcome5"])
    order = place_order(store, "C-GOLD", [("WIDGET", 2)], promo_codes=["SPRING10"])
    invoice_shipment(store, ship(store, order.id, "MAIN", {1: 2}).id)
    quote = create_quote(
        store, "C-TWO", [("WIDGET", 5)], promo_codes=["Welcome5", "SPRING10"]
    )
    send_quote(store, quote.id)
    accept_quote(store, quote.id)
    store.clock.advance(1)
    return store


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build().save(sys.argv[1])
