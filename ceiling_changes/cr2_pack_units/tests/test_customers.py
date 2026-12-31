import unittest
from datetime import date

from workshop.customers import (
    Customer,
    credit_exposure,
    exceeds_credit,
    is_tax_exempt,
    loyalty_rate_bps,
    open_order_value,
    tier_discount_bps,
)
from workshop.errors import DuplicateError, NotFoundError, ValidationError
from workshop.invoicing import invoice_shipment, record_payment
from workshop.orders import cancel, place_order, ship

from .support import add_customer, make_store, ship_and_invoice, stock


class CustomerBookTests(unittest.TestCase):
    def setUp(self):
        self.store = make_store()

    def test_r14_duplicate_id_rejected(self):
        with self.assertRaises(DuplicateError):
            add_customer(self.store, "C-STD")

    def test_r14_unknown_customer(self):
        with self.assertRaises(NotFoundError):
            self.store.customers.get("C-NONE")

    def test_r14_invalid_customers_rejected(self):
        bad = (
            Customer(id="", name="No id"),
            Customer(id="C-1", name="X", tier="platinum"),
            Customer(id="C-2", name="X", credit_limit=-1),
            Customer(id="C-3", name="X", terms_days=-1),
        )
        for customer in bad:
            with self.assertRaises(ValidationError):
                self.store.customers.add(customer)

    def test_r14_zero_limit_and_terms_allowed(self):
        customer = add_customer(self.store, "C-CASH", credit_limit=0, terms_days=0)
        self.assertEqual(customer.credit_limit, 0)

    def test_r14_tier_tables(self):
        get = self.store.customers.get
        self.assertEqual(
            [tier_discount_bps(get(c)) for c in ("C-STD", "C-SIL", "C-GOLD")],
            [0, 500, 1000],
        )
        self.assertEqual(
            [loyalty_rate_bps(get(c)) for c in ("C-STD", "C-SIL", "C-GOLD")],
            [0, 100, 200],
        )

    def test_r14_set_tier(self):
        self.store.customers.set_tier("C-STD", "gold")
        self.assertEqual(self.store.customers.get("C-STD").tier, "gold")
        with self.assertRaises(ValidationError):
            self.store.customers.set_tier("C-STD", "bronze")


class ExemptionTests(unittest.TestCase):
    def test_r15_not_exempt_by_default(self):
        self.assertFalse(is_tax_exempt(Customer(id="A", name="A"), date(2024, 3, 1)))

    def test_r15_exempt_without_expiry(self):
        customer = Customer(id="A", name="A", tax_exempt=True)
        self.assertTrue(is_tax_exempt(customer, date(2030, 1, 1)))

    def test_r15_expiry_day_is_still_exempt(self):
        customer = Customer(id="A", name="A", tax_exempt=True,
                            exemption_expiry=date(2024, 3, 31))
        self.assertTrue(is_tax_exempt(customer, date(2024, 3, 30)))
        self.assertTrue(is_tax_exempt(customer, date(2024, 3, 31)))
        self.assertFalse(is_tax_exempt(customer, date(2024, 4, 1)))

    def test_r15_expiry_without_flag_is_not_exempt(self):
        customer = Customer(id="A", name="A", exemption_expiry=date(2024, 3, 31))
        self.assertFalse(is_tax_exempt(customer, date(2024, 3, 1)))


class ExposureTests(unittest.TestCase):
    """Two widgets for C-STD: 2000 + 400 tax + 500 shipping + 100 tax = 3000."""

    def setUp(self):
        self.store = make_store()
        stock(self.store, "WIDGET", 10)

    def test_r16_no_activity_means_zero(self):
        self.assertEqual(credit_exposure(self.store, "C-STD"), 0)

    def test_r16_open_order_counts_in_full(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        self.assertEqual(order.total, 3000)
        self.assertEqual(open_order_value(order), 3000)
        self.assertEqual(credit_exposure(self.store, "C-STD"), 3000)
        self.assertEqual(credit_exposure(self.store, "C-SIL"), 0)

    def test_r16_shipped_but_uninvoiced_still_counts(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        ship(self.store, order.id, "MAIN", {1: 2})
        self.assertEqual(order.status, "shipped")
        self.assertEqual(credit_exposure(self.store, "C-STD"), 3000)

    def test_r16_invoicing_moves_value_to_invoice(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        invoice = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual(invoice.total, 1500)
        self.assertEqual(open_order_value(order), 1500)
        self.assertEqual(credit_exposure(self.store, "C-STD"), 3000)

    def test_r16_payment_and_account_credit_reduce_exposure(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        ship_and_invoice(self.store, order.id, {1: 1})
        record_payment(self.store, "C-STD", 1000)
        self.assertEqual(credit_exposure(self.store, "C-STD"), 2000)
        record_payment(self.store, "C-STD", 700)
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 200)
        self.assertEqual(credit_exposure(self.store, "C-STD"), 1300)

    def test_r16_cancelled_remainder_has_no_value(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        shipment = ship(self.store, order.id, "MAIN", {1: 1})
        cancel(self.store, order.id)
        self.assertEqual(open_order_value(order), 1500)
        invoice_shipment(self.store, shipment.id)
        self.assertEqual(open_order_value(order), 0)
        self.assertEqual(credit_exposure(self.store, "C-STD"), 1500)

    def test_r16_held_order_has_no_exposure(self):
        add_customer(self.store, "C-LOW", credit_limit=2999)
        order = place_order(self.store, "C-LOW", [("WIDGET", 2)])
        self.assertEqual(order.status, "on_hold")
        self.assertEqual(open_order_value(order), 0)
        self.assertEqual(credit_exposure(self.store, "C-LOW"), 0)

    def test_r16_exposure_can_be_negative(self):
        record_payment(self.store, "C-STD", 500)
        self.assertEqual(credit_exposure(self.store, "C-STD"), -500)

    def test_r17_exactly_at_limit_is_allowed(self):
        customer = add_customer(self.store, "C-EDGE", credit_limit=3000)
        self.assertFalse(exceeds_credit(self.store, customer, 3000))
        self.assertTrue(exceeds_credit(self.store, customer, 3001))

    def test_r17_existing_exposure_counts(self):
        customer = add_customer(self.store, "C-EDGE", credit_limit=5000)
        place_order(self.store, "C-EDGE", [("WIDGET", 2)])
        self.assertFalse(exceeds_credit(self.store, customer, 2000))
        self.assertTrue(exceeds_credit(self.store, customer, 2001))

    def test_r17_zero_limit_blocks_any_amount(self):
        customer = add_customer(self.store, "C-CASH", credit_limit=0)
        self.assertFalse(exceeds_credit(self.store, customer, 0))
        self.assertTrue(exceeds_credit(self.store, customer, 1))



class DefaultTests(unittest.TestCase):
    def test_r14_customer_defaults(self):
        customer = Customer(id="A", name="A")
        self.assertEqual(
            (customer.tier, customer.region, customer.price_list, customer.credit_limit,
             customer.terms_days, customer.tax_exempt, customer.exemption_expiry,
             customer.account_credit, customer.loyalty_credit),
            ("standard", "DOM", "retail", 0, 30, False, None, 0, 0),
        )

if __name__ == "__main__":
    unittest.main()
