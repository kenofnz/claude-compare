"""Customer contract prices: precedence, quantity caps, loyalty, returns."""

import json
import os
import tempfile
import unittest
from datetime import date

from workshop.catalog import Product
from workshop.config import Clock
from workshop.errors import (
    NotFoundError,
    PriceNotFoundError,
    PromoError,
    SchemaError,
    ValidationError,
)
from workshop.invoicing import (
    CreditLine,
    issue_credit_note,
    record_payment,
    redeem_loyalty,
)
from workshop.orders import cancel, place_order
from workshop.pricing import add_contract, contract_usage, price_lines
from workshop.quotes import (
    accept_quote,
    convert_quote,
    create_quote,
    revise_quote,
    send_quote,
)
from workshop.reports import contract_report
from workshop.returns import create_return
from workshop.store import SCHEMA_VERSION, Store

from .support import (
    PRICES_FROM,
    START,
    add_customer,
    add_promo,
    make_store,
    ship_and_invoice,
    stock,
)

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "store_v2.json")
FIXTURE_DAY = date(2024, 3, 3)


def usage(consumed, remaining):
    return {"consumed": consumed, "remaining": remaining}


class ContractCase(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        stock(self.store, "WIDGET", 60)
        stock(self.store, "GADGET", 6)
        stock(self.store, "TEA", 10)

    def contract(self, customer="C-STD", sku="WIDGET", price=850, **terms):
        terms.setdefault("valid_from", PRICES_FROM)
        return add_contract(self.store, customer, sku, price, **terms)

    def priced(self, items, customer="C-STD", promo_codes=(), on_date=None):
        return price_lines(self.store, self.store.customers.get(customer), items,
                           promo_codes, on_date).lines

    def amounts(self, line):
        return (line.unit_price, line.gross, line.tier_discount, line.promo_discount,
                line.net)


class AddContractTests(ContractCase):
    def test_r91_contracts_are_numbered_and_logged(self):
        first = self.contract()
        second = self.contract("C-GOLD", "TEA", 700, max_qty=10)
        self.assertEqual((first, second), ("CT-000001", "CT-000002"))
        self.assertEqual(contract_usage(self.store, first), usage(0, None))
        self.assertEqual(contract_usage(self.store, second), usage(0, 10))
        self.assertEqual(self.store.audit.kinds(ref=first), ["contract.added"])
        self.store.audit.verify()

    def test_r91_customer_and_product_must_exist(self):
        with self.assertRaises(NotFoundError):
            self.contract("C-NOPE")
        with self.assertRaises(NotFoundError):
            self.contract(sku="NOPE")
        self.assertNotIn("CT", self.store.sequences)

    def test_r91_terms_are_validated(self):
        for price in (-1, 1.5, True, "800", None):
            with self.assertRaises(ValidationError):
                self.contract(price=price)
        for terms in ({"min_qty": 0}, {"min_qty": 2.0}, {"max_qty": 0},
                      {"min_qty": 5, "max_qty": 4}, {"max_qty": True},
                      {"valid_from": START, "valid_to": date(2024, 2, 29)}):
            with self.assertRaises(ValidationError):
                self.contract(**terms)
        self.assertNotIn("CT", self.store.sequences)
        self.assertEqual(len(self.store.audit.events(kind="contract.added")), 0)

    def test_r91_boundary_terms_are_accepted(self):
        self.assertEqual(self.contract(price=0), "CT-000001")
        self.assertEqual(self.contract(min_qty=5, max_qty=5), "CT-000002")
        self.assertEqual(self.contract(valid_from=START, valid_to=START), "CT-000003")

    def test_r91_usage_of_unknown_contract(self):
        with self.assertRaises(NotFoundError):
            contract_usage(self.store, "CT-000009")


class PrecedenceTests(ContractCase):
    def test_r92_contract_price_replaces_the_list_price(self):
        self.contract()
        self.assertEqual(self.amounts(self.priced([("WIDGET", 4)])[0]),
                         (850, 3400, 0, 0, 3400))
        self.assertEqual(self.amounts(self.priced([("WIDGET", 60)])[0]),
                         (850, 51000, 0, 0, 51000))

    def test_r92_contract_price_is_used_even_when_higher(self):
        self.contract(price=1100)
        self.assertEqual(self.amounts(self.priced([("WIDGET", 10)])[0]),
                         (1100, 11000, 0, 0, 11000))

    def test_r92_contract_belongs_to_one_customer(self):
        self.contract()
        self.assertEqual(self.amounts(self.priced([("WIDGET", 4)], "C-SIL")[0]),
                         (1000, 4000, 200, 0, 3800))

    def test_r92_contract_line_gets_no_tier_discount(self):
        self.contract("C-GOLD")
        lines = self.priced([("WIDGET", 4), ("TEA", 2)], "C-GOLD")
        self.assertEqual([self.amounts(line) for line in lines],
                         [(850, 3400, 0, 0, 3400), (799, 1598, 160, 0, 1438)])

    def test_r92_validity_dates_are_inclusive(self):
        self.contract(valid_from=date(2024, 3, 5), valid_to=date(2024, 3, 10))
        seen = [self.priced([("WIDGET", 1)], on_date=date(2024, 3, day))[0].unit_price
                for day in (4, 5, 10, 11)]
        self.assertEqual(seen, [1000, 850, 850, 1000])

    def test_r92_open_ended_contract(self):
        self.contract(valid_from=date(2024, 3, 5))
        self.assertEqual(
            self.priced([("WIDGET", 1)], on_date=date(2030, 1, 1))[0].unit_price, 850)
        self.assertEqual(self.priced([("WIDGET", 1)])[0].unit_price, 1000)

    def test_r92_minimum_quantity(self):
        self.contract(price=700, min_qty=10)
        self.assertEqual([line.unit_price for line in
                          self.priced([("WIDGET", 9), ("WIDGET", 10)])], [1000, 700])

    def test_r92_greatest_minimum_quantity_wins(self):
        self.contract(price=950)
        self.contract(price=870, min_qty=10)
        self.assertEqual([line.unit_price for line in
                          self.priced([("WIDGET", 12), ("WIDGET", 5)])], [870, 950])

    def test_r92_ties_go_to_latest_start_then_latest_added(self):
        self.contract(price=950)
        self.contract(price=930, valid_from=date(2024, 2, 1))
        self.contract(price=940, valid_from=date(2024, 2, 1))
        self.assertEqual(self.priced([("WIDGET", 1)])[0].unit_price, 940)
        self.assertEqual(
            self.priced([("WIDGET", 1)], on_date=date(2024, 1, 15))[0].unit_price, 950)

    def test_r92_parent_contract_covers_variants(self):
        self.contract()
        self.assertEqual(self.amounts(self.priced([("WIDGET-RED", 2)])[0]),
                         (850, 1700, 0, 0, 1700))

    def test_r92_variant_contract_is_preferred_and_does_not_cover_the_parent(self):
        self.contract(price=870, min_qty=2)
        self.contract(sku="WIDGET-RED", price=990)
        lines = self.priced([("WIDGET-RED", 2), ("WIDGET", 2), ("WIDGET", 1)])
        self.assertEqual([line.unit_price for line in lines], [990, 870, 1000])

    def test_r92_contract_needs_no_list_price(self):
        self.store.catalog.add_product(Product(sku="SPECIAL", name="Special"))
        self.contract(sku="SPECIAL", price=1234)
        self.assertEqual(self.priced([("SPECIAL", 3)])[0].gross, 3702)
        with self.assertRaises(PriceNotFoundError):
            self.priced([("SPECIAL", 3)], "C-SIL")

    def test_r92_contract_on_a_product_that_is_not_discountable(self):
        self.contract("C-GOLD", "GIFT", 4500)
        self.assertEqual(self.amounts(self.priced([("GIFT", 2)], "C-GOLD")[0]),
                         (4500, 9000, 0, 0, 9000))

    def test_r27_r92_contract_below_cost_is_honoured(self):
        self.contract(price=300)
        line = self.priced([("WIDGET", 5)])[0]
        self.assertEqual((line.net, line.floor_applied), (1500, False))

    def test_r9_r92_quantity_rules_still_apply(self):
        self.contract(sku="CABLE", price=150)
        with self.assertRaises(ValidationError):
            self.priced([("CABLE", 3)])
        self.assertEqual(self.priced([("CABLE", 5)])[0].gross, 750)


class QuantityCapTests(ContractCase):
    def test_r92_cap_may_be_used_up_exactly(self):
        contract = self.contract(max_qty=10)
        first = place_order(self.store, "C-STD", [("WIDGET", 10)])
        second = place_order(self.store, "C-STD", [("WIDGET", 1)])
        self.assertEqual((first.lines[0].unit_price, second.lines[0].unit_price),
                         (850, 1000))
        self.assertEqual(contract_usage(self.store, contract), usage(10, 0))

    def test_r92_line_larger_than_what_is_left_is_list_priced_whole(self):
        contract = self.contract(max_qty=10)
        place_order(self.store, "C-STD", [("WIDGET", 4)])
        too_big = place_order(self.store, "C-STD", [("WIDGET", 7)])
        self.assertEqual((too_big.lines[0].unit_price, too_big.lines[0].gross),
                         (1000, 7000))
        self.assertEqual(contract_usage(self.store, contract), usage(4, 6))
        fits = place_order(self.store, "C-STD", [("WIDGET", 6)])
        self.assertEqual(fits.lines[0].unit_price, 850)
        self.assertEqual(contract_usage(self.store, contract), usage(10, 0))

    def test_r92_lines_of_one_document_share_the_cap(self):
        contract = self.contract(max_qty=10)
        lines = self.priced([("WIDGET", 6), ("WIDGET", 6), ("WIDGET", 4)])
        self.assertEqual([line.unit_price for line in lines], [850, 1000, 850])
        order = place_order(self.store, "C-STD", [("WIDGET", 6), ("WIDGET", 6)])
        self.assertEqual([line.unit_price for line in order.lines], [850, 1000])
        self.assertEqual(contract_usage(self.store, contract), usage(6, 4))

    def test_r92_exhausted_contract_gives_way_to_the_next_candidate(self):
        self.contract(price=950)
        capped = self.contract(price=800, min_qty=5, max_qty=10)
        first = place_order(self.store, "C-STD", [("WIDGET", 8)])
        second = place_order(self.store, "C-STD", [("WIDGET", 6)])
        third = place_order(self.store, "C-STD", [("WIDGET", 5), ("WIDGET", 2)])
        self.assertEqual(
            [line.unit_price for order in (first, second, third) for line in order.lines],
            [800, 950, 950, 950],
        )
        self.assertEqual(contract_usage(self.store, capped), usage(8, 2))
        self.assertEqual(contract_usage(self.store, "CT-000001"), usage(13, None))

    def test_r92_every_contract_is_considered_whatever_the_order_added(self):
        self.contract("C-SIL", price=500)
        capped = self.contract(price=800, min_qty=5, max_qty=6)
        self.contract(price=600, valid_from=date(2024, 6, 1))
        self.contract(price=950)
        self.assertEqual(self.priced([("WIDGET", 3)])[0].unit_price, 950)
        order = place_order(self.store, "C-STD", [("WIDGET", 6)])
        self.assertEqual(order.lines[0].unit_price, 800)
        self.assertEqual(contract_usage(self.store, capped), usage(6, 0))
        self.assertEqual(self.priced([("WIDGET", 5)])[0].unit_price, 950)
        self.assertEqual(
            self.priced([("WIDGET", 5)], on_date=date(2024, 6, 1))[0].unit_price, 600)

    def test_r92_variants_draw_on_the_parent_contract_cap(self):
        contract = self.contract(max_qty=5)
        order = place_order(self.store, "C-STD", [("WIDGET-RED", 3), ("WIDGET", 3)])
        self.assertEqual([line.unit_price for line in order.lines], [850, 1000])
        self.assertEqual(contract_usage(self.store, contract), usage(3, 2))

    def test_r93_pricing_and_quoting_consume_nothing(self):
        contract = self.contract(max_qty=10)
        self.priced([("WIDGET", 10)])
        quote = create_quote(self.store, "C-STD", [("WIDGET", 10)])
        self.assertEqual(quote.current.lines[0].unit_price, 850)
        self.assertEqual(contract_usage(self.store, contract), usage(0, 10))


class PromoTests(ContractCase):
    def setUp(self):
        super().setUp()
        self.contract()

    def test_r23_promo_skips_contract_lines(self):
        add_promo(self.store, "SAVE10")
        lines = self.priced([("WIDGET", 4), ("GADGET", 1)], promo_codes=["SAVE10"])
        self.assertEqual([self.amounts(line) for line in lines],
                         [(850, 3400, 0, 0, 3400), (2599, 2599, 0, 260, 2339)])

    def test_r23_promo_with_only_contract_lines_fails_and_consumes_nothing(self):
        add_promo(self.store, "SAVE10")
        before = json.dumps(self.store.to_dict(), sort_keys=True)
        with self.assertRaises(PromoError):
            place_order(self.store, "C-STD", [("WIDGET", 4)], ["SAVE10"])
        self.assertEqual(json.dumps(self.store.to_dict(), sort_keys=True), before)
        self.assertEqual(contract_usage(self.store, "CT-000001"), usage(0, None))

    def test_r23_promo_limited_to_the_contract_sku_has_no_eligible_line(self):
        add_promo(self.store, "WID10", skus=["WIDGET"])
        with self.assertRaises(PromoError):
            self.priced([("WIDGET", 4), ("GADGET", 1)], promo_codes=["WID10"])
        self.assertEqual(
            self.priced([("WIDGET", 4)], "C-SIL", ["WID10"])[0].promo_discount, 380)

    def test_r23_minimum_subtotal_ignores_contract_lines(self):
        add_promo(self.store, "BIG", min_subtotal=3000)
        with self.assertRaises(PromoError):
            self.priced([("WIDGET", 4), ("GADGET", 1)], promo_codes=["BIG"])
        lines = self.priced([("WIDGET", 4), ("GADGET", 2)], promo_codes=["BIG"])
        self.assertEqual([line.promo_discount for line in lines], [0, 520])

    def test_r25_promo_cap_is_based_on_lines_without_contract(self):
        add_promo(self.store, "OFF20", kind="fixed", value=2000)
        lines = self.priced([("WIDGET", 4), ("GADGET", 1)], promo_codes=["OFF20"])
        self.assertEqual([self.amounts(line) for line in lines],
                         [(850, 3400, 0, 0, 3400), (2599, 2599, 0, 780, 1819)])

    def test_r23_same_sku_with_and_without_contract(self):
        add_promo(self.store, "SAVE10")
        self.contract("C-SIL", price=840, max_qty=10)
        lines = self.priced([("WIDGET", 10), ("WIDGET", 2)], "C-SIL", ["SAVE10"])
        self.assertEqual([self.amounts(line) for line in lines],
                         [(840, 8400, 0, 0, 8400), (1000, 2000, 100, 190, 1710)])

    def test_r23_all_lines_under_contract_leave_the_promo_nothing(self):
        add_promo(self.store, "SAVE10")
        self.contract(price=840, min_qty=5, max_qty=10)
        items = [("WIDGET", 10), ("WIDGET", 6), ("WIDGET", 2)]
        self.assertEqual([line.unit_price for line in self.priced(items)],
                         [840, 850, 850])
        with self.assertRaises(PromoError):
            self.priced(items, promo_codes=["SAVE10"])


class ConsumptionTests(ContractCase):
    def setUp(self):
        super().setUp()
        self.contract_id = self.contract(max_qty=20)

    def used(self):
        return contract_usage(self.store, self.contract_id)

    def test_r93_placing_an_order_consumes_even_on_hold(self):
        add_customer(self.store, "C-LOW", credit_limit=1000)
        held_contract = self.contract("C-LOW", max_qty=20)
        order = place_order(self.store, "C-LOW", [("WIDGET", 5)])
        self.assertEqual((order.status, order.lines[0].unit_price), ("on_hold", 850))
        self.assertEqual(contract_usage(self.store, held_contract), usage(5, 15))
        cancel(self.store, order.id)
        self.assertEqual(contract_usage(self.store, held_contract), usage(0, 20))

    def test_r93_cancelling_gives_the_quantity_back(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 6), ("GADGET", 1)])
        self.assertEqual(self.used(), usage(6, 14))
        cancel(self.store, order.id)
        self.assertEqual(self.used(), usage(0, 20))

    def test_r93_closing_gives_back_only_the_unshipped_quantity(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 6)])
        ship_and_invoice(self.store, order.id, {1: 2})
        cancel(self.store, order.id)
        self.assertEqual((order.status, self.used()), ("closed", usage(2, 18)))

    def test_r93_returns_give_nothing_back(self):
        order = place_order(self.store, "C-STD", [("WIDGET", 6)])
        invoice = ship_and_invoice(self.store, order.id, {1: 6})
        create_return(self.store, invoice.number, {1: 3})
        create_return(self.store, invoice.number, {1: 3}, reason="faulty")
        self.assertEqual(self.used(), usage(6, 14))

    def test_r93_failed_order_consumes_nothing(self):
        with self.assertRaises(ValidationError):
            place_order(self.store, "C-STD", [("WIDGET", 6), ("CABLE", 3)])
        with self.assertRaises(ValidationError):
            place_order(self.store, "C-STD", [("WIDGET", 6)], shipping_method="drone")
        self.assertEqual((self.used(), self.store.orders), (usage(0, 20), {}))

    def test_r93_quantity_given_back_can_be_ordered_again(self):
        first = place_order(self.store, "C-STD", [("WIDGET", 15)])
        second = place_order(self.store, "C-STD", [("WIDGET", 10)])
        self.assertEqual(second.lines[0].unit_price, 900)
        cancel(self.store, first.id)
        third = place_order(self.store, "C-STD", [("WIDGET", 20)])
        self.assertEqual((third.lines[0].unit_price, self.used()), (850, usage(20, 0)))

    def test_r93_only_contract_lines_consume(self):
        place_order(self.store, "C-SIL", [("WIDGET", 6)])
        order = place_order(self.store, "C-STD", [("WIDGET", 25), ("GADGET", 1)])
        self.assertEqual(order.lines[0].unit_price, 900)
        self.assertEqual(self.used(), usage(0, 20))
        cancel(self.store, order.id)
        self.assertEqual(self.used(), usage(0, 20))


