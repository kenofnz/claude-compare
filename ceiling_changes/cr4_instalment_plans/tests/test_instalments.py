"""Instalment plans: schedule, open amounts, late fees, collection order."""

import json
import os
import tempfile
import unittest
from datetime import date

from workshop.config import Clock
from workshop.customers import credit_exposure
from workshop.errors import InvalidStateError, NotFoundError, ValidationError
from workshop.invoicing import (
    CreditLine,
    apply_account_credit,
    charge_late_fees,
    create_plan,
    issue_credit_note,
    plan_status,
    record_payment,
    redeem_loyalty,
)
from workshop.orders import place_order, release_hold, review_hold
from workshop.reports import aged_receivables, instalment_schedule, sales_by_period
from workshop.returns import create_return
from workshop.store import SCHEMA_VERSION, Store

from .support import START, make_store, ship_and_invoice, stock

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "store_v2.json")
FIXTURE_DAY = date(2024, 3, 3)

MAR31, APR30, MAY30 = date(2024, 3, 31), date(2024, 4, 30), date(2024, 5, 30)


def row(instalment, due_on, amount, late_fee=0, open=None):
    return {"instalment": instalment, "due_on": due_on, "amount": amount,
            "late_fee": late_fee, "open": amount + late_fee if open is None else open}


def aging(customer, **amounts):
    result = {"customer": customer, "current": 0, "d1_30": 0, "d31_60": 0,
              "d61_90": 0, "over_90": 0, "total": 0}
    result.update(amounts)
    return result


