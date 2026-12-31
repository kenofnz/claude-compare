import unittest
from datetime import date, timedelta

from workshop.catalog import PriceEntry
from workshop.errors import (
    InvalidStateError,
    NotFoundError,
    PromoError,
    QuoteExpiredError,
    ValidationError,
)
from workshop.orders import place_order
from workshop.quotes import (
    accept_quote,
    convert_quote,
    create_quote,
    expire_quotes,
    quote_totals,
    reject_quote,
    revise_quote,
    send_quote,
)

from .support import START, add_customer, add_promo, make_store, stock


class QuoteCase(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.inv = self.store.inventory

    def accepted(self, customer_id="C-STD", items=(("WIDGET", 2),), **options):
        quote = create_quote(self.store, customer_id, list(items), **options)
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        return quote


class CreationTests(QuoteCase):
    def test_r45_new_quote(self):
        quote = create_quote(self.store, "C-SIL", [("WIDGET", 3)])
        version = quote.current
        self.assertEqual((quote.id, quote.status, len(quote.versions)),
                         ("Q-000001", "draft", 1))
        self.assertEqual((version.number, version.created_on, version.valid_until),
                         (1, START, date(2024, 3, 31)))
        self.assertEqual((version.tier, version.subtotal), ("silver", 2850))
        self.assertEqual(create_quote(self.store, "C-STD", [("TEA", 1)]).id, "Q-000002")

    def test_r45_validity_days_from_config(self):
        self.store.config.quote_validity_days = 0
        quote = create_quote(self.store, "C-STD", [("WIDGET", 1)])
        self.assertEqual(quote.current.valid_until, START)

    def test_r45_quote_does_not_consume_promo_usage(self):
        promo = add_promo(self.store, "ONCE", usage_limit=1)
        create_quote(self.store, "C-STD", [("WIDGET", 1)], ["ONCE"])
        create_quote(self.store, "C-STD", [("WIDGET", 1)], ["ONCE"])
        self.assertEqual(promo.used, 0)

    def test_r45_invalid_input_creates_nothing(self):
        with self.assertRaises(NotFoundError):
            create_quote(self.store, "C-NONE", [("WIDGET", 1)])
        with self.assertRaises(ValidationError):
            create_quote(self.store, "C-STD", [("WIDGET", 1)], shipping_method="drone")
        with self.assertRaises(PromoError):
            create_quote(self.store, "C-STD", [("WIDGET", 1)], ["NOPE"])
        self.assertEqual(self.store.quotes, {})
        self.assertEqual(self.store.sequences, {})

    def test_r52_quote_totals_estimate(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 2)])
        self.assertEqual(
            quote_totals(self.store, quote.id),
            {"subtotal": 2000, "taxable": 2000, "tax": 400, "shipping": 500,
             "shipping_tax": 100, "total": 3000},
        )


class StatusTests(QuoteCase):
    def test_r46_happy_path(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 2)])
        self.assertEqual(send_quote(self.store, quote.id).status, "sent")
        self.assertEqual(accept_quote(self.store, quote.id).status, "accepted")
        stock(self.store, "WIDGET", 2)
        order = convert_quote(self.store, quote.id)
        self.assertEqual((quote.status, quote.order_id), ("converted", order.id))

    def test_r46_reject_only_from_sent(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 2)])
        with self.assertRaises(InvalidStateError):
            reject_quote(self.store, quote.id)
        send_quote(self.store, quote.id)
        self.assertEqual(reject_quote(self.store, quote.id).status, "rejected")
        with self.assertRaises(InvalidStateError):
            accept_quote(self.store, quote.id)

    def test_r46_invalid_transitions(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 2)])
        for action in (accept_quote, convert_quote):
            with self.assertRaises(InvalidStateError):
                action(self.store, quote.id)
        send_quote(self.store, quote.id)
        for action in (send_quote, convert_quote):
            with self.assertRaises(InvalidStateError):
                action(self.store, quote.id)
        accept_quote(self.store, quote.id)
        for action in (send_quote, accept_quote, reject_quote):
            with self.assertRaises(InvalidStateError):
                action(self.store, quote.id)
        self.assertEqual(quote.status, "accepted")

    def test_r46_converted_quote_cannot_convert_again(self):
        quote = self.accepted()
        convert_quote(self.store, quote.id)
        with self.assertRaises(InvalidStateError):
            convert_quote(self.store, quote.id)
        self.assertEqual(len(self.store.orders), 1)

    def test_r46_unknown_quote(self):
        with self.assertRaises(NotFoundError):
            send_quote(self.store, "Q-999999")