class QuoteTests(ContractCase):
    def accepted(self, items, customer="C-STD"):
        quote = create_quote(self.store, customer, items)
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        return quote

    def test_r45_r92_quote_respects_the_cap_at_quoting_time(self):
        contract = self.contract(max_qty=10)
        place_order(self.store, "C-STD", [("WIDGET", 5)])
        within = create_quote(self.store, "C-STD", [("WIDGET", 5)])
        beyond = create_quote(self.store, "C-STD", [("WIDGET", 6)])
        self.assertEqual((within.current.lines[0].unit_price,
                          beyond.current.lines[0].unit_price), (850, 1000))
        self.assertEqual(contract_usage(self.store, contract), usage(5, 5))

    def test_r50_conversion_keeps_the_price_of_an_expired_contract(self):
        contract = self.contract(valid_to=date(2024, 3, 10))
        quote = self.accepted([("WIDGET", 4)])
        self.store.clock.set(date(2024, 3, 20))
        order = convert_quote(self.store, quote.id)
        self.assertEqual((order.lines[0].unit_price, order.lines[0].net, order.total),
                         (850, 3400, 5160))
        self.assertEqual(contract_usage(self.store, contract), usage(4, None))
        self.assertEqual(place_order(self.store, "C-STD", [("WIDGET", 4)]).total, 5880)

    def test_r50_conversion_may_exceed_the_cap(self):
        contract = self.contract(max_qty=10)
        quote = self.accepted([("WIDGET", 6)])
        place_order(self.store, "C-STD", [("WIDGET", 8)])
        order = convert_quote(self.store, quote.id)
        self.assertEqual(order.lines[0].unit_price, 850)
        self.assertEqual(contract_usage(self.store, contract), usage(14, 0))
        self.assertEqual(self.priced([("WIDGET", 1)])[0].unit_price, 1000)
        cancel(self.store, order.id)
        self.assertEqual(contract_usage(self.store, contract), usage(8, 2))

    def test_r48_revision_prices_against_the_contracts_of_the_day(self):
        quote = create_quote(self.store, "C-GOLD", [("WIDGET", 4)])
        self.contract("C-GOLD")
        revise_quote(self.store, quote.id, [("WIDGET", 4)])
        self.assertEqual([self.amounts(version.lines[0]) for version in quote.versions],
                         [(1000, 4000, 400, 0, 3600), (850, 3400, 0, 0, 3400)])

    def test_r50_converted_contract_line_stays_undiscounted(self):
        self.contract("C-STD")
        quote = self.accepted([("WIDGET", 4), ("TEA", 2)])
        self.store.customers.set_tier("C-STD", "gold")
        order = convert_quote(self.store, quote.id)
        self.assertEqual([(line.tier_discount, line.net) for line in order.lines],
                         [(0, 3400), (0, 1598)])
        fresh = place_order(self.store, "C-STD", [("WIDGET", 4), ("TEA", 2)])
        self.assertEqual([(line.tier_discount, line.net) for line in fresh.lines],
                         [(0, 3400), (160, 1438)])