class PlanCase(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        stock(self.store, "WIDGET", 40)
        stock(self.store, "GADGET", 4)

    def invoice(self, customer="C-STD", sku="WIDGET", qty=2):
        """WIDGET x 2 bills 3000 (C-GOLD 2760), x 4 5880; GADGET x 1 4199."""
        order = place_order(self.store, customer, [(sku, qty)])
        return ship_and_invoice(self.store, order.id, {1: qty})

    def planned(self, count=3, **options):
        invoice = self.invoice()
        create_plan(self.store, invoice.number, count, **options)
        return invoice

    def opens(self, invoice):
        return [item["open"] for item in plan_status(self.store, invoice.number)]

    def on(self, day):
        self.store.clock.set(day)

    def kinds(self, ref):
        return self.store.audit.kinds(ref=ref)


class CreatePlanTests(PlanCase):
    def test_r91_plan_splits_the_balance_into_equal_instalments(self):
        invoice = self.invoice()
        rows = create_plan(self.store, invoice.number, 3)
        self.assertEqual(rows, [row(1, MAR31, 1000), row(2, APR30, 1000),
                                row(3, MAY30, 1000)])
        self.assertEqual(plan_status(self.store, invoice.number), rows)
        self.assertEqual((invoice.due_on, invoice.balance, invoice.status),
                         (MAR31, 3000, "open"))

    def test_r91_leftover_cents_go_to_the_earliest_instalments(self):
        invoice = self.invoice(sku="GADGET", qty=1)
        self.assertEqual(invoice.total, 4199)
        rows = create_plan(self.store, invoice.number, 3)
        self.assertEqual([item["amount"] for item in rows], [1400, 1400, 1399])
        other = self.invoice(sku="GADGET", qty=1)
        rows = create_plan(self.store, other.number, 4)
        self.assertEqual([item["amount"] for item in rows], [1050, 1050, 1050, 1049])

    def test_r91_interval_sets_the_due_dates(self):
        invoice = self.invoice()
        rows = create_plan(self.store, invoice.number, 4, interval_days=14)
        self.assertEqual([item["due_on"] for item in rows],
                         [MAR31, date(2024, 4, 14), date(2024, 4, 28),
                          date(2024, 5, 12)])
        other = self.invoice()
        rows = create_plan(self.store, other.number, 2, 1)
        self.assertEqual([item["due_on"] for item in rows], [MAR31, date(2024, 4, 1)])

    def test_r91_plan_covers_the_balance_not_the_total(self):
        invoice = self.invoice()
        record_payment(self.store, "C-STD", 1000)
        rows = create_plan(self.store, invoice.number, 3)
        self.assertEqual([(item["amount"], item["open"]) for item in rows],
                         [(667, 667), (667, 667), (666, 666)])

    def test_r91_plan_after_a_credit_note(self):
        invoice = self.invoice()
        create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(invoice.balance, 1950)
        rows = create_plan(self.store, invoice.number, 2)
        self.assertEqual([item["amount"] for item in rows], [975, 975])

    def test_r91_count_and_interval_are_validated(self):
        invoice = self.invoice()
        for count in (1, 0, -2, 2.5, True, "3", None):
            with self.assertRaises(ValidationError):
                create_plan(self.store, invoice.number, count)
        for interval in (0, -1, 1.5, True, "30"):
            with self.assertRaises(ValidationError):
                create_plan(self.store, invoice.number, 3, interval)
        self.assertEqual(plan_status(self.store, invoice.number), [])

    def test_r91_every_instalment_needs_at_least_a_cent(self):
        invoice = self.invoice()
        record_payment(self.store, "C-STD", 2998)
        with self.assertRaises(ValidationError):
            create_plan(self.store, invoice.number, 3)
        rows = create_plan(self.store, invoice.number, 2)
        self.assertEqual([item["amount"] for item in rows], [1, 1])

    def test_r91_only_an_open_invoice_without_a_plan(self):
        paid = self.invoice()
        record_payment(self.store, "C-STD", 3000)
        with self.assertRaises(InvalidStateError):
            create_plan(self.store, paid.number, 2)
        invoice = self.planned(2)
        with self.assertRaises(InvalidStateError):
            create_plan(self.store, invoice.number, 3)
        self.assertEqual(self.opens(invoice), [1500, 1500])
        for call in (create_plan, plan_status):
            with self.assertRaises(NotFoundError):
                call(self.store, "INV-2024-0099", *([2] if call is create_plan else []))

    def test_r91_plan_must_be_agreed_before_the_invoice_is_overdue(self):
        invoice = self.invoice()
        other = self.invoice()
        self.on(MAR31)
        create_plan(self.store, invoice.number, 2)
        self.on(date(2024, 4, 1))
        with self.assertRaises(InvalidStateError):
            create_plan(self.store, other.number, 2)
        self.assertEqual(plan_status(self.store, other.number), [])

    def test_r84_r91_plan_event(self):
        invoice = self.invoice()
        with self.assertRaises(ValidationError):
            create_plan(self.store, invoice.number, 1)
        create_plan(self.store, invoice.number, 2)
        self.assertEqual(self.kinds(invoice.number), ["invoice.issued", "plan.created"])
        self.store.audit.verify()

    def test_r91_failed_plan_changes_nothing(self):
        invoice = self.planned(2)
        other = self.invoice()
        before = json.dumps(self.store.to_dict(), sort_keys=True)
        with self.assertRaises(InvalidStateError):
            create_plan(self.store, invoice.number, 4)
        with self.assertRaises(ValidationError):
            create_plan(self.store, other.number, 3, 0)
        self.assertEqual(json.dumps(self.store.to_dict(), sort_keys=True), before)

    def test_r92_invoice_without_plan_has_empty_status(self):
        invoice = self.invoice()
        self.assertEqual(plan_status(self.store, invoice.number), [])
        self.assertEqual(instalment_schedule(self.store), [])


class OpenAmountTests(PlanCase):
    def test_r92_payments_settle_the_earliest_instalments_first(self):
        invoice = self.planned()
        record_payment(self.store, "C-STD", 1500)
        self.assertEqual(plan_status(self.store, invoice.number),
                         [row(1, MAR31, 1000, open=0), row(2, APR30, 1000, open=500),
                          row(3, MAY30, 1000)])

    def test_r92_paying_everything_closes_the_invoice(self):
        invoice = self.planned()
        record_payment(self.store, "C-STD", 1000)
        self.assertEqual(self.opens(invoice), [0, 1000, 1000])
        record_payment(self.store, "C-STD", 2000)
        self.assertEqual((self.opens(invoice), invoice.status, invoice.balance),
                         ([0, 0, 0], "paid", 0))
        self.assertEqual(len(plan_status(self.store, invoice.number)), 3)

    def test_r92_credit_notes_settle_the_earliest_instalments_too(self):
        invoice = self.planned()
        create_return(self.store, invoice.number, {1: 1})
        self.assertEqual((invoice.balance, self.opens(invoice)),
                         (1950, [0, 950, 1000]))
        issue_credit_note(self.store, invoice.number,
                          lines=[CreditLine(line_no=1, qty=0, taxable=100, tax=20)])
        self.assertEqual(self.opens(invoice), [0, 830, 1000])

    def test_r76_r92_loyalty_redemption_settles_instalments(self):
        invoice = self.invoice("C-GOLD")
        create_plan(self.store, invoice.number, 2)
        self.store.customers.get("C-GOLD").loyalty_credit = 500
        redeem_loyalty(self.store, invoice.number, 500)
        self.assertEqual(self.opens(invoice), [880, 1380])

    def test_r92_open_amounts_always_add_up_to_the_balance(self):
        invoice = self.planned(4)
        for amount in (1, 749, 1, 1000, 1249):
            record_payment(self.store, "C-STD", amount)
            self.assertEqual(sum(self.opens(invoice)), invoice.balance)
        self.assertEqual(self.opens(invoice), [0, 0, 0, 0])


class LateFeeTests(PlanCase):
    def test_r93_overdue_instalment_is_charged_once(self):
        invoice = self.planned()
        self.on(date(2024, 4, 1))
        self.assertEqual(charge_late_fees(self.store), [(invoice.number, 1, 20)])
        self.assertEqual(plan_status(self.store, invoice.number),
                         [row(1, MAR31, 1000, 20), row(2, APR30, 1000),
                          row(3, MAY30, 1000)])
        self.assertEqual(invoice.balance, 3020)
        self.assertEqual(charge_late_fees(self.store), [])
        self.store.clock.advance(10)
        self.assertEqual(charge_late_fees(self.store), [])
        self.assertEqual(invoice.balance, 3020)

    def test_r93_an_instalment_is_not_late_on_its_due_date(self):
        invoice = self.planned()
        self.on(MAR31)
        self.assertEqual(charge_late_fees(self.store), [])
        self.assertEqual(invoice.balance, 3000)

    def test_r93_fee_is_taken_on_the_open_part_only(self):
        invoice = self.planned()
        record_payment(self.store, "C-STD", 400)
        self.on(date(2024, 4, 1))
        self.assertEqual(charge_late_fees(self.store), [(invoice.number, 1, 12)])
        self.assertEqual((invoice.balance, self.opens(invoice)),
                         (2612, [612, 1000, 1000]))

    def test_r93_settled_instalments_attract_no_fee(self):
        invoice = self.planned()
        record_payment(self.store, "C-STD", 1000)
        self.on(date(2024, 4, 15))
        self.assertEqual(charge_late_fees(self.store), [])
        self.on(date(2024, 5, 1))
        self.assertEqual(charge_late_fees(self.store), [(invoice.number, 2, 20)])

    def test_r93_several_instalments_can_be_late_at_once(self):
        invoice = self.planned()
        self.on(date(2024, 6, 1))
        self.assertEqual(charge_late_fees(self.store),
                         [(invoice.number, 1, 20), (invoice.number, 2, 20),
                          (invoice.number, 3, 20)])
        self.assertEqual((invoice.balance, self.opens(invoice)),
                         (3060, [1020, 1020, 1020]))

    def test_r93_partly_paid_plan_is_charged_on_what_is_open(self):
        invoice = self.planned()
        record_payment(self.store, "C-STD", 1500)
        self.on(date(2024, 6, 1))
        self.assertEqual(charge_late_fees(self.store),
                         [(invoice.number, 2, 10), (invoice.number, 3, 20)])
        self.assertEqual(self.opens(invoice), [0, 510, 1020])

    def test_r93_fee_rounds_half_up_and_a_zero_fee_is_not_charged(self):
        invoice = self.planned()
        record_payment(self.store, "C-STD", 976)
        silver = self.invoice("C-SIL")
        self.assertEqual(silver.total, 2880)
        create_plan(self.store, silver.number, 3)
        record_payment(self.store, "C-SIL", 935)
        self.assertEqual((self.opens(invoice)[0], self.opens(silver)[0]), (24, 25))
        self.on(date(2024, 4, 1))
        self.assertEqual(charge_late_fees(self.store), [(silver.number, 1, 1)])
        self.assertEqual(self.kinds(invoice.number).count("late_fee.charged"), 0)
        self.assertEqual((invoice.balance, silver.balance), (2024, 1946))

    def test_r93_fee_rate_is_a_setting(self):
        self.assertEqual(self.store.config.late_fee_bps, 200)
        invoice = self.planned()
        self.store.config.late_fee_bps = 500
        self.on(date(2024, 4, 1))
        self.assertEqual(charge_late_fees(self.store), [(invoice.number, 1, 50)])
        self.store.config.late_fee_bps = 0
        self.on(date(2024, 5, 1))
        self.assertEqual(charge_late_fees(self.store), [])

    def test_r93_fees_are_listed_by_invoice_then_instalment(self):
        first = self.planned()
        self.store.clock.advance(1)
        gold = self.invoice("C-GOLD")
        create_plan(self.store, gold.number, 2, 10)
        second = self.planned(2)
        self.on(date(2024, 5, 15))
        self.assertEqual(
            charge_late_fees(self.store),
            [(first.number, 1, 20), (first.number, 2, 20), (gold.number, 1, 28),
             (gold.number, 2, 28), (second.number, 1, 30), (second.number, 2, 30)],
        )

    def test_r84_r93_one_event_per_fee(self):
        invoice = self.planned()
        self.on(date(2024, 5, 1))
        charge_late_fees(self.store)
        self.assertEqual(self.kinds(invoice.number),
                         ["invoice.issued", "plan.created", "late_fee.charged",
                          "late_fee.charged"])
        self.store.audit.verify()

    def test_r93_instalments_charged_earlier_are_not_charged_again(self):
        invoice = self.planned()
        self.on(date(2024, 4, 1))
        charge_late_fees(self.store)
        self.on(date(2024, 7, 1))
        self.assertEqual(charge_late_fees(self.store),
                         [(invoice.number, 2, 20), (invoice.number, 3, 20)])
        self.assertEqual(invoice.balance, 3060)

    def test_r93_invoices_without_plan_or_already_paid_are_never_charged(self):
        self.invoice()
        paid = self.planned()
        record_payment(self.store, "C-STD", 6000)
        self.invoice()
        self.on(date(2024, 9, 1))
        self.assertEqual(charge_late_fees(self.store), [])
        self.assertEqual(paid.status, "paid")

    def test_r69_r93_invoice_is_paid_only_once_the_fee_is_paid(self):
        invoice = self.planned()
        self.on(date(2024, 4, 1))
        charge_late_fees(self.store)
        payment = record_payment(self.store, "C-STD", 3000)
        self.assertEqual((invoice.status, invoice.balance, invoice.total, payment.to_credit),
                         ("open", 20, 3000, 0))
        self.assertEqual(self.opens(invoice), [0, 0, 20])
        payment = record_payment(self.store, "C-STD", 50)
        self.assertEqual((invoice.status, invoice.paid_on, payment.to_credit),
                         ("paid", date(2024, 4, 1), 30))

    def test_r73_r93_late_fees_cannot_be_credited(self):
        invoice = self.planned()
        self.on(date(2024, 4, 1))
        charge_late_fees(self.store)
        record = create_return(self.store, invoice.number, {1: 2}, reason="faulty")
        self.assertEqual((record.refund_total, invoice.balance, invoice.status),
                         (3000, 20, "open"))
        with self.assertRaises(ValidationError):
            issue_credit_note(self.store, invoice.number,
                              lines=[CreditLine(line_no=1, qty=0, taxable=20, tax=0)])
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 0)

    def test_r74_r93_loyalty_is_earned_when_the_fee_is_settled_too(self):
        invoice = self.invoice("C-GOLD")
        create_plan(self.store, invoice.number, 2)
        self.on(date(2024, 4, 1))
        self.assertEqual(charge_late_fees(self.store), [(invoice.number, 1, 28)])
        gold = self.store.customers.get("C-GOLD")
        record_payment(self.store, "C-GOLD", 2760)
        self.assertEqual((invoice.status, gold.loyalty_credit), ("open", 0))
        record_payment(self.store, "C-GOLD", 28)
        self.assertEqual((invoice.status, gold.loyalty_credit), ("paid", 36))

    def test_r16_r93_late_fees_are_part_of_the_exposure(self):
        self.planned()
        self.assertEqual(credit_exposure(self.store, "C-STD"), 3000)
        self.on(date(2024, 4, 1))
        charge_late_fees(self.store)
        self.assertEqual(credit_exposure(self.store, "C-STD"), 3020)

    def test_r89_late_fees_are_not_sales(self):
        self.planned()
        before = sales_by_period(self.store)
        self.on(date(2024, 6, 1))
        charge_late_fees(self.store)
        self.assertEqual(sales_by_period(self.store), before)
        self.assertEqual(before[0]["net_sales"], 2500)