class ExpiryTests(QuoteCase):
    def test_r47_valid_through_last_day(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 2)])
        self.store.clock.set(date(2024, 3, 31))
        send_quote(self.store, quote.id)
        accept_quote(self.store, quote.id)
        self.assertEqual(convert_quote(self.store, quote.id).quote_id, quote.id)

    def test_r47_accept_after_expiry_marks_expired(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 2)])
        send_quote(self.store, quote.id)
        self.store.clock.set(date(2024, 4, 1))
        with self.assertRaises(QuoteExpiredError):
            accept_quote(self.store, quote.id)
        self.assertEqual(quote.status, "expired")
        self.assertEqual(self.store.audit.kinds(ref=quote.id)[-1], "quote.expired")

    def test_r47_send_and_convert_after_expiry(self):
        draft = create_quote(self.store, "C-STD", [("WIDGET", 2)])
        accepted = self.accepted()
        self.store.clock.set(date(2024, 4, 1))
        with self.assertRaises(QuoteExpiredError):
            send_quote(self.store, draft.id)
        with self.assertRaises(QuoteExpiredError):
            convert_quote(self.store, accepted.id)
        self.assertEqual((draft.status, accepted.status), ("expired", "expired"))
        self.assertEqual(self.store.orders, {})

    def test_r47_expire_quotes_batch(self):
        draft = create_quote(self.store, "C-STD", [("WIDGET", 1)])
        accepted = self.accepted()
        rejected = create_quote(self.store, "C-STD", [("WIDGET", 1)])
        send_quote(self.store, rejected.id)
        reject_quote(self.store, rejected.id)
        self.store.clock.set(date(2024, 3, 31))
        self.assertEqual(expire_quotes(self.store), [])
        self.store.clock.advance(1)
        self.assertEqual(expire_quotes(self.store), [draft.id, accepted.id])
        self.assertEqual(rejected.status, "rejected")
        self.assertEqual(expire_quotes(self.store), [])


class RevisionTests(QuoteCase):
    def test_r48_revision_adds_version_and_returns_to_draft(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 2)])
        send_quote(self.store, quote.id)
        self.store.clock.advance(5)
        revise_quote(self.store, quote.id, [("WIDGET", 3)])
        self.assertEqual(quote.status, "draft")
        self.assertEqual([v.number for v in quote.versions], [1, 2])
        self.assertEqual(quote.versions[0].subtotal, 2000)
        self.assertEqual(quote.current.subtotal, 3000)
        self.assertEqual(quote.current.valid_until, date(2024, 4, 5))

    def test_r48_revision_reprices_at_current_price_and_tier(self):
        self.store.catalog.add_price(
            "retail",
            PriceEntry(sku="WIDGET", min_qty=1, unit_price=1200,
                       valid_from=date(2024, 3, 10)),
        )
        quote = create_quote(self.store, "C-STD", [("WIDGET", 2)])
        self.store.clock.set(date(2024, 3, 10))
        self.store.customers.set_tier("C-STD", "silver")
        revise_quote(self.store, quote.id, [("WIDGET", 2)])
        line = quote.current.lines[0]
        self.assertEqual((line.unit_price, line.tier_discount, line.net), (1200, 120, 2280))
        self.assertEqual(quote.current.tier, "silver")
        self.assertEqual(quote.versions[0].lines[0].net, 2000)

    def test_r48_expired_quote_can_be_revised(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 2)])
        self.store.clock.set(date(2024, 4, 1))
        expire_quotes(self.store)
        revise_quote(self.store, quote.id, [("WIDGET", 2)])
        self.assertEqual(quote.status, "draft")
        self.assertEqual(quote.current.valid_until, date(2024, 5, 1))
        send_quote(self.store, quote.id)

    def test_r48_accepted_rejected_converted_cannot_be_revised(self):
        accepted = self.accepted()
        rejected = create_quote(self.store, "C-STD", [("WIDGET", 1)])
        send_quote(self.store, rejected.id)
        reject_quote(self.store, rejected.id)
        converted = self.accepted()
        convert_quote(self.store, converted.id)
        for quote in (accepted, rejected, converted):
            with self.assertRaises(InvalidStateError):
                revise_quote(self.store, quote.id, [("WIDGET", 1)])
            self.assertEqual(len(quote.versions), 1)

    def test_r48_failed_revision_leaves_quote_untouched(self):
        stock(self.store, "WIDGET", 5)
        quote = create_quote(self.store, "C-STD", [("WIDGET", 2)], hold_stock=True)
        send_quote(self.store, quote.id)
        with self.assertRaises(ValidationError):
            revise_quote(self.store, quote.id, [("CABLE", 3)])
        self.assertEqual((quote.status, len(quote.versions)), ("sent", 1))
        self.assertEqual(self.inv.reserved_for(quote.id), 2)


