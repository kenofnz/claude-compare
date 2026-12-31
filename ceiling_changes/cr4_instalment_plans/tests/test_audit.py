import dataclasses
import unittest
from datetime import date

from workshop.audit import AuditLog
from workshop.errors import IntegrityError, QuoteExpiredError, ValidationError
from workshop.inventory import adjust_stock, expire_reservations, transfer_stock
from workshop.invoicing import record_payment
from workshop.orders import cancel, place_order, release_hold
from workshop.quotes import (
    accept_quote,
    convert_quote,
    create_quote,
    reject_quote,
    revise_quote,
    send_quote,
)
from workshop.returns import create_return

from .support import START, add_customer, make_store, ship_and_invoice, stock


def sample_log():
    log = AuditLog()
    log.append(START, "order.placed", "SO-000001", {"total": 3000})
    log.append(START, "order.shipped", "SO-000001", {"units": 2})
    log.append(date(2024, 3, 2), "invoice.issued", "INV-2024-0001", {"total": 3000})
    return log


class AuditLogTests(unittest.TestCase):
    def test_r83_sequence_numbers_are_contiguous(self):
        log = sample_log()
        self.assertEqual([event.seq for event in log.events()], [1, 2, 3])
        self.assertEqual(len(log), 3)

    def test_r83_hash_chain_links_events(self):
        first, second, third = sample_log().events()
        self.assertEqual(first.prev_hash, "")
        self.assertEqual(second.prev_hash, first.hash)
        self.assertEqual(third.prev_hash, second.hash)
        self.assertEqual(len(first.hash), 64)
        self.assertEqual(len({first.hash, second.hash, third.hash}), 3)

    def test_r83_hashes_are_deterministic(self):
        self.assertEqual(sample_log().to_list(), sample_log().to_list())
        other = AuditLog()
        other.append(START, "order.placed", "SO-000001", {"total": 3001})
        self.assertNotEqual(other.events()[0].hash, sample_log().events()[0].hash)

    def test_r83_events_are_immutable(self):
        log = sample_log()
        event = log.events()[0]
        with self.assertRaises(dataclasses.FrozenInstanceError):
            event.kind = "order.cancelled"
        self.assertIsInstance(log.events(), tuple)
        self.assertFalse(hasattr(log, "remove"))

    def test_r83_data_is_copied_on_append(self):
        log = AuditLog()
        data = {"items": [1, 2]}
        log.append(START, "x.y", "REF", data)
        data["items"].append(3)
        self.assertEqual(log.events()[0].data, {"items": [1, 2]})
        log.verify()

    def test_r83_verify_detects_altered_data(self):
        log = sample_log()
        log.events()[1].data["units"] = 20
        with self.assertRaises(IntegrityError):
            log.verify()

    def test_r83_verify_detects_removed_or_reordered_events(self):
        items = sample_log().to_list()
        for broken in (items[1:], [items[0], items[2]], [items[1], items[0], items[2]]):
            with self.assertRaises(IntegrityError):
                AuditLog.from_list(broken)
        self.assertEqual(len(AuditLog.from_list(items)), 3)
        self.assertEqual(len(AuditLog.from_list([])), 0)

    def test_r83_verify_detects_edited_fields(self):
        for field, value in (("kind", "order.cancelled"), ("ref", "SO-000002"),
                             ("on", "2024-03-09"), ("hash", "0" * 64),
                             ("prev_hash", "abc")):
            items = sample_log().to_list()
            items[1][field] = value
            with self.assertRaises(IntegrityError):
                AuditLog.from_list(items)
        items = sample_log().to_list()
        del items[0]["kind"]
        with self.assertRaises(IntegrityError):
            AuditLog.from_list(items)

    def test_r83_event_needs_kind_and_reference(self):
        log = AuditLog()
        with self.assertRaises(ValidationError):
            log.append(START, "", "REF")
        with self.assertRaises(ValidationError):
            log.append(START, "x.y", "")
        with self.assertRaises(ValidationError):
            log.append(START, "x.y", "REF", {"when": START})
        self.assertEqual(len(log), 0)

    def test_r83_filter_by_kind_and_reference(self):
        log = sample_log()
        self.assertEqual([e.seq for e in log.events(kind="order.shipped")], [2])
        self.assertEqual([e.seq for e in log.events(ref="SO-000001")], [1, 2])
        self.assertEqual(log.kinds(ref="INV-2024-0001"), ["invoice.issued"])
        self.assertEqual(log.events(kind="order.placed", ref="INV-2024-0001"), ())


