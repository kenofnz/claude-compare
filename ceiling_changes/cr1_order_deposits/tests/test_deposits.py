"""Order deposits: taking, holding, applying, refunding and requiring them."""

import json
import os
import tempfile
import unittest
from datetime import date

from workshop.config import Clock
from workshop.customers import Customer, credit_exposure
from workshop.errors import (
    InvalidStateError,
    MoneyError,
    NotFoundError,
    ValidationError,
)
from workshop.invoicing import (
    apply_account_credit,
    deposit_status,
    invoice_shipment,
    record_deposit,
    record_payment,
)
from workshop.orders import cancel, place_order, ship, ship_available
from workshop.quotes import accept_quote, convert_quote, create_quote, send_quote
from workshop.reports import aged_receivables, sales_by_period
from workshop.store import SCHEMA_VERSION, Store

from .support import START, add_customer, make_store, ship_and_invoice, stock

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "store_v2.json")
FIXTURE_DAY = date(2024, 3, 3)


def status(required=0, received=0, applied=0, refunded=0, held=0):
    return {"required": required, "received": received, "applied": applied,
            "refunded": refunded, "held": held}


class DepositCase(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        stock(self.store, "WIDGET", 30)
        stock(self.store, "GADGET", 6)

    def widgets(self, qty=2, customer="C-STD"):
        """WIDGET x 2 for C-STD totals 3000; x 4 totals 5880."""
        return place_order(self.store, customer, [("WIDGET", qty)])

    def gadgets(self, customer="C-STD"):
        """GADGET x 3 totals 10436 and bills 3479, 3478, 3479 one unit at a time."""
        return place_order(self.store, customer, [("GADGET", 3)])

    def kinds(self, ref):
        return self.store.audit.kinds(ref=ref)


class TakingDepositTests(DepositCase):
    def test_r92_deposit_is_recorded_as_a_payment(self):
        order = self.widgets()
        payment = record_deposit(self.store, order.id, 1000)
        self.assertIs(self.store.payments["PAY-000001"], payment)
        self.assertEqual(
            (payment.id, payment.customer_id, payment.amount, payment.received_on,
             payment.method, payment.allocations, payment.to_credit),
            ("PAY-000001", "C-STD", 1000, START, "deposit", [], 0),
        )
        self.assertEqual(deposit_status(self.store, order.id),
                         status(received=1000, held=1000))
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 0)

    def test_r92_amount_must_be_a_positive_integer(self):
        order = self.widgets()
        for amount in (0, -5):
            with self.assertRaises(ValidationError):
                record_deposit(self.store, order.id, amount)
        for amount in (10.0, "10", True, None):
            with self.assertRaises(MoneyError):
                record_deposit(self.store, order.id, amount)
        self.assertEqual(self.store.payments, {})
        self.assertNotIn("PAY", self.store.sequences)

    def test_r92_deposit_may_reach_but_not_exceed_the_order_value(self):
        order = self.widgets()
        with self.assertRaises(ValidationError):
            record_deposit(self.store, order.id, 3001)
        record_deposit(self.store, order.id, 3000)
        with self.assertRaises(ValidationError):
            record_deposit(self.store, order.id, 1)
        self.assertEqual(deposit_status(self.store, order.id)["held"], 3000)

    def test_r92_limit_counts_deposit_already_held(self):
        order = self.widgets()
        record_deposit(self.store, order.id, 2000)
        with self.assertRaises(ValidationError):
            record_deposit(self.store, order.id, 1001)
        record_deposit(self.store, order.id, 1000)
        self.assertEqual(deposit_status(self.store, order.id),
                         status(received=3000, held=3000))

    def test_r92_limit_shrinks_as_the_order_is_invoiced(self):
        order = self.gadgets()
        ship_and_invoice(self.store, order.id, {1: 1})
        with self.assertRaises(ValidationError):
            record_deposit(self.store, order.id, 6958)
        record_deposit(self.store, order.id, 6957)
        self.assertEqual(deposit_status(self.store, order.id)["held"], 6957)

    def test_r92_shipped_but_uninvoiced_quantity_still_counts(self):
        order = self.gadgets()
        ship(self.store, order.id, "MAIN", {1: 1})
        record_deposit(self.store, order.id, 10436)
        self.assertEqual(deposit_status(self.store, order.id)["held"], 10436)

    def test_r92_applied_deposit_frees_no_extra_room(self):
        order = self.gadgets()
        record_deposit(self.store, order.id, 5000)
        ship_and_invoice(self.store, order.id, {1: 1})
        # 6957 left to bill, 1521 still held
        with self.assertRaises(ValidationError):
            record_deposit(self.store, order.id, 5437)
        record_deposit(self.store, order.id, 5436)
        self.assertEqual(deposit_status(self.store, order.id),
                         status(received=10436, applied=3479, held=6957))

    def test_r92_only_open_or_held_orders_take_deposits(self):
        shipped = self.widgets()
        ship(self.store, shipped.id, "MAIN", {1: 2})
        cancelled = self.widgets()
        cancel(self.store, cancelled.id)
        closed = self.gadgets()
        ship(self.store, closed.id, "MAIN", {1: 1})
        cancel(self.store, closed.id)
        self.assertEqual((shipped.status, cancelled.status, closed.status),
                         ("shipped", "cancelled", "closed"))
        for order in (shipped, cancelled, closed):
            with self.assertRaises(InvalidStateError):
                record_deposit(self.store, order.id, 100)
        with self.assertRaises(NotFoundError):
            record_deposit(self.store, "SO-000099", 100)
        self.assertEqual(self.store.payments, {})

    def test_r92_partially_shipped_order_takes_a_deposit(self):
        order = self.gadgets()
        ship(self.store, order.id, "MAIN", {1: 1})
        self.assertEqual(order.status, "partially_shipped")
        record_deposit(self.store, order.id, 500)
        self.assertEqual(deposit_status(self.store, order.id)["held"], 500)

    def test_r92_on_hold_order_takes_a_deposit_up_to_its_total(self):
        add_customer(self.store, "C-LOW", credit_limit=1000)
        order = self.widgets(5, "C-LOW")
        self.assertEqual((order.status, order.total), ("on_hold", 7080))
        with self.assertRaises(ValidationError):
            record_deposit(self.store, order.id, 7081)
        record_deposit(self.store, order.id, 500)
        self.assertEqual(order.status, "on_hold")
        self.assertEqual(deposit_status(self.store, order.id)["held"], 500)

    def test_r84_r92_events(self):
        order = self.widgets()
        payment = record_deposit(self.store, order.id, 1000)
        self.assertEqual(self.kinds(order.id), ["order.placed", "deposit.received"])
        self.assertEqual(self.kinds(payment.id), ["payment.recorded"])
        self.store.audit.verify()

    def test_r92_failed_deposit_changes_nothing(self):
        order = self.widgets()
        record_deposit(self.store, order.id, 1000)
        before = json.dumps(self.store.to_dict(), sort_keys=True)
        with self.assertRaises(ValidationError):
            record_deposit(self.store, order.id, 2001)
        with self.assertRaises(MoneyError):
            record_deposit(self.store, order.id, 1.5)
        self.assertEqual(json.dumps(self.store.to_dict(), sort_keys=True), before)

    def test_r93_status_of_order_without_deposit_and_unknown_order(self):
        order = self.widgets()
        self.assertEqual(deposit_status(self.store, order.id), status())
        with self.assertRaises(NotFoundError):
            deposit_status(self.store, "SO-000099")

    def test_r71_r92_deposits_share_the_payment_sequence(self):
        order = self.widgets()
        cash = record_payment(self.store, "C-STD", 700)
        first = record_deposit(self.store, order.id, 100)
        second = record_deposit(self.store, order.id, 200)
        self.assertEqual((cash.id, first.id, second.id),
                         ("PAY-000001", "PAY-000002", "PAY-000003"))
        self.assertEqual(deposit_status(self.store, order.id),
                         status(received=300, held=300))
        self.assertEqual((cash.method, cash.to_credit), ("cash", 700))