class HoldTests(QuoteCase):
    def setUp(self):
        super().setUp()
        stock(self.store, "WIDGET", 5)

    def test_r49_hold_expires_after_hold_days(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 3)], hold_stock=True)
        self.assertEqual(self.inv.reserved_for(quote.id), 3)
        self.assertEqual({r.expires for r in self.inv.reservations},
                         {date(2024, 3, 8)})
        self.assertEqual(self.inv.available("WIDGET", "MAIN", date(2024, 3, 8)), 2)
        self.assertEqual(self.inv.available("WIDGET", "MAIN", date(2024, 3, 9)), 5)

    def test_r49_hold_never_outlives_the_quote(self):
        self.store.config.quote_validity_days = 3
        create_quote(self.store, "C-STD", [("WIDGET", 3)], hold_stock=True)
        self.assertEqual(self.inv.reservations[0].expires, date(2024, 3, 4))

    def test_r49_no_hold_unless_requested(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 3)])
        self.assertEqual(self.inv.reserved_for(quote.id), 0)

    def test_r38_r49_partial_hold_without_backorder(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 8)], hold_stock=True)
        self.assertEqual(self.inv.reserved_for(quote.id), 5)
        self.assertEqual(self.inv.backorders, [])

    def test_r49_revision_replaces_holds(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 4)], hold_stock=True)
        self.store.clock.advance(2)
        revise_quote(self.store, quote.id, [("WIDGET", 1), ("WIDGET", 2)])
        held = sorted((r.line_no, r.qty, r.expires) for r in self.inv.reservations)
        self.assertEqual(held, [(1, 1, date(2024, 3, 10)), (2, 2, date(2024, 3, 10))])

    def test_r39_r49_reject_releases_hold_to_backorders(self):
        quote = create_quote(self.store, "C-STD", [("WIDGET", 4)], hold_stock=True)
        send_quote(self.store, quote.id)
        order = place_order(self.store, "C-SIL", [("WIDGET", 3)])
        self.assertEqual(self.inv.backordered(order.id), 2)
        reject_quote(self.store, quote.id)
        self.assertEqual(self.inv.reserved_for(quote.id), 0)
        self.assertEqual(self.inv.reserved_for(order.id), 3)

    def test_r47_r49_expiry_releases_hold(self):
        self.store.config.hold_days = 60
        quote = create_quote(self.store, "C-STD", [("WIDGET", 4)], hold_stock=True)
        self.assertEqual(self.inv.reservations[0].expires, date(2024, 3, 31))
        self.store.clock.set(date(2024, 4, 1))
        expire_quotes(self.store)
        self.assertEqual(self.inv.reserved_for(quote.id), 0)
        self.assertEqual(self.inv.reservations, [])


