import json
import os
import tempfile
import unittest
from datetime import date

from workshop.config import Clock
from workshop.errors import IntegrityError, NotFoundError, SchemaError
from workshop.invoicing import record_payment
from workshop.orders import place_order
from workshop.quotes import accept_quote, convert_quote, create_quote, send_quote
from workshop.returns import create_return
from workshop.store import SCHEMA_VERSION, Store

from .support import START, add_promo, make_store, ship_and_invoice, stock


def busy_store():
    """A store that has been through quotes, orders, invoices and a return."""
    store = make_store()
    add_promo(store, "SAVE10", usage_limit=5, skus=["WIDGET"])
    stock(store, "WIDGET", 6, cost=390)
    stock(store, "TEA", 2, "EAST")
    quote = create_quote(store, "C-SIL", [("WIDGET", 2)], ["SAVE10"], hold_stock=True)
    send_quote(store, quote.id)
    accept_quote(store, quote.id)
    order = convert_quote(store, quote.id)
    invoice = ship_and_invoice(store, order.id, {1: 2})
    record_payment(store, "C-SIL", invoice.total + 100)
    store.clock.advance(2)
    create_return(store, invoice.number, {1: 1})
    place_order(store, "C-GOLD", [("TEA", 5), ("WIDGET", 1)])
    create_quote(store, "C-STD", [("WIDGET", 1)], hold_stock=True)
    return store


class StoreCase(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "store.json")

    def read(self):
        with open(self.path, encoding="utf-8") as handle:
            return handle.read()

    def write(self, data):
        with open(self.path, "w", encoding="utf-8") as handle:
            json.dump(data, handle)


class RoundTripTests(StoreCase):
    def test_r85_round_trip_preserves_everything(self):
        store = busy_store()
        store.save(self.path)
        loaded = Store.load(self.path, Clock(store.today))
        self.assertEqual(loaded.to_dict(), store.to_dict())
        self.assertEqual(loaded.today, store.today)
        self.assertEqual(
            {name: len(getattr(loaded, name)) for name in
             ("quotes", "orders", "shipments", "invoices", "payments",
              "credit_notes", "returns")},
            {"quotes": 2, "orders": 2, "shipments": 1, "invoices": 1, "payments": 1,
             "credit_notes": 1, "returns": 1},
        )

    def test_r85_saving_twice_is_byte_identical(self):
        store = busy_store()
        store.save(self.path)
        first = self.read()
        Store.load(self.path, Clock(store.today)).save(self.path)
        self.assertEqual(self.read(), first)
        self.assertEqual(busy_store().to_dict(), store.to_dict())

    def test_r85_file_format(self):
        store = busy_store()
        store.save(self.path)
        text = self.read()
        data = json.loads(text)
        self.assertEqual(data["schema_version"], SCHEMA_VERSION)
        self.assertEqual(SCHEMA_VERSION, 3)
        self.assertEqual(text, json.dumps(data, indent=2, sort_keys=True) + "\n")
        self.assertNotIn("clock", data)
        self.assertEqual(os.listdir(self.directory.name), ["store.json"])

    def test_r85_typed_fields_survive(self):
        store = busy_store()
        store.save(self.path)
        loaded = Store.load(self.path, Clock(store.today))
        invoice = loaded.invoices["INV-2024-0001"]
        self.assertEqual((invoice.issued_on, invoice.paid_on), (START, START))
        self.assertEqual(invoice.lines[0].qty_returned, 1)
        self.assertEqual(loaded.quotes["Q-000001"].current.valid_until, date(2024, 3, 31))
        self.assertEqual(loaded.customers.get("C-SIL").account_credit,
                         store.customers.get("C-SIL").account_credit)
        self.assertEqual(loaded.catalog.unit_price("WIDGET", 10, START), 900)
        self.assertEqual(loaded.inventory.reservations[-1].expires, date(2024, 3, 10))
        self.assertEqual(loaded.promos.get("SAVE10").used, 1)
        self.assertEqual(loaded.config, store.config)

    def test_r85_numbering_continues_after_load(self):
        store = busy_store()
        store.save(self.path)
        loaded = Store.load(self.path, Clock(store.today))
        stock(loaded, "WIDGET", 5)
        order = place_order(loaded, "C-STD", [("WIDGET", 1)])
        invoice = ship_and_invoice(loaded, order.id, {1: 1})
        self.assertEqual((order.id, invoice.number), ("SO-000003", "INV-2024-0002"))
        self.assertEqual(loaded.inventory.lots[-1].id, "LOT-000004")
        loaded.audit.verify()
        self.assertEqual(loaded.audit.events()[-1].seq, len(store.audit) + 4)

    def test_r85_loaded_store_behaves_like_the_original(self):
        store = busy_store()
        store.save(self.path)
        loaded = Store.load(self.path, Clock(store.today))
        for each in (store, loaded):
            stock(each, "TEA", 10)
            record_payment(each, "C-GOLD", 12345)
            each.clock.advance(1)
        self.assertEqual(loaded.to_dict(), store.to_dict())

    def test_r85_lookup_helpers(self):
        store = busy_store()
        self.assertEqual(store.order("SO-000001").customer_id, "C-SIL")
        self.assertEqual(store.invoice("INV-2024-0001").order_id, "SO-000001")
        self.assertEqual(store.shipment("SH-000001").order_id, "SO-000001")
        self.assertEqual(store.quote("Q-000002").customer_id, "C-STD")
        for lookup in (store.order, store.invoice, store.shipment, store.quote):
            with self.assertRaises(NotFoundError):
                lookup("MISSING")

    def test_r85_sequences_are_gap_free(self):
        store = make_store()
        self.assertEqual([store.next_number("SO") for _ in range(3)],
                         ["SO-000001", "SO-000002", "SO-000003"])
        self.assertEqual(store.next_number("INV-2024", 4), "INV-2024-0001")
        self.assertEqual(store.sequences, {"SO": 3, "INV-2024": 1})