class ExposureTests(DepositCase):
    def setUp(self):
        super().setUp()
        add_customer(self.store, "C-LIM", credit_limit=6000)
        add_customer(self.store, "C-LOW", credit_limit=1000)

    def test_r16_held_deposit_reduces_exposure(self):
        order = self.widgets()
        self.assertEqual(credit_exposure(self.store, "C-STD"), 3000)
        record_deposit(self.store, order.id, 1000)
        self.assertEqual(credit_exposure(self.store, "C-STD"), 2000)
        self.assertEqual(credit_exposure(self.store, "C-GOLD"), 0)

    def test_r16_applying_a_deposit_leaves_exposure_unchanged(self):
        order = self.gadgets()
        record_deposit(self.store, order.id, 5000)
        self.assertEqual(credit_exposure(self.store, "C-STD"), 5436)
        for qty in (1, 1, 1):
            ship_and_invoice(self.store, order.id, {1: qty})
            self.assertEqual(credit_exposure(self.store, "C-STD"), 5436)

    def test_r16_deposit_on_a_held_order_makes_exposure_negative(self):
        order = self.widgets(5, "C-LOW")
        record_deposit(self.store, order.id, 500)
        self.assertEqual(order.status, "on_hold")
        self.assertEqual(credit_exposure(self.store, "C-LOW"), -500)

    def test_r54_deposit_releases_the_held_order_at_the_limit(self):
        order = self.widgets(5, "C-LOW")
        record_deposit(self.store, order.id, 6079)
        self.assertEqual(order.status, "on_hold")
        self.assertEqual(self.store.inventory.reserved_for(order.id), 0)
        record_deposit(self.store, order.id, 1)
        self.assertEqual(order.status, "confirmed")
        self.assertEqual(self.store.inventory.reserved_for(order.id), 5)
        self.assertEqual(credit_exposure(self.store, "C-LOW"), 1000)
        self.assertEqual(self.kinds(order.id)[-2:], ["deposit.received", "order.released"])

    def test_r54_deposit_on_one_order_releases_another(self):
        first = self.widgets(4, "C-LIM")
        second = self.widgets(2, "C-LIM")
        self.assertEqual((first.status, second.status), ("confirmed", "on_hold"))
        record_deposit(self.store, first.id, 2879)
        self.assertEqual(second.status, "on_hold")
        record_deposit(self.store, first.id, 1)
        self.assertEqual(second.status, "confirmed")
        self.assertEqual(credit_exposure(self.store, "C-LIM"), 6000)

    def test_r53_new_order_credit_check_sees_deposits(self):
        first = self.widgets(4, "C-LIM")
        record_deposit(self.store, first.id, 2880)
        second = self.widgets(2, "C-LIM")
        self.assertEqual(second.status, "confirmed")
        third = place_order(self.store, "C-LIM", [("CABLE", 5)])
        self.assertEqual(third.status, "on_hold")

    def test_r16_refunded_deposit_counts_once_as_account_credit(self):
        order = self.widgets(4, "C-LIM")
        record_deposit(self.store, order.id, 2000)
        cancel(self.store, order.id)
        self.assertEqual(credit_exposure(self.store, "C-LIM"), -2000)
        self.assertEqual(self.store.customers.get("C-LIM").account_credit, 2000)