class LoyaltyTests(ContractCase):
    def setUp(self):
        super().setUp()
        self.contract("C-GOLD", price=800)
        self.gold = self.store.customers.get("C-GOLD")

    def mixed_invoice(self):
        order = place_order(self.store, "C-GOLD", [("WIDGET", 10), ("TEA", 2)])
        self.assertEqual(order.total, 13270)
        return ship_and_invoice(self.store, order.id, {1: 10, 2: 2})

    def test_r74_contract_lines_earn_no_loyalty(self):
        invoice = self.mixed_invoice()
        record_payment(self.store, "C-GOLD", 13270)
        self.assertEqual((invoice.status, self.gold.loyalty_credit), ("paid", 29))

    def test_r74_invoice_of_contract_lines_only_earns_nothing(self):
        order = place_order(self.store, "C-GOLD", [("WIDGET", 10)])
        invoice = ship_and_invoice(self.store, order.id, {1: 10})
        record_payment(self.store, "C-GOLD", invoice.total)
        self.assertEqual((invoice.status, self.gold.loyalty_credit), ("paid", 0))
        self.assertNotIn("loyalty.adjusted", self.store.audit.kinds(ref=invoice.number))

    def test_r75_only_credits_on_other_lines_claw_loyalty_back(self):
        invoice = self.mixed_invoice()
        record_payment(self.store, "C-GOLD", 13270)
        create_return(self.store, invoice.number, {1: 5})
        self.assertEqual(self.gold.loyalty_credit, 29)
        create_return(self.store, invoice.number, {2: 1})
        self.assertEqual(self.gold.loyalty_credit, 14)
        create_return(self.store, invoice.number, {1: 5}, reason="faulty")
        self.assertEqual(self.gold.loyalty_credit, 14)

    def test_r74_r76_redeemed_loyalty_reduces_the_earning_base(self):
        invoice = self.mixed_invoice()
        self.gold.loyalty_credit = 500
        redeem_loyalty(self.store, invoice.number, 500)
        record_payment(self.store, "C-GOLD", 12770)
        self.assertEqual((invoice.status, self.gold.loyalty_credit), ("paid", 19))

    def test_r74_earning_base_does_not_go_below_zero(self):
        invoice = self.mixed_invoice()
        self.gold.loyalty_credit = 2000
        redeem_loyalty(self.store, invoice.number, 2000)
        record_payment(self.store, "C-GOLD", 11270)
        self.assertEqual((invoice.status, self.gold.loyalty_credit), ("paid", 0))

    def test_r74_credit_before_payment_on_a_contract_line_keeps_the_base(self):
        invoice = self.mixed_invoice()
        create_return(self.store, invoice.number, {1: 4}, reason="faulty")
        record_payment(self.store, "C-GOLD", invoice.balance)
        self.assertEqual((invoice.status, self.gold.loyalty_credit), ("paid", 29))