class CollectionOrderTests(PlanCase):
    def setUp(self):
        super().setUp()
        self.first = self.planned()
        self.on(date(2024, 3, 10))
        self.second = self.invoice()

    def pay(self, amount):
        payment = record_payment(self.store, "C-STD", amount)
        return payment.allocations, payment.to_credit

    def test_r94_what_is_due_comes_before_future_instalments(self):
        self.on(date(2024, 4, 5))
        self.assertEqual(self.pay(2500),
                         ([[self.first.number, 1000], [self.second.number, 1500]], 0))
        self.assertEqual((self.opens(self.first), self.second.balance),
                         ([0, 1000, 1000], 1500))

    def test_r94_the_rest_prepays_in_invoice_order(self):
        self.on(date(2024, 4, 5))
        self.assertEqual(self.pay(4500),
                         ([[self.first.number, 1500], [self.second.number, 3000]], 0))
        self.assertEqual((self.opens(self.first), self.second.status),
                         ([0, 500, 1000], "paid"))

    def test_r72_r94_overpayment_still_becomes_account_credit(self):
        self.on(date(2024, 4, 5))
        self.assertEqual(self.pay(6500),
                         ([[self.first.number, 3000], [self.second.number, 3000]], 500))
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 500)

    def test_r94_nothing_is_due_on_a_plan_before_its_first_date(self):
        self.on(date(2024, 3, 20))
        self.assertEqual(self.pay(1000), ([[self.second.number, 1000]], 0))
        self.assertEqual(self.opens(self.first), [1000, 1000, 1000])
        self.assertEqual(self.pay(2500),
                         ([[self.first.number, 500], [self.second.number, 2000]], 0))

    def test_r94_an_instalment_is_due_on_its_due_date(self):
        self.on(MAR31)
        self.assertEqual(self.pay(500), ([[self.first.number, 500]], 0))
        self.assertEqual(self.pay(700),
                         ([[self.first.number, 500], [self.second.number, 200]], 0))

    def test_r71_r94_once_everything_is_due_the_oldest_invoice_is_paid_first(self):
        third = self.invoice()
        self.assertEqual(self.pay(100), ([[self.second.number, 100]], 0))
        self.on(date(2024, 6, 15))
        self.assertEqual(
            self.pay(6500),
            ([[self.first.number, 3000], [self.second.number, 2900],
              [third.number, 600]], 0))

    def test_r94_a_late_fee_is_collected_with_its_instalment(self):
        self.on(date(2024, 4, 5))
        charge_late_fees(self.store)
        self.assertEqual(self.pay(4020),
                         ([[self.first.number, 1020], [self.second.number, 3000]], 0))
        self.assertEqual(self.opens(self.first), [0, 1000, 1000])

    def test_r70_r94_account_credit_is_applied_in_the_same_order(self):
        self.store.customers.get("C-STD").account_credit = 1200
        self.on(date(2024, 4, 5))
        payment = apply_account_credit(self.store, "C-STD")
        self.assertEqual((payment.method, payment.amount, payment.allocations),
                         ("account_credit", 1200,
                          [[self.first.number, 1000], [self.second.number, 200]]))
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 0)

    def test_r94_two_invoices_with_plans(self):
        create_plan(self.store, self.second.number, 2)
        self.on(date(2024, 4, 15))
        self.assertEqual(self.pay(2000),
                         ([[self.first.number, 1000], [self.second.number, 1000]], 0))
        self.assertEqual(self.pay(1000),
                         ([[self.first.number, 500], [self.second.number, 500]], 0))
        self.assertEqual((self.opens(self.first), self.opens(self.second)),
                         ([0, 500, 1000], [0, 1500]))

    def test_r76_r94_redeeming_loyalty_on_one_invoice_is_unaffected(self):
        self.store.customers.get("C-STD").loyalty_credit = 1200
        payment = redeem_loyalty(self.store, self.first.number, 1200)
        self.assertEqual(payment.allocations, [[self.first.number, 1200]])
        self.assertEqual(self.opens(self.first), [0, 800, 1000])