class ApplicationTests(DepositCase):
    def test_r94_deposit_is_applied_to_the_invoice(self):
        order = self.widgets()
        payment = record_deposit(self.store, order.id, 1000)
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual((invoice.total, invoice.paid, invoice.balance, invoice.status),
                         (3000, 1000, 2000, "open"))
        self.assertEqual(payment.allocations, [[invoice.number, 1000]])
        self.assertEqual(payment.to_credit, 0)
        self.assertEqual(deposit_status(self.store, order.id),
                         status(received=1000, applied=1000))
        self.assertEqual(list(self.store.payments), ["PAY-000001"])
        self.assertEqual(self.kinds(invoice.number), ["invoice.issued", "deposit.applied"])

    def test_r69_r94_deposit_covering_the_invoice_settles_it(self):
        order = self.widgets()
        record_deposit(self.store, order.id, 3000)
        self.store.clock.advance(4)
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual((invoice.status, invoice.balance, invoice.paid_on),
                         ("paid", 0, date(2024, 3, 5)))
        self.assertEqual(self.kinds(invoice.number),
                         ["invoice.issued", "deposit.applied", "invoice.paid"])

    def test_r94_no_deposit_no_event(self):
        order = self.widgets()
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual(self.kinds(invoice.number), ["invoice.issued"])
        self.assertEqual(invoice.paid, 0)

    def test_r70_r94_deposit_is_used_before_account_credit(self):
        record_payment(self.store, "C-STD", 500)
        order = self.widgets()
        deposit = record_deposit(self.store, order.id, 2800)
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual((invoice.paid, invoice.status), (3000, "paid"))
        self.assertEqual(deposit.allocations, [[invoice.number, 2800]])
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 300)
        credit = self.store.payments["PAY-000003"]
        self.assertEqual((credit.method, credit.amount, credit.allocations),
                         ("account_credit", 200, [[invoice.number, 200]]))

    def test_r94_partial_shipments_use_the_deposit_as_early_as_possible(self):
        order = self.gadgets()
        payment = record_deposit(self.store, order.id, 5000)
        first = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((first.total, first.paid, first.status), (3479, 3479, "paid"))
        self.assertEqual(deposit_status(self.store, order.id)["held"], 1521)
        second = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((second.total, second.paid, second.balance), (3478, 1521, 1957))
        third = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((third.total, third.paid, third.balance), (3479, 0, 3479))
        self.assertEqual(payment.allocations,
                         [[first.number, 3479], [second.number, 1521]])
        self.assertEqual(deposit_status(self.store, order.id),
                         status(received=5000, applied=5000))
        self.assertEqual(self.kinds(third.number), ["invoice.issued"])

    def test_r94_a_single_cent_left_over_is_applied_to_the_next_invoice(self):
        order = self.gadgets()
        payment = record_deposit(self.store, order.id, 3480)
        first = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual(deposit_status(self.store, order.id)["held"], 1)
        second = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((second.paid, second.balance), (1, 3477))
        self.assertEqual(payment.allocations, [[first.number, 3479], [second.number, 1]])
        self.assertEqual(self.kinds(second.number), ["invoice.issued", "deposit.applied"])

    def test_r94_oldest_deposit_is_used_first(self):
        order = self.gadgets()
        older = record_deposit(self.store, order.id, 2000)
        newer = record_deposit(self.store, order.id, 3000)
        first = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual(older.allocations, [[first.number, 2000]])
        self.assertEqual(newer.allocations, [[first.number, 1479]])
        second = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual(older.allocations, [[first.number, 2000]])
        self.assertEqual(newer.allocations,
                         [[first.number, 1479], [second.number, 1521]])

    def test_r94_deposit_belongs_to_its_order_only(self):
        with_deposit = self.widgets()
        without = self.widgets()
        record_deposit(self.store, with_deposit.id, 1000)
        invoice = ship_and_invoice(self.store, without.id, {1: 2})
        self.assertEqual((invoice.paid, invoice.balance), (0, 3000))
        self.assertEqual(deposit_status(self.store, with_deposit.id)["held"], 1000)
        self.assertEqual(deposit_status(self.store, without.id), status())
        self.assertEqual(credit_exposure(self.store, "C-STD"), 5000)

    def test_r74_r94_invoice_settled_by_deposit_earns_loyalty(self):
        order = self.widgets(2, "C-GOLD")
        self.assertEqual(order.total, 2760)
        record_deposit(self.store, order.id, 2760)
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual(invoice.status, "paid")
        self.assertEqual(self.store.customers.get("C-GOLD").loyalty_credit, 36)

    def test_r71_r94_cash_pays_what_the_deposit_left(self):
        order = self.widgets()
        record_deposit(self.store, order.id, 1000)
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        cash = record_payment(self.store, "C-STD", 2500)
        self.assertEqual((cash.allocations, cash.to_credit),
                         ([[invoice.number, 2000]], 500))
        self.assertEqual((invoice.status, invoice.paid), ("paid", 3000))

    def test_r94_invoicing_later_than_shipping_still_applies(self):
        order = self.widgets()
        shipment = ship(self.store, order.id, "MAIN", {1: 2})
        self.assertEqual(order.status, "shipped")
        with self.assertRaises(InvalidStateError):
            record_deposit(self.store, order.id, 100)
        self.assertEqual(invoice_shipment(self.store, shipment.id).paid, 0)