class ReturnFeeTests(ContractCase):
    def setUp(self):
        super().setUp()
        self.contract()

    def invoice(self, items):
        order = place_order(self.store, "C-STD", items)
        return ship_and_invoice(
            self.store, order.id, {line.line_no: line.qty for line in order.lines})

    def test_r80_contract_goods_pay_the_contract_restocking_fee(self):
        invoice = self.invoice([("WIDGET", 4)])
        record = create_return(self.store, invoice.number, {1: 2})
        self.assertEqual(
            (record.lines[0].taxable, record.lines[0].tax, record.fee,
             record.refund_total), (1700, 340, 425, 1615))
        self.assertEqual(self.store.inventory.on_hand("WIDGET"), 58)

    def test_r80_damaged_and_faulty_contract_goods_follow_the_usual_rates(self):
        invoice = self.invoice([("WIDGET", 4)])
        damaged = create_return(self.store, invoice.number, {1: 2}, condition="damaged")
        self.assertEqual((damaged.fee, damaged.refund_total), (850, 1190))
        faulty = create_return(self.store, invoice.number, {1: 2}, reason="faulty")
        self.assertEqual((faulty.fee, faulty.shipping, faulty.refund_total),
                         (0, 450, 2580))

    def test_r80_each_line_of_a_mixed_return_has_its_own_rate(self):
        invoice = self.invoice([("WIDGET", 4), ("GADGET", 2)])
        record = create_return(self.store, invoice.number, {1: 2, 2: 1})
        self.assertEqual([line.fee for line in record.lines], [425, 390])
        self.assertEqual((record.fee, record.refund_total), (815, 4344))

    def test_r80_fee_rate_is_a_setting(self):
        self.assertEqual(self.store.config.contract_restocking_fee_bps, 2500)
        self.store.config.contract_restocking_fee_bps = 1000
        invoice = self.invoice([("WIDGET", 4), ("GADGET", 2)])
        record = create_return(self.store, invoice.number, {1: 2, 2: 1})
        self.assertEqual([line.fee for line in record.lines], [170, 390])

    def test_r80_goods_bought_at_list_price_keep_the_usual_fee(self):
        order = place_order(self.store, "C-SIL", [("WIDGET", 4)])
        invoice = ship_and_invoice(self.store, order.id, {1: 4})
        record = create_return(self.store, invoice.number, {1: 2})
        self.assertEqual((record.lines[0].taxable, record.fee), (1900, 285))