class OverdueHoldTests(PlanCase):
    def order(self, customer="C-STD"):
        return place_order(self.store, customer, [("WIDGET", 1)])

    def test_r17_overdue_instalment_puts_new_orders_on_hold(self):
        self.planned()
        self.on(MAR31)
        self.assertEqual(self.order().status, "confirmed")
        self.on(date(2024, 4, 1))
        held = self.order()
        self.assertEqual((held.status, self.store.inventory.reserved_for(held.id)),
                         ("on_hold", 0))
        self.assertEqual(self.order("C-GOLD").status, "confirmed")

    def test_r17_r54_hold_is_released_once_the_late_instalment_is_settled(self):
        invoice = self.planned()
        self.on(date(2024, 4, 1))
        held = self.order()
        self.assertFalse(review_hold(self.store, held.id))
        record_payment(self.store, "C-STD", 999)
        self.assertEqual((held.status, self.opens(invoice)[0]), ("on_hold", 1))
        record_payment(self.store, "C-STD", 1)
        self.assertEqual((held.status, self.store.inventory.reserved_for(held.id)),
                         ("confirmed", 1))

    def test_r17_a_late_fee_keeps_the_instalment_overdue_until_paid(self):
        self.planned()
        self.on(date(2024, 4, 1))
        charge_late_fees(self.store)
        held = self.order()
        record_payment(self.store, "C-STD", 1000)
        self.assertEqual(held.status, "on_hold")
        record_payment(self.store, "C-STD", 20)
        self.assertEqual(held.status, "confirmed")

    def test_r17_settled_or_future_instalments_do_not_block(self):
        self.planned()
        record_payment(self.store, "C-STD", 1000)
        self.on(date(2024, 4, 30))
        self.assertEqual(self.order().status, "confirmed")
        self.on(date(2024, 5, 1))
        self.assertEqual(self.order().status, "on_hold")

    def test_r17_overdue_invoice_without_plan_does_not_block(self):
        self.invoice()
        self.on(date(2024, 6, 1))
        self.assertEqual(self.order().status, "confirmed")

    def test_r54_release_by_hand_ignores_the_overdue_instalment(self):
        self.planned()
        self.on(date(2024, 4, 1))
        held = self.order()
        release_hold(self.store, held.id)
        self.assertEqual((held.status, self.store.inventory.reserved_for(held.id)),
                         ("confirmed", 1))

    def test_r17_r73_credit_note_settling_the_late_instalment_releases_holds(self):
        invoice = self.planned()
        self.on(date(2024, 4, 1))
        held = self.order()
        create_return(self.store, invoice.number, {1: 1}, reason="faulty")
        self.assertEqual((self.opens(invoice), held.status),
                         ([0, 500, 1000], "confirmed"))