class RefundTests(DepositCase):
    def test_r95_cancelling_moves_the_deposit_to_account_credit(self):
        order = self.widgets()
        payment = record_deposit(self.store, order.id, 1200)
        cancel(self.store, order.id)
        customer = self.store.customers.get("C-STD")
        self.assertEqual(customer.account_credit, 1200)
        self.assertEqual((payment.allocations, payment.to_credit), ([], 1200))
        self.assertEqual(deposit_status(self.store, order.id),
                         status(received=1200, refunded=1200))
        self.assertEqual(self.kinds(order.id),
                         ["order.placed", "deposit.received", "order.cancelled",
                          "deposit.refunded"])
        self.assertEqual(credit_exposure(self.store, "C-STD"), -1200)

    def test_r95_no_deposit_no_refund_event(self):
        order = self.widgets()
        cancel(self.store, order.id)
        self.assertEqual(self.kinds(order.id), ["order.placed", "order.cancelled"])
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 0)

    def test_r95_closing_refunds_only_what_was_not_applied(self):
        order = self.gadgets()
        payment = record_deposit(self.store, order.id, 5000)
        invoice = ship_and_invoice(self.store, order.id, {1: 1})
        cancel(self.store, order.id)
        self.assertEqual(order.status, "closed")
        self.assertEqual((payment.allocations, payment.to_credit),
                         ([[invoice.number, 3479]], 1521))
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 1521)
        self.assertEqual(deposit_status(self.store, order.id),
                         status(received=5000, applied=3479, refunded=1521))

    def test_r95_fully_applied_deposit_is_not_refunded(self):
        order = self.gadgets()
        record_deposit(self.store, order.id, 3000)
        ship_and_invoice(self.store, order.id, {1: 1})
        cancel(self.store, order.id)
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 0)
        self.assertNotIn("deposit.refunded", self.kinds(order.id))

    def test_r95_each_deposit_records_its_own_refund(self):
        order = self.gadgets()
        older = record_deposit(self.store, order.id, 3000)
        newer = record_deposit(self.store, order.id, 1000)
        ship_and_invoice(self.store, order.id, {1: 1})
        cancel(self.store, order.id)
        self.assertEqual((older.to_credit, newer.to_credit), (0, 521))
        self.assertEqual(self.kinds(order.id).count("deposit.refunded"), 1)

    def test_r95_cancelling_a_held_order_refunds_its_deposit(self):
        add_customer(self.store, "C-LOW", credit_limit=1000)
        order = self.widgets(5, "C-LOW")
        record_deposit(self.store, order.id, 900)
        cancel(self.store, order.id)
        self.assertEqual(order.status, "cancelled")
        self.assertEqual(self.store.customers.get("C-LOW").account_credit, 900)

    def test_r70_r95_refund_is_not_applied_to_open_invoices_by_itself(self):
        billed = self.widgets()
        invoice = ship_and_invoice(self.store, billed.id, {1: 2})
        other = self.widgets()
        record_deposit(self.store, other.id, 1200)
        cancel(self.store, other.id)
        self.assertEqual(invoice.balance, 3000)
        apply_account_credit(self.store, "C-STD")
        self.assertEqual(invoice.balance, 1800)
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 0)

    def test_r70_r95_shipment_invoiced_after_closing_uses_account_credit(self):
        order = self.gadgets()
        record_deposit(self.store, order.id, 5000)
        shipment = ship(self.store, order.id, "MAIN", {1: 1})
        cancel(self.store, order.id)
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 5000)
        invoice = invoice_shipment(self.store, shipment.id)
        self.assertEqual((invoice.total, invoice.status), (3479, "paid"))
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 1521)
        self.assertEqual(deposit_status(self.store, order.id),
                         status(received=5000, refunded=5000))
        self.assertNotIn("deposit.applied", self.kinds(invoice.number))