class ContractReportTests(ContractCase):
    def row(self, contract, customer, sku, unit_price, max_qty, consumed, remaining,
            billed):
        return {"contract": contract, "customer": customer, "sku": sku,
                "unit_price": unit_price, "max_qty": max_qty, "consumed": consumed,
                "remaining": remaining, "billed": billed}

    def test_r96_empty_report(self):
        self.assertEqual(contract_report(self.store), [])

    def test_r96_rows_by_contract_id(self):
        self.contract(max_qty=10)
        self.contract("C-GOLD", "TEA", 700)
        self.assertEqual(
            contract_report(self.store),
            [self.row("CT-000001", "C-STD", "WIDGET", 850, 10, 0, 10, 0),
             self.row("CT-000002", "C-GOLD", "TEA", 700, None, 0, None, 0)],
        )

    def test_r96_consumed_and_billed(self):
        self.contract(max_qty=10)
        self.contract("C-GOLD", "TEA", 700)
        order = place_order(self.store, "C-STD", [("WIDGET", 4), ("GADGET", 1)])
        place_order(self.store, "C-GOLD", [("TEA", 3)])
        invoice = ship_and_invoice(self.store, order.id, {1: 3, 2: 1})
        self.assertEqual(
            contract_report(self.store),
            [self.row("CT-000001", "C-STD", "WIDGET", 850, 10, 4, 6, 2550),
             self.row("CT-000002", "C-GOLD", "TEA", 700, None, 3, None, 0)],
        )
        ship_and_invoice(self.store, order.id, {1: 1})
        create_return(self.store, invoice.number, {1: 2, 2: 1})
        self.assertEqual(contract_report(self.store)[0]["billed"], 1700)
        issue_credit_note(self.store, invoice.number,
                          lines=[CreditLine(line_no=1, qty=0, taxable=100, tax=20)])
        self.assertEqual(contract_report(self.store)[0]["billed"], 1600)

    def test_r96_over_consumed_contract_has_nothing_remaining(self):
        self.contract(max_qty=5)
        quote = create_quote(self.store, "C-STD", [("WIDGET", 4)])
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        place_order(self.store, "C-STD", [("WIDGET", 3)])
        convert_quote(self.store, quote.id)
        self.assertEqual(contract_report(self.store),
                         [self.row("CT-000001", "C-STD", "WIDGET", 850, 5, 7, 0, 0)])


