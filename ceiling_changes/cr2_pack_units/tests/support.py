"""Shared fixtures for the test suite."""

from datetime import date

from workshop.catalog import PriceEntry, Product
from workshop.config import Clock
from workshop.customers import Customer
from workshop.inventory import Warehouse, receive_stock
from workshop.invoicing import invoice_shipment
from workshop.orders import ship
from workshop.pricing import Promo
from workshop.store import Store
from workshop.tax import Region

START = date(2024, 3, 1)
PRICES_FROM = date(2024, 1, 1)

RATES = {"standard": 2000, "reduced": 500, "zero": 0}


def make_store(day=START):
    """A store with two warehouses, four regions, seven products, three customers.

    Retail prices: WIDGET 1000 (900 from 10, 800 from 50), GADGET 2599,
    BOOK 1500 (zero rated), TEA 799 (reduced), CABLE 199 (sold in fives),
    GIFT 5000 (not discountable, weightless). WIDGET-RED is a variant of
    WIDGET without prices of its own.
    """
    store = Store(Clock(day))
    store.inventory.add_warehouse(Warehouse(code="MAIN", priority=1))
    store.inventory.add_warehouse(Warehouse(code="EAST", priority=2))
    store.tax.add(Region(code="DOM", rates=dict(RATES)))
    store.tax.add(
        Region(
            code="DOC",
            rates={"standard": 825, "reduced": 500, "zero": 0},
            rounding="document",
        )
    )
    store.tax.add(Region(code="INC", rates=dict(RATES), prices_include_tax=True))
    store.tax.add(
        Region(
            code="INCDOC",
            rates=dict(RATES),
            prices_include_tax=True,
            rounding="document",
        )
    )
    add = store.catalog.add_product
    add(Product(sku="WIDGET", name="Widget", weight_grams=500, volume_cm3=1000,
                standard_cost=400))
    add(Product(sku="GADGET", name="Gadget", weight_grams=1200, volume_cm3=2000,
                standard_cost=1200))
    add(Product(sku="BOOK", name="Manual", tax_class="zero", weight_grams=300,
                volume_cm3=500, standard_cost=700))
    add(Product(sku="TEA", name="Tea", tax_class="reduced", weight_grams=100,
                volume_cm3=400, standard_cost=300))
    add(Product(sku="CABLE", name="Cable", quantity_step=5, weight_grams=20,
                volume_cm3=30, standard_cost=50))
    add(Product(sku="GIFT", name="Gift card", discountable=False,
                standard_cost=2500))
    add(Product(sku="WIDGET-RED", name="Red widget", weight_grams=500,
                volume_cm3=1000, standard_cost=400, parent_sku="WIDGET"))
    for sku, min_qty, price in (
        ("WIDGET", 1, 1000),
        ("WIDGET", 10, 900),
        ("WIDGET", 50, 800),
        ("GADGET", 1, 2599),
        ("BOOK", 1, 1500),
        ("TEA", 1, 799),
        ("CABLE", 1, 199),
        ("GIFT", 1, 5000),
    ):
        store.catalog.add_price(
            "retail",
            PriceEntry(sku=sku, min_qty=min_qty, unit_price=price,
                       valid_from=PRICES_FROM),
        )
    add_customer(store, "C-STD")
    add_customer(store, "C-SIL", tier="silver")
    add_customer(store, "C-GOLD", tier="gold")
    return store


def add_customer(store, customer_id, **fields):
    """Add a customer in region DOM with a 5,000.00 credit limit by default."""
    fields.setdefault("name", "Customer %s" % customer_id)
    fields.setdefault("credit_limit", 500000)
    return store.customers.add(Customer(id=customer_id, **fields))


def add_promo(store, code, kind="percent", value=1000, **fields):
    fields.setdefault("valid_from", PRICES_FROM)
    return store.promos.add(Promo(code=code, kind=kind, value=value, **fields))


def stock(store, sku, qty, warehouse="MAIN", cost=None):
    return receive_stock(store, sku, warehouse, qty, cost)


def ship_and_invoice(store, order_id, quantities, warehouse="MAIN"):
    """Ship ``{line_no: qty}`` from a warehouse and invoice the shipment."""
    shipment = ship(store, order_id, warehouse, quantities)
    return invoice_shipment(store, shipment.id)


def add_pack_products(store):
    """Three products that are also sold in packs.

    WASHER: singles in fours, pack of 12, 40 g, 10 cm3, cost 30; singles 100
    (90 from 24, 85 from 60); no pack price. FILTER: pack of 6, 900 g,
    3000 cm3, cost 450; singles 999; packs 5400 (5000 from 4 packs).
    FILTER-XL: variant of FILTER, pack of 4, no prices of its own.
    """
    add = store.catalog.add_product
    add(Product(sku="WASHER", name="Washer", quantity_step=4, weight_grams=40,
                volume_cm3=10, standard_cost=30, pack_size=12))
    add(Product(sku="FILTER", name="Filter", weight_grams=900, volume_cm3=3000,
                standard_cost=450, pack_size=6))
    add(Product(sku="FILTER-XL", name="Large filter", weight_grams=900,
                volume_cm3=3000, standard_cost=450, parent_sku="FILTER",
                pack_size=4))
    for sku, min_qty, price, unit in (
        ("WASHER", 1, 100, "each"),
        ("WASHER", 24, 90, "each"),
        ("WASHER", 60, 85, "each"),
        ("FILTER", 1, 999, "each"),
        ("FILTER", 1, 5400, "pack"),
        ("FILTER", 4, 5000, "pack"),
    ):
        store.catalog.add_price(
            "retail",
            PriceEntry(sku=sku, min_qty=min_qty, unit_price=price,
                       valid_from=PRICES_FROM, unit=unit),
        )
    return store