class RequiredDepositTests(DepositCase):
    def setUp(self):
        super().setUp()
        add_customer(self.store, "C-DEP", deposit_bps=2500)

    def test_r91_rate_must_be_between_0_and_10000(self):
        for rate in (-1, 10001, 2.5, True, "2500", None):
            with self.assertRaises(ValidationError):
                self.store.customers.add(
                    Customer(id="C-BAD", name="Bad", deposit_bps=rate))
        self.store.customers.add(Customer(id="C-ZERO", name="Zero", deposit_bps=0))
        self.store.customers.add(Customer(id="C-FULL", name="Full", deposit_bps=10000))
        self.assertEqual(Customer(id="C-NEW", name="New").deposit_bps, 0)

    def test_r91_required_deposit_is_a_share_of_the_order_total(self):
        order = place_order(self.store, "C-DEP", [("GADGET", 1)])
        self.assertEqual(order.total, 4199)
        self.assertEqual(deposit_status(self.store, order.id), status(required=1050))
        plain = self.widgets()
        self.assertEqual(deposit_status(self.store, plain.id)["required"], 0)

    def test_r91_requirement_is_fixed_when_the_order_is_created(self):
        order = self.widgets(2, "C-DEP")
        self.assertEqual(deposit_status(self.store, order.id)["required"], 750)
        self.store.customers.get("C-DEP").deposit_bps = 5000
        self.assertEqual(deposit_status(self.store, order.id)["required"], 750)
        later = self.widgets(2, "C-DEP")
        self.assertEqual(deposit_status(self.store, later.id)["required"], 1500)

    def test_r91_full_prepayment_customer(self):
        add_customer(self.store, "C-FULL", deposit_bps=10000)
        order = self.widgets(2, "C-FULL")
        self.assertEqual(deposit_status(self.store, order.id)["required"], 3000)

    def test_r91_held_order_has_a_requirement_too(self):
        add_customer(self.store, "C-LOWDEP", credit_limit=1000, deposit_bps=1000)
        order = self.widgets(5, "C-LOWDEP")
        self.assertEqual(order.status, "on_hold")
        self.assertEqual(deposit_status(self.store, order.id)["required"], 708)

    def test_r50_r91_converted_quote_uses_the_rate_of_the_conversion_day(self):
        quote = create_quote(self.store, "C-DEP", [("WIDGET", 2)])
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        self.store.customers.get("C-DEP").deposit_bps = 4000
        self.store.clock.advance(3)
        order = convert_quote(self.store, quote.id)
        self.assertEqual(deposit_status(self.store, order.id)["required"], 1200)

    def test_r96_order_cannot_ship_before_the_deposit_is_received(self):
        order = self.widgets(2, "C-DEP")
        for attempt in (lambda: ship(self.store, order.id, "MAIN", {1: 2}),
                        lambda: ship_available(self.store, order.id)):
            with self.assertRaises(InvalidStateError):
                attempt()
        record_deposit(self.store, order.id, 749)
        with self.assertRaises(InvalidStateError):
            ship_available(self.store, order.id)
        self.assertEqual((order.status, self.store.shipments), ("confirmed", {}))
        record_deposit(self.store, order.id, 1)
        self.assertEqual(len(ship_available(self.store, order.id)), 1)
        self.assertEqual(order.status, "shipped")

    def test_r96_blocked_shipment_changes_nothing(self):
        order = self.widgets(2, "C-DEP")
        before = json.dumps(self.store.to_dict(), sort_keys=True)
        with self.assertRaises(InvalidStateError):
            ship(self.store, order.id, "MAIN", {1: 1})
        self.assertEqual(json.dumps(self.store.to_dict(), sort_keys=True), before)

    def test_r96_requirement_stays_met_after_the_deposit_is_applied(self):
        order = self.gadgets("C-DEP")
        self.assertEqual(deposit_status(self.store, order.id)["required"], 2609)
        record_deposit(self.store, order.id, 2609)
        first = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((first.paid, first.balance), (2609, 870))
        self.assertEqual(deposit_status(self.store, order.id),
                         status(required=2609, received=2609, applied=2609))
        second = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual((second.total, second.paid, order.status), (6957, 0, "shipped"))

    def test_r96_several_deposits_add_up_to_the_requirement(self):
        order = self.widgets(2, "C-DEP")
        record_deposit(self.store, order.id, 400)
        record_deposit(self.store, order.id, 350)
        self.assertEqual(ship(self.store, order.id, "MAIN", {1: 1}).id, "SH-000001")

    def test_r96_deposit_may_exceed_the_requirement(self):
        order = self.widgets(2, "C-DEP")
        record_deposit(self.store, order.id, 3000)
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual(invoice.status, "paid")