class AgingTests(PlanCase):
    def test_r87_instalments_age_by_their_own_due_dates(self):
        self.planned()
        self.invoice("C-GOLD")
        self.on(date(2024, 5, 15))
        self.assertEqual(
            aged_receivables(self.store),
            [aging("C-GOLD", d31_60=2760, total=2760),
             aging("C-STD", current=1000, d1_30=1000, d31_60=1000, total=3000)],
        )

    def test_r87_late_fees_age_with_their_instalment(self):
        self.planned()
        self.on(date(2024, 5, 15))
        charge_late_fees(self.store)
        self.assertEqual(
            aged_receivables(self.store),
            [aging("C-STD", current=1000, d1_30=1020, d31_60=1020, total=3040)],
        )

    def test_r87_settled_instalments_drop_out(self):
        self.planned()
        record_payment(self.store, "C-STD", 1300)
        self.on(date(2024, 5, 15))
        self.assertEqual(aged_receivables(self.store),
                         [aging("C-STD", current=1000, d1_30=700, total=1700)])

    def test_r87_planned_and_plain_invoices_share_a_row(self):
        self.planned(2)
        self.invoice()
        self.on(date(2024, 4, 20))
        self.assertEqual(aged_receivables(self.store),
                         [aging("C-STD", current=1500, d1_30=4500, total=6000)])

    def test_r87_bucket_boundaries_use_the_instalment_date(self):
        self.planned(2, interval_days=31)
        seen = []
        for day in (date(2024, 5, 1), date(2024, 5, 2), date(2024, 5, 31),
                    date(2024, 6, 1)):
            self.on(day)
            found = aged_receivables(self.store)[0]
            seen.append([name for name in ("current", "d1_30", "d31_60", "d61_90")
                         if found[name]])
        self.assertEqual(seen, [["current", "d31_60"], ["d1_30", "d31_60"],
                                ["d1_30", "d61_90"], ["d31_60", "d61_90"]])