class PersistenceTests(ContractCase):
    def setUp(self):
        super().setUp()
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = os.path.join(self.directory.name, "store.json")

    def busy(self):
        self.contract(max_qty=10, valid_to=date(2024, 12, 31))
        self.contract("C-GOLD", "TEA", 700)
        order = place_order(self.store, "C-STD", [("WIDGET", 4), ("GADGET", 1)])
        ship_and_invoice(self.store, order.id, {1: 2})
        create_quote(self.store, "C-GOLD", [("TEA", 3)])
        return order

    def test_r85_contracts_survive_a_round_trip(self):
        self.busy()
        self.store.save(self.path)
        loaded = Store.load(self.path, Clock(self.store.today))
        self.assertEqual(loaded.to_dict(), self.store.to_dict())
        self.assertEqual(contract_usage(loaded, "CT-000001"), usage(4, 6))
        self.assertEqual(contract_report(loaded), contract_report(self.store))
        customer = loaded.customers.get("C-STD")
        self.assertEqual(
            [price_lines(loaded, customer, [("WIDGET", 6)], on_date=day).lines[0]
             .unit_price for day in (date(2024, 12, 31), date(2025, 1, 1))],
            [850, 1000])
        self.assertEqual(add_contract(loaded, "C-SIL", "TEA", 600, START), "CT-000003")

    def test_r85_loaded_store_carries_on_like_the_original(self):
        order = self.busy()
        self.store.save(self.path)
        loaded = Store.load(self.path, Clock(self.store.today))
        for each in (self.store, loaded):
            invoice = each.invoices["INV-2024-0001"]
            record_payment(each, "C-STD", invoice.total)
            record = create_return(each, invoice.number, {1: 1})
            self.assertEqual(record.fee, 213)
            cancel(each, order.id)
            self.assertEqual(contract_usage(each, "CT-000001"), usage(2, 8))
            again = place_order(each, "C-STD", [("WIDGET", 8)])
            self.assertEqual(again.lines[0].unit_price, 850)
        self.assertEqual(loaded.to_dict(), self.store.to_dict())

    def test_r85_saving_twice_is_byte_identical(self):
        self.busy()
        self.store.save(self.path)
        with open(self.path, encoding="utf-8") as handle:
            first = handle.read()
        Store.load(self.path, Clock(self.store.today)).save(self.path)
        with open(self.path, encoding="utf-8") as handle:
            self.assertEqual(handle.read(), first)
        data = json.loads(first)
        self.assertEqual(data["schema_version"], 3)
        self.assertEqual(len(data["contracts"]), 2)

    def test_r86_contracts_section_is_required_and_checked(self):
        self.busy()
        data = self.store.to_dict()
        del data["contracts"]
        with self.assertRaises(SchemaError):
            Store.from_dict(data, Clock(START))
        data = self.store.to_dict()
        data["contracts"][0]["colour"] = "red"
        with self.assertRaises(SchemaError):
            Store.from_dict(data, Clock(START))
        data = self.store.to_dict()
        data["contracts"][0]["valid_from"] = "January"
        with self.assertRaises(SchemaError):
            Store.from_dict(data, Clock(START))