class AgingReportTests(DepositCase):
    def row(self, customer, **amounts):
        row = {"customer": customer, "current": 0, "d1_30": 0, "d31_60": 0,
               "d61_90": 0, "over_90": 0, "total": 0, "deposits": 0}
        row.update(amounts)
        return row

    def test_r87_row_for_a_customer_with_only_a_deposit(self):
        order = self.widgets()
        self.assertEqual(aged_receivables(self.store), [])
        record_deposit(self.store, order.id, 1000)
        self.assertEqual(aged_receivables(self.store),
                         [self.row("C-STD", deposits=1000)])

    def test_r87_deposits_column_next_to_balances(self):
        billed = self.widgets()
        ship_and_invoice(self.store, billed.id, {1: 2})
        first = self.widgets()
        second = self.gadgets()
        record_deposit(self.store, first.id, 700)
        record_deposit(self.store, second.id, 800)
        gold = self.widgets(2, "C-GOLD")
        record_deposit(self.store, gold.id, 60)
        self.store.clock.advance(31)
        self.assertEqual(
            aged_receivables(self.store),
            [self.row("C-GOLD", deposits=60),
             self.row("C-STD", d1_30=3000, total=3000, deposits=1500)],
        )

    def test_r87_applied_and_refunded_deposits_leave_the_report(self):
        applied = self.widgets()
        refunded = self.widgets()
        record_deposit(self.store, applied.id, 3000)
        record_deposit(self.store, refunded.id, 900)
        ship_and_invoice(self.store, applied.id, {1: 2})
        self.assertEqual(aged_receivables(self.store),
                         [self.row("C-STD", deposits=900)])
        cancel(self.store, refunded.id)
        self.assertEqual(aged_receivables(self.store), [])

    def test_r89_deposits_are_not_sales(self):
        order = self.widgets()
        record_deposit(self.store, order.id, 3000)
        self.assertEqual(sales_by_period(self.store), [])
        ship_and_invoice(self.store, order.id, {1: 2})
        self.assertEqual(
            sales_by_period(self.store),
            [{"period": "2024-03", "merchandise": 2000, "shipping": 500, "tax": 500,
              "credits": 0, "net_sales": 2500, "cogs": 800, "margin": 1700}],
        )