class ScheduleReportTests(PlanCase):
    def entry(self, invoice, customer, instalment, due_on, open, late_fee=0):
        return {"invoice": invoice, "customer": customer, "instalment": instalment,
                "due_on": due_on, "open": open, "late_fee": late_fee}

    def test_r96_rows_by_due_date_then_invoice_then_instalment(self):
        first = self.planned()
        self.on(date(2024, 3, 10))
        gold = self.invoice("C-GOLD")
        create_plan(self.store, gold.number, 2, interval_days=21)
        self.invoice()
        self.assertEqual(
            instalment_schedule(self.store),
            [self.entry(first.number, "C-STD", 1, MAR31, 1000),
             self.entry(gold.number, "C-GOLD", 1, date(2024, 4, 9), 1380),
             self.entry(first.number, "C-STD", 2, APR30, 1000),
             self.entry(gold.number, "C-GOLD", 2, APR30, 1380),
             self.entry(first.number, "C-STD", 3, MAY30, 1000)],
        )

    def test_r96_open_amounts_and_fees_and_settled_rows_left_out(self):
        invoice = self.planned()
        record_payment(self.store, "C-STD", 1000)
        self.on(date(2024, 5, 1))
        charge_late_fees(self.store)
        record_payment(self.store, "C-STD", 300)
        self.assertEqual(
            instalment_schedule(self.store),
            [self.entry(invoice.number, "C-STD", 2, APR30, 720, 20),
             self.entry(invoice.number, "C-STD", 3, MAY30, 1000)],
        )
        record_payment(self.store, "C-STD", 1720)
        self.assertEqual(instalment_schedule(self.store), [])