class Version2FileTests(unittest.TestCase):
    """A file saved by the previous version: see fixtures/store_v2.json.

    It holds SO-000001 (C-SIL, shipped and paid), SO-000002 (C-GOLD, TEA x 5
    and WIDGET x 1, the widget reserved in MAIN), SO-000003 (C-STD, GADGET
    x 3, one invoiced as INV-2024-0002: taxable 2599, tax 520, unpaid) and
    SO-000004 (C-LOW, on hold), saved on 2024-03-03.
    """

    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(FIXTURE_DAY))

    def test_r86_version_2_file_loads_as_version_3(self):
        with open(FIXTURE, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["schema_version"], 2)
        self.assertEqual(SCHEMA_VERSION, 3)
        data = self.store.to_dict()
        self.assertEqual((data["schema_version"], data["contracts"]), (3, []))
        self.assertEqual([order.total for order in self.store.orders.values()],
                         [2652, 5455, 10436, 7080])
        self.assertEqual(self.store.config.contract_restocking_fee_bps, 2500)
        self.assertEqual(contract_report(self.store), [])
        self.store.audit.verify()

    def test_r86_migrated_invoices_keep_the_usual_fee_and_loyalty(self):
        record = create_return(self.store, "INV-2024-0002", {1: 1})
        self.assertEqual((record.fee, record.refund_total), (390, 2729))
        invoice = ship_and_invoice(self.store, "SO-000002", {2: 1})
        self.assertEqual((invoice.lines[0].taxable, invoice.total), (900, 1180))
        record_payment(self.store, "C-GOLD", 1180)
        self.assertEqual(self.store.customers.get("C-GOLD").loyalty_credit, 18)

    def test_r86_contracts_can_be_added_to_a_migrated_store(self):
        contract = add_contract(self.store, "C-STD", "GADGET", 2000, FIXTURE_DAY,
                                max_qty=4)
        self.assertEqual(contract, "CT-000001")
        order = place_order(self.store, "C-STD", [("GADGET", 2)])
        self.assertEqual((order.id, order.lines[0].net), ("SO-000005", 4000))
        cancel(self.store, "SO-000003")
        self.assertEqual(contract_usage(self.store, contract), usage(2, 2))
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "store.json")
        self.store.save(path)
        loaded = Store.load(path, Clock(FIXTURE_DAY))
        self.assertEqual(loaded.to_dict(), self.store.to_dict())
        self.assertEqual(contract_usage(loaded, contract), usage(2, 2))


if __name__ == "__main__":
    unittest.main()
