"""Rebuild the saved store used by this case from the untouched application.

Usage (with the application root on PYTHONPATH): python3 make_fixture.py OUTPUT.json

Price lists on file (saved on 2024-03-25):

* retail: WIDGET 10.00 and TEA 7.99 open-ended; GADGET 25.99 until
  2024-03-31, then 27.99 from 2024-04-01.
* trade (customer C-TRADE): WIDGET 7.00, or 6.50 from ten units, until
  2024-03-31; then 7.50, or 7.00 from ten units, from 2024-04-01.

Every dated entry was entered with its last day as the end date and its
successor starting the day after. Two quotes are open: Q-000001 (C-TRADE,
ten widgets, sent) and Q-000002 (C-STD, one gadget, draft).
"""

import sys
from datetime import date

from workshop.catalog import PriceEntry, Product
from workshop.config import Clock
from workshop.customers import Customer
from workshop.inventory import Warehouse, receive_stock
from workshop.quotes import create_quote, send_quote
from workshop.store import Store
from workshop.tax import Region

START = date(2024, 3, 1)
JANUARY = date(2024, 1, 1)
LAST_DAY = date(2024, 3, 31)
NEXT_DAY = date(2024, 4, 1)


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

    def price(list_code, sku, unit_price, min_qty, valid_from, valid_to=None):
        store.catalog.add_price(
            list_code,
            PriceEntry(sku=sku, min_qty=min_qty, unit_price=unit_price,
                       valid_from=valid_from, valid_to=valid_to),
        )

    price("retail", "WIDGET", 1000, 1, JANUARY)
    price("retail", "TEA", 799, 1, JANUARY)
    price("retail", "GADGET", 2599, 1, JANUARY, LAST_DAY)
    price("retail", "GADGET", 2799, 1, NEXT_DAY)
    price("trade", "WIDGET", 700, 1, JANUARY, LAST_DAY)
    price("trade", "WIDGET", 650, 10, JANUARY, LAST_DAY)
    price("trade", "WIDGET", 750, 1, NEXT_DAY)
    price("trade", "WIDGET", 700, 10, NEXT_DAY)

    store.customers.add(Customer(id="C-STD", name="Customer C-STD", credit_limit=5000000))
    store.customers.add(
        Customer(id="C-TRADE", name="Customer C-TRADE", price_list="trade",
                 credit_limit=5000000)
    )
    receive_stock(store, "WIDGET", "MAIN", 200)
    receive_stock(store, "GADGET", "MAIN", 20)
    receive_stock(store, "TEA", "MAIN", 50)

    store.clock.set(date(2024, 3, 20))
    quote = create_quote(store, "C-TRADE", [("WIDGET", 10)])
    send_quote(store, quote.id)
    store.clock.set(date(2024, 3, 25))
    create_quote(store, "C-STD", [("GADGET", 1)])
    return store


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build().save(sys.argv[1])