class PersistenceTests(PlanCase):
    def setUp(self):
        super().setUp()
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "store.json")

    def busy(self):
        invoice = self.planned()
        record_payment(self.store, "C-STD", 400)
        self.invoice()
        self.on(date(2024, 4, 1))
        charge_late_fees(self.store)
        return invoice

    def test_r85_plans_survive_a_round_trip(self):
        invoice = self.busy()
        self.store.save(self.path)
        loaded = Store.load(self.path, Clock(self.store.today))
        self.assertEqual(loaded.to_dict(), self.store.to_dict())
        self.assertEqual(plan_status(loaded, invoice.number),
                         [row(1, MAR31, 1000, 12, open=612), row(2, APR30, 1000),
                          row(3, MAY30, 1000)])
        self.assertEqual(loaded.invoice(invoice.number).balance, 2612)
        self.assertEqual(aged_receivables(loaded), aged_receivables(self.store))

    def test_r85_loaded_store_carries_on_like_the_original(self):
        invoice = self.busy()
        self.store.save(self.path)
        loaded = Store.load(self.path, Clock(self.store.today))
        for each in (self.store, loaded):
            payment = record_payment(each, "C-STD", 4000)
            self.assertEqual(payment.allocations,
                             [[invoice.number, 1000], ["INV-2024-0002", 3000]])
            each.clock.set(date(2024, 5, 31))
            self.assertEqual(charge_late_fees(each),
                             [(invoice.number, 2, 12), (invoice.number, 3, 20)])
        self.assertEqual(loaded.to_dict(), self.store.to_dict())

    def test_r85_saving_twice_is_byte_identical(self):
        self.busy()
        self.store.save(self.path)
        with open(self.path, encoding="utf-8") as handle:
            first = handle.read()
        Store.load(self.path, Clock(self.store.today)).save(self.path)
        with open(self.path, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), first)
        self.assertEqual(json.loads(first)["schema_version"], 3)