class PersistenceTests(DepositCase):
    def setUp(self):
        super().setUp()
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "store.json")

    def reload(self, store):
        store.save(self.path)
        return Store.load(self.path, Clock(store.today))

    def test_r85_deposits_survive_a_round_trip(self):
        add_customer(self.store, "C-DEP", deposit_bps=2500)
        order = self.gadgets("C-DEP")
        record_deposit(self.store, order.id, 3000)
        record_deposit(self.store, order.id, 2000)
        ship_and_invoice(self.store, order.id, {1: 1})
        loaded = self.reload(self.store)
        self.assertEqual(loaded.to_dict(), self.store.to_dict())
        self.assertEqual(deposit_status(loaded, order.id),
                         status(required=2609, received=5000, applied=3479, held=1521))
        self.assertEqual(loaded.customers.get("C-DEP").deposit_bps, 2500)
        self.assertEqual(loaded.payments["PAY-000001"].received_on, START)
        self.assertEqual(credit_exposure(loaded, "C-DEP"), 5436)

    def test_r85_loaded_store_carries_on_like_the_original(self):
        order = self.gadgets()
        record_deposit(self.store, order.id, 5000)
        ship_and_invoice(self.store, order.id, {1: 1})
        loaded = self.reload(self.store)
        for each in (self.store, loaded):
            invoice = ship_and_invoice(each, order.id, {1: 1})
            self.assertEqual((invoice.paid, invoice.balance), (1521, 1957))
            cancel(each, order.id)
            self.assertEqual(each.customers.get("C-STD").account_credit, 0)
            self.assertEqual(record_deposit(
                each, place_order(each, "C-STD", [("WIDGET", 2)]).id, 10).id,
                "PAY-000002")
        self.assertEqual(loaded.to_dict(), self.store.to_dict())

    def test_r85_saving_twice_is_byte_identical(self):
        order = self.widgets()
        record_deposit(self.store, order.id, 1000)
        self.store.save(self.path)
        with open(self.path, encoding="utf-8") as handle:
            first = handle.read()
        Store.load(self.path, Clock(self.store.today)).save(self.path)
        with open(self.path, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), first)
        self.assertEqual(json.loads(first)["schema_version"], 3)