class EventKindTests(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.audit = self.store.audit

    def test_r84_order_to_cash_events(self):
        stock(self.store, "WIDGET", 3)
        order = place_order(self.store, "C-GOLD", [("WIDGET", 2)])
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        record_payment(self.store, "C-GOLD", invoice.total)
        create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(
            self.audit.kinds(),
            ["stock.received", "order.placed", "order.shipped", "invoice.issued",
             "payment.recorded", "invoice.paid", "loyalty.adjusted",
             "credit_note.issued", "loyalty.adjusted", "return.created",
             "stock.received"],
        )
        self.assertEqual(
            [event.ref for event in self.audit.events()],
            ["LOT-000001", order.id, order.id, invoice.number, "PAY-000001",
             invoice.number, invoice.number, "CN-2024-0001", invoice.number,
             "RET-000001", "LOT-000002"],
        )
        self.audit.verify()

    def test_r84_quote_events(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 1)])
        revise_quote(self.store, quote.id, [("WIDGET", 2)])
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        order = convert_quote(self.store, quote.id)
        other = create_quote(self.store, "C-STD", [("WIDGET", 1)])
        send_quote(self.store, other.id)
        reject_quote(self.store, other.id)
        self.assertEqual(
            self.audit.kinds(ref=quote.id),
            ["quote.created", "quote.revised", "quote.sent", "quote.accepted",
             "quote.converted"],
        )
        self.assertEqual(self.audit.kinds(ref=other.id),
                         ["quote.created", "quote.sent", "quote.rejected"])
        self.assertEqual(self.audit.events(kind="quote.converted")[0].data,
                         {"order": order.id})

    def test_r84_stock_and_hold_events(self):
        add_customer(self.store, "C-LOW", credit_limit=0)
        stock(self.store, "WIDGET", 4)
        adjust_stock(self.store, "WIDGET", "MAIN", -1)
        transfer_stock(self.store, "WIDGET", "MAIN", "EAST", 1)
        quote = create_quote(self.store, "C-STD", [("WIDGET", 1)], hold_stock=True)
        order = place_order(self.store, "C-LOW", [("WIDGET", 1)])
        release_hold(self.store, order.id)
        cancel(self.store, order.id)
        self.store.clock.advance(8)
        expire_reservations(self.store)
        self.assertEqual(
            self.audit.kinds(),
            ["stock.received", "stock.adjusted", "stock.transferred", "quote.created",
             "order.placed", "order.held", "order.released", "order.cancelled",
             "reservation.expired"],
        )
        self.assertEqual(self.audit.events(kind="reservation.expired")[0].ref, quote.id)
        self.assertEqual(self.audit.events(kind="stock.adjusted")[0].data,
                         {"delta": -1, "warehouse": "MAIN"})

    def test_r84_failed_operations_log_nothing(self):
        stock(self.store, "WIDGET", 1)
        before = len(self.audit)
        for call in (
            lambda: place_order(self.store, "C-STD", [("CABLE", 1)]),
            lambda: adjust_stock(self.store, "WIDGET", "MAIN", -2),
            lambda: transfer_stock(self.store, "WIDGET", "MAIN", "EAST", 2),
            lambda: record_payment(self.store, "C-STD", 0),
            lambda: send_quote(self.store, "Q-000009"),
        ):
            with self.assertRaises(Exception):
                call()
        self.assertEqual(len(self.audit), before)

    def test_r47_r84_expiry_on_failed_accept_is_logged(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 1)])
        send_quote(self.store, quote.id)
        self.store.clock.advance(31)
        with self.assertRaises(QuoteExpiredError):
            accept_quote(self.store, quote.id)
        self.assertEqual(self.audit.kinds(ref=quote.id),
                         ["quote.created", "quote.sent", "quote.expired"])
        self.assertEqual(self.audit.events()[-1].on, date(2024, 4, 1))


if __name__ == "__main__":
    unittest.main()