class Version2FileTests(unittest.TestCase):
    """A file saved by the previous version: see fixtures/store_v2.json.

    Saved on 2024-03-03. C-STD has INV-2024-0002 (3479, unpaid, due
    2024-04-02) on SO-000003 (GADGET x 3, two units still to ship from
    MAIN); C-SIL has the paid INV-2024-0001 and 998 of account credit.
    """

    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(FIXTURE_DAY))

    def test_r86_version_2_file_loads_as_version_3(self):
        with open(FIXTURE, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["schema_version"], 2)
        self.assertEqual(SCHEMA_VERSION, 3)
        self.assertEqual(self.store.to_dict()["schema_version"], 3)
        self.assertEqual(self.store.config.late_fee_bps, 200)
        self.store.audit.verify()

    def test_r86_migrated_invoices_have_no_plan(self):
        for number in ("INV-2024-0001", "INV-2024-0002"):
            self.assertEqual(plan_status(self.store, number), [])
        self.assertEqual(instalment_schedule(self.store), [])
        self.assertEqual(charge_late_fees(self.store), [])
        self.assertEqual(aged_receivables(self.store),
                         [aging("C-STD", current=3479, total=3479)])
        self.assertEqual(credit_exposure(self.store, "C-STD"), 10436)

    def test_r86_migrated_invoices_are_collected_as_before(self):
        later = ship_and_invoice(self.store, "SO-000003", {1: 1})
        payment = record_payment(self.store, "C-STD", 4000)
        self.assertEqual(payment.allocations,
                         [["INV-2024-0002", 3479], [later.number, 521]])

    def test_r86_plan_on_a_migrated_invoice(self):
        rows = create_plan(self.store, "INV-2024-0002", 3)
        self.assertEqual([(item["due_on"], item["amount"]) for item in rows],
                         [(date(2024, 4, 2), 1160), (date(2024, 5, 2), 1160),
                          (date(2024, 6, 1), 1159)])
        self.store.clock.set(date(2024, 4, 3))
        self.assertEqual(charge_late_fees(self.store), [("INV-2024-0002", 1, 23)])
        self.assertEqual(credit_exposure(self.store, "C-STD"), 10459)

    def test_r85_r86_migrated_store_round_trips(self):
        create_plan(self.store, "INV-2024-0002", 2, 10)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "store.json")
        self.store.save(path)
        loaded = Store.load(path, Clock(FIXTURE_DAY))
        self.assertEqual(loaded.to_dict(), self.store.to_dict())
        self.assertEqual([item["amount"] for item in plan_status(loaded, "INV-2024-0002")],
                         [1740, 1739])


if __name__ == "__main__":
    unittest.main()