class SchemaTests(StoreCase):
    def test_r86_newer_or_invalid_versions_rejected(self):
        data = busy_store().to_dict()
        for version in (SCHEMA_VERSION + 1, 0, -1, "2", None, True, 2.0):
            data["schema_version"] = version
            with self.assertRaises(SchemaError):
                Store.from_dict(data, Clock(START))
        del data["schema_version"]
        with self.assertRaises(SchemaError):
            Store.from_dict(data, Clock(START))

    def test_r86_not_json_or_not_an_object(self):
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write("{not json")
        with self.assertRaises(SchemaError):
            Store.load(self.path, Clock(START))
        self.write([1, 2, 3])
        with self.assertRaises(SchemaError):
            Store.load(self.path, Clock(START))

    def test_r86_missing_section(self):
        for section in ("orders", "config", "audit", "inventory", "sequences"):
            data = busy_store().to_dict()
            del data[section]
            with self.assertRaises(SchemaError):
                Store.from_dict(data, Clock(START))

    def test_r86_unknown_or_malformed_fields(self):
        data = busy_store().to_dict()
        data["orders"][0]["colour"] = "red"
        with self.assertRaises(SchemaError):
            Store.from_dict(data, Clock(START))
        data = busy_store().to_dict()
        data["invoices"][0]["issued_on"] = "March 1st"
        with self.assertRaises(SchemaError):
            Store.from_dict(data, Clock(START))
        data = busy_store().to_dict()
        del data["customers"][0]["name"]
        with self.assertRaises(SchemaError):
            Store.from_dict(data, Clock(START))

    def test_r86_version_1_is_migrated(self):
        data = busy_store().to_dict()
        data["schema_version"] = 1
        for customer in data["customers"]:
            customer["credit"] = customer.pop("account_credit") + 7
            del customer["loyalty_credit"]
        data["orders"][1]["status"] = "open"
        original = json.dumps(data, sort_keys=True)
        store = Store.from_dict(data, Clock(START))
        expected_credit = busy_store().customers.get("C-SIL").account_credit + 7
        self.assertEqual(store.customers.get("C-SIL").account_credit, expected_credit)
        self.assertEqual(store.customers.get("C-STD").account_credit, 7)
        self.assertEqual(store.customers.get("C-SIL").loyalty_credit, 0)
        self.assertEqual(store.orders["SO-000002"].status, "confirmed")
        self.assertEqual(store.orders["SO-000001"].status, "shipped")
        self.assertEqual(store.to_dict()["schema_version"], 3)
        self.assertEqual(json.dumps(data, sort_keys=True), original)

    def test_r86_version_1_without_credit_field(self):
        data = make_store().to_dict()
        data["schema_version"] = 1
        for customer in data["customers"]:
            del customer["account_credit"]
            del customer["loyalty_credit"]
        store = Store.from_dict(data, Clock(START))
        self.assertEqual(store.customers.get("C-STD").account_credit, 0)
        self.assertEqual(store.customers.get("C-STD").loyalty_credit, 0)

    def test_r83_r86_tampered_audit_log_rejected(self):
        store = busy_store()
        store.save(self.path)
        data = json.loads(self.read())
        data["audit"][3]["data"]["total"] = 1
        self.write(data)
        with self.assertRaises(IntegrityError):
            Store.load(self.path, Clock(START))
        data = json.loads(json.dumps(store.to_dict()))
        del data["audit"][0]
        with self.assertRaises(IntegrityError):
            Store.from_dict(data, Clock(START))


if __name__ == "__main__":
    unittest.main()
