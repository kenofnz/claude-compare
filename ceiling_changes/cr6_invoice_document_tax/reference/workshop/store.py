"""The store: all application state and its JSON persistence."""

import json
import os
from datetime import date

from .audit import AuditLog
from .catalog import Catalog
from .config import Config
from .customers import CustomerBook
from .errors import NotFoundError, SchemaError
from .money import prorate
from .inventory import Inventory
from .invoicing import CreditNote, Invoice, Payment
from .orders import Order, Shipment
from .pricing import PromoBook
from .quotes import Quote
from .returns import Return
from .serial import to_plain
from .tax import TaxTable

SCHEMA_VERSION = 3


def _migrate_1_to_2(data):
    """Version 1 kept one ``credit`` figure per customer and ``open`` orders."""
    for customer in data.get("customers", []):
        customer["account_credit"] = customer.pop("credit", 0)
        customer.setdefault("loyalty_credit", 0)
    for order in data.get("orders", []):
        if order.get("status") == "open":
            order["status"] = "confirmed"
    data["schema_version"] = 2
    return data


def _was_exempt(customer, placed_on):
    """R15 on the order date, from the customer record in the file."""
    if not customer.get("tax_exempt"):
        return False
    expiry = customer.get("exemption_expiry")
    return expiry is None or date.fromisoformat(placed_on) <= date.fromisoformat(expiry)


def _migrate_2_to_3(data):
    """Version 2 orders did not record how they were taxed or what was invoiced."""
    customers = {item["id"]: item for item in data.get("customers", [])}
    regions = {item["code"]: item for item in data.get("regions", [])}
    for order in data.get("orders", []):
        customer = customers[order["customer_id"]]
        region = regions[customer["region"]]
        exempt = _was_exempt(customer, order["placed_on"])
        order.setdefault("tax_exempt", exempt)
        order.setdefault("tax_document", region["rounding"] == "document" and not exempt)
        order.setdefault("tax_inclusive", region["prices_include_tax"])
        order.setdefault(
            "tax_rates",
            {
                tax_class: region["rates"][tax_class]
                for tax_class in sorted({line["tax_class"] for line in order["lines"]})
            },
        )
        for line in order["lines"]:
            line.setdefault(
                "tax_invoiced", prorate(line["tax"], line["qty_invoiced"], line["qty"])
            )
    data["schema_version"] = 3
    return data


MIGRATIONS = {1: _migrate_1_to_2, 2: _migrate_2_to_3}

_COLLECTIONS = (
    ("quotes", Quote, "id"),
    ("orders", Order, "id"),
    ("shipments", Shipment, "id"),
    ("invoices", Invoice, "number"),
    ("payments", Payment, "id"),
    ("credit_notes", CreditNote, "number"),
    ("returns", Return, "id"),
)


class Store:
    """Holds every record of one business and the clock it runs on."""

    def __init__(self, clock, config=None):
        self.clock = clock
        self.config = config if config is not None else Config()
        self.catalog = Catalog()
        self.customers = CustomerBook()
        self.promos = PromoBook()
        self.tax = TaxTable()
        self.inventory = Inventory()
        self.audit = AuditLog()
        self.sequences = {}
        self.quotes = {}
        self.orders = {}
        self.shipments = {}
        self.invoices = {}
        self.payments = {}
        self.credit_notes = {}
        self.returns = {}

    @property
    def today(self):
        return self.clock.today()

    def next_number(self, prefix, width=6):
        """Next gap-free number in the sequence named ``prefix``."""
        value = self.sequences.get(prefix, 0) + 1
        self.sequences[prefix] = value
        return "%s-%0*d" % (prefix, width, value)

    def log(self, kind, ref, **data):
        return self.audit.append(self.today, kind, ref, data)

    def _find(self, collection, key, label):
        try:
            return collection[key]
        except KeyError:
            raise NotFoundError("unknown %s %s" % (label, key))

    def quote(self, quote_id):
        return self._find(self.quotes, quote_id, "quote")

    def order(self, order_id):
        return self._find(self.orders, order_id, "order")

    def shipment(self, shipment_id):
        return self._find(self.shipments, shipment_id, "shipment")

    def invoice(self, number):
        return self._find(self.invoices, number, "invoice")

    def to_dict(self):
        data = {
            "schema_version": SCHEMA_VERSION,
            "config": to_plain(self.config),
            "sequences": dict(self.sequences),
            "catalog": self.catalog.to_dict(),
            "customers": self.customers.to_list(),
            "promos": self.promos.to_list(),
            "regions": self.tax.to_list(),
            "inventory": self.inventory.to_dict(),
            "audit": self.audit.to_list(),
        }
        for name, _, _ in _COLLECTIONS:
            data[name] = [to_plain(record) for record in getattr(self, name).values()]
        return data

    @classmethod
    def from_dict(cls, data, clock):
        """Rebuild a store from saved data, migrating older schema versions."""
        if not isinstance(data, dict):
            raise SchemaError("store file must hold a JSON object")
        version = data.get("schema_version")
        if isinstance(version, bool) or not isinstance(version, int):
            raise SchemaError("store file has no schema version")
        if version < 1 or version > SCHEMA_VERSION:
            raise SchemaError("unsupported schema version %s" % version)
        data = json.loads(json.dumps(data))
        while version < SCHEMA_VERSION:
            data = MIGRATIONS[version](data)
            version = data["schema_version"]
        try:
            store = cls(clock, Config.from_dict(data["config"]))
            store.sequences = dict(data["sequences"])
            store.catalog = Catalog.from_dict(data["catalog"])
            store.customers = CustomerBook.from_list(data["customers"])
            store.promos = PromoBook.from_list(data["promos"])
            store.tax = TaxTable.from_list(data["regions"])
            store.inventory = Inventory.from_dict(data["inventory"])
            store.audit = AuditLog.from_list(data["audit"])
            for name, record_type, key in _COLLECTIONS:
                records = [record_type.from_dict(item) for item in data[name]]
                setattr(
                    store, name, {getattr(record, key): record for record in records}
                )
        except KeyError as exc:
            raise SchemaError("store file is missing %s" % exc)
        return store

    def save(self, path):
        """Write the store atomically as deterministic JSON."""
        text = json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n"
        temporary = path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.replace(temporary, path)

    @classmethod
    def load(cls, path, clock):
        with open(path, "r", encoding="utf-8") as handle:
            try:
                data = json.load(handle)
            except ValueError:
                raise SchemaError("store file is not valid JSON")
        return cls.from_dict(data, clock)