class ConversionTests(QuoteCase):
    def test_r50_prices_and_discounts_are_locked(self):
        add_promo(self.store, "SAVE10", valid_to=date(2024, 3, 5))
        self.store.catalog.add_price(
            "retail",
            PriceEntry(sku="WIDGET", min_qty=1, unit_price=1200,
                       valid_from=date(2024, 3, 10)),
        )
        quote = self.accepted("C-SIL", [("WIDGET", 3)], promo_codes=["SAVE10"])
        self.store.clock.set(date(2024, 3, 15))
        self.store.customers.set_tier("C-SIL", "standard")
        order = convert_quote(self.store, quote.id)
        line = order.lines[0]
        self.assertEqual(
            (line.unit_price, line.gross, line.tier_discount, line.promo_discount,
             line.net),
            (1000, 3000, 150, 285, 2565),
        )
        self.assertEqual(order.placed_on, date(2024, 3, 15))
        self.assertEqual(order.promo_codes, ["SAVE10"])
        self.assertEqual(line.tax, 513)

    def test_r50_tax_and_shipping_are_evaluated_at_conversion(self):
        quote = self.accepted("C-STD", [("WIDGET", 2)])
        self.assertEqual(quote_totals(self.store, quote.id)["total"], 3000)
        customer = self.store.customers.get("C-STD")
        customer.tax_exempt = True
        customer.tier = "gold"
        self.store.config.free_shipping_threshold = 4000
        order = convert_quote(self.store, quote.id)
        self.assertEqual((order.lines[0].net, order.lines[0].tax), (2000, 0))
        self.assertEqual((order.shipping_charge, order.shipping_tax), (0, 0))
        self.assertEqual(order.total, 2000)

    def test_r50_promo_usage_counted_without_limit_check(self):
        promo = add_promo(self.store, "ONCE", usage_limit=1)
        quote = self.accepted("C-STD", [("WIDGET", 1)], promo_codes=["ONCE"])
        place_order(self.store, "C-SIL", [("WIDGET", 1)], ["ONCE"])
        self.assertEqual(promo.used, 1)
        convert_quote(self.store, quote.id)
        self.assertEqual(promo.used, 2)

    def test_r49_r50_order_takes_the_held_stock(self):
        stock(self.store, "WIDGET", 3)
        quote = self.accepted("C-STD", [("WIDGET", 3)], hold_stock=True)
        other = place_order(self.store, "C-SIL", [("WIDGET", 2)])
        self.assertEqual(self.inv.backordered(other.id), 2)
        order = convert_quote(self.store, quote.id)
        self.assertEqual(self.inv.reserved_for(quote.id), 0)
        self.assertEqual(self.inv.reserved_for(order.id), 3)
        self.assertEqual(self.inv.backordered(other.id), 2)
        self.assertEqual({r.expires for r in self.inv.reservations}, {None})

    def test_r50_r53_converted_order_can_go_on_hold_and_lose_stock(self):
        stock(self.store, "WIDGET", 3)
        add_customer(self.store, "C-LOW", credit_limit=100)
        quote = self.accepted("C-LOW", [("WIDGET", 3)], hold_stock=True)
        other = place_order(self.store, "C-SIL", [("WIDGET", 2)])
        order = convert_quote(self.store, quote.id)
        self.assertEqual(order.status, "on_hold")
        self.assertEqual(self.inv.reserved_for(order.id), 0)
        self.assertEqual(self.inv.reserved_for(other.id), 2)

    def test_r50_lines_are_copied_not_shared(self):
        quote = self.accepted("C-STD", [("WIDGET", 2)])
        order = convert_quote(self.store, quote.id)
        order.lines[0].qty_shipped = 1
        self.assertEqual(quote.current.lines[0].qty, 2)
        self.assertEqual((order.quote_id, order.lines[0].line_no), (quote.id, 1))



class QuoteDefaultTests(unittest.TestCase):
    def test_r45_r49_quote_defaults(self):
        from workshop.quotes import Quote

        quote = Quote(id="Q-1", customer_id="C", status="draft", versions=[])
        self.assertEqual((quote.hold_stock, quote.shipping_method, quote.order_id),
                         (False, "standard", None))

if __name__ == "__main__":
    unittest.main()