class Version2FileTests(unittest.TestCase):
    """A file saved by the previous version: see fixtures/store_v2.json.

    It holds SO-000001 (C-SIL, shipped, paid, one unit returned), SO-000002
    (C-GOLD, confirmed, 5455), SO-000003 (C-STD, GADGET x 3, one unit
    invoiced as INV-2024-0002 for 3479, unpaid) and SO-000004 (C-LOW with a
    1,000.00 limit, WIDGET x 5, on hold, 7080), saved on 2024-03-03.
    """

    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(FIXTURE_DAY))

    def test_r86_version_2_file_loads_as_version_3(self):
        with open(FIXTURE, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["schema_version"], 2)
        self.assertEqual(SCHEMA_VERSION, 3)
        self.assertEqual(self.store.to_dict()["schema_version"], 3)
        self.assertEqual(
            [(order.id, order.status, order.total)
             for order in self.store.orders.values()],
            [("SO-000001", "shipped", 2652), ("SO-000002", "confirmed", 5455),
             ("SO-000003", "partially_shipped", 10436), ("SO-000004", "on_hold", 7080)],
        )
        self.store.audit.verify()

    def test_r86_migrated_records_have_no_deposits(self):
        for order_id in self.store.orders:
            self.assertEqual(deposit_status(self.store, order_id), status())
        for customer in self.store.customers.customers.values():
            self.assertEqual(customer.deposit_bps, 0)
        self.assertEqual(
            [credit_exposure(self.store, customer_id)
             for customer_id in ("C-STD", "C-SIL", "C-GOLD", "C-LOW")],
            [10436, -998, 5455, 0],
        )
        self.assertEqual(
            aged_receivables(self.store),
            [{"customer": "C-STD", "current": 3479, "d1_30": 0, "d31_60": 0,
              "d61_90": 0, "over_90": 0, "total": 3479, "deposits": 0}],
        )
        old = self.store.payments["PAY-000001"]
        self.assertEqual((old.method, old.amount, old.to_credit), ("cash", 2752, 100))

    def test_r86_migrated_orders_ship_without_a_deposit(self):
        invoice = ship_and_invoice(self.store, "SO-000003", {1: 1})
        self.assertEqual((invoice.number, invoice.total, invoice.paid),
                         ("INV-2024-0003", 3478, 0))

    def test_r86_deposit_on_a_migrated_order(self):
        with self.assertRaises(ValidationError):
            record_deposit(self.store, "SO-000003", 6958)
        payment = record_deposit(self.store, "SO-000003", 4000)
        self.assertEqual(payment.id, "PAY-000002")
        self.assertEqual(credit_exposure(self.store, "C-STD"), 6436)
        invoice = ship_and_invoice(self.store, "SO-000003", {1: 2})
        self.assertEqual((invoice.total, invoice.paid, invoice.balance), (6957, 4000, 2957))

    def test_r54_r86_deposit_releases_the_migrated_held_order(self):
        record_deposit(self.store, "SO-000004", 6080)
        order = self.store.order("SO-000004")
        self.assertEqual(order.status, "confirmed")
        self.assertEqual(self.store.inventory.reserved_for("SO-000004", 1, "MAIN"), 5)
        self.assertEqual(credit_exposure(self.store, "C-LOW"), 1000)

    def test_r85_r86_migrated_store_round_trips(self):
        record_deposit(self.store, "SO-000002", 455)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "store.json")
        self.store.save(path)
        loaded = Store.load(path, Clock(FIXTURE_DAY))
        self.assertEqual(loaded.to_dict(), self.store.to_dict())
        self.assertEqual(deposit_status(loaded, "SO-000002")["held"], 455)
        self.assertEqual(credit_exposure(loaded, "C-GOLD"), 5000)


if __name__ == "__main__":
    unittest.main()
