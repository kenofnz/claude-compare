import unittest
from datetime import date

from workshop.errors import (
    InvalidStateError,
    MoneyError,
    NotFoundError,
    ValidationError,
)
from workshop.invoicing import (
    CreditLine,
    apply_account_credit,
    invoice_shipment,
    issue_credit_note,
    open_invoices,
    record_payment,
    redeem_loyalty,
)
from workshop.orders import cancel, place_order, ship

from .support import (
    START,
    add_customer,
    add_promo,
    make_store,
    ship_and_invoice,
    stock,
)


class InvoicingCase(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        for sku in ("WIDGET", "GADGET", "TEA"):
            stock(self.store, sku, 30)

    def customer(self, customer_id):
        return self.store.customers.get(customer_id)

    def widget_invoice(self, customer_id="C-STD", qty=2):
        """Invoice for widgets shipped in full (3000 for two, C-STD)."""
        order = place_order(self.store, customer_id, [("WIDGET", qty)])
        return ship_and_invoice(self.store, order.id, {1: qty})


class IssueTests(InvoicingCase):
    def test_r66_numbers_and_due_date(self):
        first = self.widget_invoice()
        second = self.widget_invoice()
        self.assertEqual((first.number, second.number),
                         ("INV-2024-0001", "INV-2024-0002"))
        self.assertEqual((first.issued_on, first.due_on), (START, date(2024, 3, 31)))
        self.assertEqual((first.status, first.order_id, first.shipment_id),
                         ("open", "SO-000001", "SH-000001"))
        self.assertEqual(self.store.shipments["SH-000001"].invoice_number, first.number)

    def test_r66_numbering_restarts_each_year(self):
        self.widget_invoice()
        self.store.clock.set(date(2025, 1, 2))
        self.assertEqual(self.widget_invoice().number, "INV-2025-0001")
        self.assertEqual(self.widget_invoice().number, "INV-2025-0002")

    def test_r66_terms_days_set_due_date(self):
        add_customer(self.store, "C-COD", terms_days=0)
        add_customer(self.store, "C-N60", terms_days=60)
        self.assertEqual(self.widget_invoice("C-COD").due_on, START)
        self.assertEqual(self.widget_invoice("C-N60").due_on, date(2024, 4, 30))

    def test_r66_shipment_invoiced_only_once(self):
        invoice = self.widget_invoice()
        with self.assertRaises(InvalidStateError):
            invoice_shipment(self.store, invoice.shipment_id)
        with self.assertRaises(NotFoundError):
            invoice_shipment(self.store, "SH-999999")
        self.assertEqual(len(self.store.invoices), 1)

    def test_r67_partial_shipments_prorate_line_amounts(self):
        order = place_order(self.store, "C-SIL", [("GADGET", 3)])
        self.assertEqual(order.total, 9968)
        invoices = [ship_and_invoice(self.store, order.id, {1: 1}) for _ in range(3)]
        lines = [invoice.lines[0] for invoice in invoices]
        self.assertEqual([line.gross for line in lines], [2599, 2599, 2599])
        self.assertEqual([line.discount for line in lines], [130, 130, 130])
        self.assertEqual([line.taxable for line in lines], [2469, 2469, 2469])
        self.assertEqual([line.tax for line in lines], [494, 493, 494])
        self.assertEqual([invoice.total for invoice in invoices], [3323, 3322, 3323])
        self.assertEqual(sum(invoice.total for invoice in invoices), order.total)

    def test_r67_proration_follows_invoicing_order(self):
        order = place_order(self.store, "C-SIL", [("GADGET", 3)])
        one = ship(self.store, order.id, "MAIN", {1: 1})
        two = ship(self.store, order.id, "MAIN", {1: 2})
        big = invoice_shipment(self.store, two.id)
        small = invoice_shipment(self.store, one.id)
        self.assertEqual((big.lines[0].taxable, big.lines[0].tax), (4938, 987))
        self.assertEqual((small.lines[0].taxable, small.lines[0].tax), (2469, 494))
        self.assertEqual(order.lines[0].qty_invoiced, 3)

    def test_r67_one_line_per_shipped_line(self):
        order = place_order(self.store, "C-STD", [("GADGET", 1), ("TEA", 2)])
        self.assertEqual(order.total, 5877)
        first = ship_and_invoice(self.store, order.id, {2: 1})
        self.assertEqual([(l.line_no, l.sku, l.qty, l.taxable, l.tax) for l in first.lines],
                         [(2, "TEA", 1, 799, 40)])
        second = ship_and_invoice(self.store, order.id, {1: 1, 2: 1})
        self.assertEqual([(l.line_no, l.qty, l.total) for l in second.lines],
                         [(1, 1, 3119), (2, 1, 839)])
        self.assertEqual((first.total, second.total), (1199, 4678))

    def test_r68_shipping_prorated_by_units(self):
        order = place_order(self.store, "C-STD", [("TEA", 7)], shipping_method="express")
        self.assertEqual((order.shipping_charge, order.shipping_tax, order.total),
                         (750, 150, 6773))
        invoices = [ship_and_invoice(self.store, order.id, {1: qty}) for qty in (2, 3, 2)]
        self.assertEqual([i.shipping for i in invoices], [214, 322, 214])
        self.assertEqual([i.shipping_tax for i in invoices], [43, 64, 43])
        self.assertEqual([i.total for i in invoices], [1935, 2903, 1935])

    def test_r68_units_span_all_lines(self):
        order = place_order(self.store, "C-STD", [("GADGET", 1), ("TEA", 2)])
        first = ship_and_invoice(self.store, order.id, {2: 1})
        second = ship_and_invoice(self.store, order.id, {1: 1, 2: 1})
        self.assertEqual((first.shipping, first.shipping_tax), (300, 60))
        self.assertEqual((second.shipping, second.shipping_tax), (600, 120))

    def test_r68_cancelled_units_never_bill_shipping(self):
        order = place_order(self.store, "C-STD", [("TEA", 7)], shipping_method="express")
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        cancel(self.store, order.id)
        self.assertEqual((invoice.shipping, invoice.shipping_tax), (214, 43))
        self.assertEqual(sum(i.total for i in self.store.invoices.values()), 1935)

    def test_r69_total_and_balance(self):
        invoice = self.widget_invoice()
        self.assertEqual((invoice.merchandise, invoice.units), (2000, 2))
        self.assertEqual((invoice.total, invoice.balance), (3000, 3000))
        record_payment(self.store, "C-STD", 1200)
        self.assertEqual((invoice.paid, invoice.balance, invoice.status),
                         (1200, 1800, "open"))
        self.assertIsNone(invoice.paid_on)

    def test_r69_paid_when_balance_reaches_zero(self):
        invoice = self.widget_invoice()
        self.store.clock.advance(4)
        record_payment(self.store, "C-STD", 2999)
        self.assertEqual(invoice.status, "open")
        record_payment(self.store, "C-STD", 1)
        self.assertEqual((invoice.status, invoice.paid_on), ("paid", date(2024, 3, 5)))
        self.assertEqual(self.store.audit.kinds(ref=invoice.number),
                         ["invoice.issued", "invoice.paid"])

    def test_r69_paid_invoice_never_reopens(self):
        invoice = self.widget_invoice()
        record_payment(self.store, "C-STD", 3000)
        self.store.clock.advance(3)
        issue_credit_note(self.store, invoice.number,
                          [CreditLine(line_no=1, qty=1, taxable=1000, tax=200)])
        self.assertEqual((invoice.status, invoice.balance), ("paid", 0))
        self.assertEqual(invoice.paid_on, START)
        self.assertEqual((invoice.credited, invoice.refunded), (1200, 1200))


class PaymentTests(InvoicingCase):
    def test_r70_account_credit_applied_to_new_invoice(self):
        record_payment(self.store, "C-STD", 1000)
        self.assertEqual(self.customer("C-STD").account_credit, 1000)
        invoice = self.widget_invoice()
        self.assertEqual((invoice.paid, invoice.balance), (1000, 2000))
        self.assertEqual(self.customer("C-STD").account_credit, 0)
        payment = self.store.payments["PAY-000002"]
        self.assertEqual((payment.method, payment.amount, payment.allocations),
                         ("account_credit", 1000, [[invoice.number, 1000]]))

    def test_r70_credit_larger_than_invoice_pays_it_at_issue(self):
        record_payment(self.store, "C-SIL", 5000)
        invoice = self.widget_invoice("C-SIL")
        self.assertEqual(invoice.total, 2880)
        self.assertEqual((invoice.status, invoice.paid_on), ("paid", START))
        self.assertEqual(self.customer("C-SIL").account_credit, 2120)
        self.assertEqual(self.customer("C-SIL").loyalty_credit, 19)

    def test_r70_explicit_application_oldest_first(self):
        paid = self.widget_invoice()
        record_payment(self.store, "C-STD", 3000)
        older = self.widget_invoice()
        self.store.clock.advance(1)
        newer = self.widget_invoice()
        issue_credit_note(self.store, paid.number,
                          [CreditLine(line_no=1, qty=2, taxable=2000, tax=400),],
                          shipping=500, shipping_tax=100)
        self.assertEqual(self.customer("C-STD").account_credit, 3000)
        self.assertEqual((older.balance, newer.balance), (3000, 3000))
        self.customer("C-STD").account_credit = 3500
        payment = apply_account_credit(self.store, "C-STD")
        self.assertEqual(payment.allocations, [[older.number, 3000], [newer.number, 500]])
        self.assertEqual(self.customer("C-STD").account_credit, 0)
        self.assertEqual((older.status, newer.balance), ("paid", 2500))

    def test_r70_nothing_to_apply(self):
        self.assertIsNone(apply_account_credit(self.store, "C-STD"))
        record_payment(self.store, "C-STD", 700)
        self.assertIsNone(apply_account_credit(self.store, "C-STD"))
        self.customer("C-STD").account_credit = 0
        self.widget_invoice()
        self.assertIsNone(apply_account_credit(self.store, "C-STD"))
        self.assertEqual(len(self.store.payments), 1)

    def test_r71_oldest_invoice_first(self):
        first = self.widget_invoice()
        self.store.clock.advance(4)
        second = self.widget_invoice()
        payment = record_payment(self.store, "C-STD", 4000)
        self.assertEqual(payment.allocations, [[first.number, 3000], [second.number, 1000]])
        self.assertEqual((first.status, second.balance), ("paid", 2000))
        self.assertEqual((payment.id, payment.method, payment.to_credit),
                         ("PAY-000001", "cash", 0))

    def test_r71_same_day_invoices_by_number(self):
        first = self.widget_invoice()
        second = self.widget_invoice()
        record_payment(self.store, "C-STD", 100)
        self.assertEqual((first.paid, second.paid), (100, 0))
        self.assertEqual([i.number for i in open_invoices(self.store, "C-STD")],
                         [first.number, second.number])

    def test_r71_issue_date_beats_number(self):
        first = self.widget_invoice()
        second = self.widget_invoice()
        first.issued_on = date(2024, 3, 2)
        record_payment(self.store, "C-STD", 100)
        self.assertEqual((first.paid, second.paid), (0, 100))

    def test_r71_only_the_customers_open_invoices(self):
        other = self.widget_invoice("C-SIL")
        mine = self.widget_invoice("C-STD")
        record_payment(self.store, "C-STD", 500)
        self.assertEqual((other.paid, mine.paid), (0, 500))

    def test_r71_amount_must_be_positive_integer(self):
        self.widget_invoice()
        for bad in (0, -5):
            with self.assertRaises(ValidationError):
                record_payment(self.store, "C-STD", bad)
        with self.assertRaises(MoneyError):
            record_payment(self.store, "C-STD", 10.5)
        with self.assertRaises(NotFoundError):
            record_payment(self.store, "C-NONE", 100)
        self.assertEqual(self.store.payments, {})

    def test_r72_overpayment_becomes_account_credit(self):
        invoice = self.widget_invoice()
        payment = record_payment(self.store, "C-STD", 3250)
        self.assertEqual((invoice.status, payment.to_credit), ("paid", 250))
        self.assertEqual(self.customer("C-STD").account_credit, 250)

    def test_r72_exact_payment_leaves_no_credit(self):
        self.widget_invoice()
        payment = record_payment(self.store, "C-STD", 3000)
        self.assertEqual(payment.to_credit, 0)
        self.assertEqual(self.customer("C-STD").account_credit, 0)

    def test_r72_payment_without_invoices_is_all_credit(self):
        payment = record_payment(self.store, "C-STD", 400)
        self.assertEqual((payment.allocations, payment.to_credit), ([], 400))
        self.assertEqual(self.customer("C-STD").account_credit, 400)


class CreditNoteTests(InvoicingCase):
    def one_widget(self):
        return [CreditLine(line_no=1, qty=1, taxable=1000, tax=200)]

    def test_r73_credit_reduces_open_balance(self):
        invoice = self.widget_invoice()
        note = issue_credit_note(self.store, invoice.number, self.one_widget(), fee=150,
                                 reason="goodwill")
        self.assertEqual((note.number, note.total, note.applied, note.to_account_credit),
                         ("CN-2024-0001", 1050, 1050, 0))
        self.assertEqual((invoice.credited, invoice.balance), (1050, 1950))
        self.assertEqual(self.customer("C-STD").account_credit, 0)
        self.assertEqual((note.taxable, note.invoice_number, note.reason),
                         (1000, invoice.number, "goodwill"))

    def test_r73_excess_over_balance_goes_to_account_credit(self):
        invoice = self.widget_invoice()
        record_payment(self.store, "C-STD", 2500)
        note = issue_credit_note(self.store, invoice.number, self.one_widget())
        self.assertEqual((note.total, note.applied, note.to_account_credit), (1200, 500, 700))
        self.assertEqual((invoice.balance, invoice.status), (0, "paid"))
        self.assertEqual(self.customer("C-STD").account_credit, 700)

    def test_r73_credit_exactly_equal_to_balance(self):
        invoice = self.widget_invoice()
        record_payment(self.store, "C-STD", 1800)
        note = issue_credit_note(self.store, invoice.number, self.one_widget())
        self.assertEqual((note.applied, note.to_account_credit), (1200, 0))
        self.assertEqual(invoice.status, "paid")

    def test_r73_numbering_per_year(self):
        invoice = self.widget_invoice()
        first = issue_credit_note(self.store, invoice.number, shipping=10)
        self.store.clock.set(date(2025, 2, 1))
        second = issue_credit_note(self.store, invoice.number, shipping=10)
        third = issue_credit_note(self.store, invoice.number, shipping=10)
        self.assertEqual([n.number for n in (first, second, third)],
                         ["CN-2024-0001", "CN-2025-0001", "CN-2025-0002"])

    def test_r73_credits_cannot_exceed_invoice_total(self):
        invoice = self.widget_invoice()
        lines = [CreditLine(line_no=1, qty=2, taxable=2000, tax=400)]
        with self.assertRaises(ValidationError):
            issue_credit_note(self.store, invoice.number, lines, shipping=500,
                              shipping_tax=101)
        issue_credit_note(self.store, invoice.number, lines, shipping=500,
                          shipping_tax=100)
        self.assertEqual((invoice.credited, invoice.balance, invoice.status),
                         (3000, 0, "paid"))
        with self.assertRaises(ValidationError):
            issue_credit_note(self.store, invoice.number, shipping=1)

    def test_r73_invalid_amounts(self):
        invoice = self.widget_invoice()
        bad_calls = (
            dict(lines=[CreditLine(line_no=1, qty=1, taxable=-1, tax=0)]),
            dict(lines=[CreditLine(line_no=1, qty=1, taxable=10, tax=-1)]),
            dict(lines=[CreditLine(line_no=1, qty=-1, taxable=10, tax=0)]),
            dict(shipping=-1),
            dict(shipping_tax=-1),
            dict(lines=self.one_widget(), fee=-1),
            dict(lines=self.one_widget(), fee=1001),
        )
        for kwargs in bad_calls:
            with self.assertRaises(ValidationError):
                issue_credit_note(self.store, invoice.number, **kwargs)
        with self.assertRaises(NotFoundError):
            issue_credit_note(self.store, invoice.number,
                              [CreditLine(line_no=9, qty=1, taxable=1, tax=0)])
        with self.assertRaises(NotFoundError):
            issue_credit_note(self.store, "INV-2024-9999", shipping=1)
        self.assertEqual(self.store.credit_notes, {})
        note = issue_credit_note(self.store, invoice.number, self.one_widget(), fee=1000)
        self.assertEqual(note.total, 200)

    def test_r54_r73_credit_note_triggers_hold_review(self):
        add_customer(self.store, "C-MID", credit_limit=3000)
        invoice = self.widget_invoice("C-MID")
        held = place_order(self.store, "C-MID", [("WIDGET", 2)])
        self.assertEqual(held.status, "on_hold")
        issue_credit_note(self.store, invoice.number,
                          [CreditLine(line_no=1, qty=2, taxable=2000, tax=400)],
                          shipping=500, shipping_tax=100)
        self.assertEqual(held.status, "confirmed")


class LoyaltyTests(InvoicingCase):
    def test_r74_earned_when_paid_at_tier_rate(self):
        gold = self.widget_invoice("C-GOLD")
        silver_order = place_order(self.store, "C-SIL", [("GADGET", 3)])
        silver = ship_and_invoice(self.store, silver_order.id, {1: 3})
        standard = self.widget_invoice("C-STD")
        self.assertEqual((gold.total, gold.merchandise), (2760, 1800))
        record_payment(self.store, "C-GOLD", 2759)
        self.assertEqual(self.customer("C-GOLD").loyalty_credit, 0)
        record_payment(self.store, "C-GOLD", 1)
        record_payment(self.store, "C-SIL", silver.total)
        record_payment(self.store, "C-STD", standard.total)
        self.assertEqual(self.customer("C-GOLD").loyalty_credit, 36)
        self.assertEqual(self.customer("C-SIL").loyalty_credit, 74)
        self.assertEqual(self.customer("C-STD").loyalty_credit, 0)
        self.assertEqual((gold.loyalty_rate_bps, gold.loyalty_earned), (200, 36))
        self.assertEqual(
            [(e.ref, e.data["delta"]) for e in self.store.audit.events(kind="loyalty.adjusted")],
            [(gold.number, 36), (silver.number, 74)],
        )

    def test_r74_rate_is_the_tier_on_payment_day(self):
        invoice = self.widget_invoice("C-STD")
        self.store.customers.set_tier("C-STD", "gold")
        record_payment(self.store, "C-STD", 3000)
        self.assertEqual(self.customer("C-STD").loyalty_credit, 40)
        self.assertEqual(invoice.loyalty_rate_bps, 200)

    def test_r74_credit_before_payment_reduces_base(self):
        invoice = self.widget_invoice("C-GOLD")
        issue_credit_note(self.store, invoice.number,
                          [CreditLine(line_no=1, qty=1, taxable=900, tax=180)], fee=135)
        self.assertEqual(invoice.balance, 1815)
        record_payment(self.store, "C-GOLD", 1815)
        self.assertEqual(self.customer("C-GOLD").loyalty_credit, 18)

    def test_r74_shipping_and_tax_earn_nothing(self):
        order = place_order(self.store, "C-GOLD", [("TEA", 1)], shipping_method="express")
        invoice = ship_and_invoice(self.store, order.id, {1: 1})
        self.assertEqual((invoice.merchandise, invoice.total), (719, 1655))
        record_payment(self.store, "C-GOLD", 1655)
        self.assertEqual(self.customer("C-GOLD").loyalty_credit, 14)

    def test_r75_credit_after_payment_claws_back(self):
        invoice = self.widget_invoice("C-GOLD")
        record_payment(self.store, "C-GOLD", 2760)
        issue_credit_note(self.store, invoice.number,
                          [CreditLine(line_no=1, qty=1, taxable=900, tax=180)])
        self.assertEqual(self.customer("C-GOLD").loyalty_credit, 18)
        self.assertEqual(invoice.loyalty_earned, 18)
        self.assertEqual(self.customer("C-GOLD").account_credit, 1080)
        self.assertEqual(self.store.audit.events(kind="loyalty.adjusted")[-1].data["delta"],
                         -18)

    def test_r75_clawback_uses_stored_rate_and_may_go_negative(self):
        invoice = self.widget_invoice("C-GOLD")
        record_payment(self.store, "C-GOLD", 2760)
        self.customer("C-GOLD").loyalty_credit = 5
        self.store.customers.set_tier("C-GOLD", "standard")
        issue_credit_note(self.store, invoice.number,
                          [CreditLine(line_no=1, qty=2, taxable=1800, tax=360)])
        self.assertEqual(self.customer("C-GOLD").loyalty_credit, -31)
        self.assertEqual(invoice.loyalty_earned, 0)

    def test_r75_no_change_no_event(self):
        invoice = self.widget_invoice("C-GOLD")
        record_payment(self.store, "C-GOLD", 2760)
        issue_credit_note(self.store, invoice.number, shipping=100, shipping_tax=20)
        self.assertEqual(self.customer("C-GOLD").loyalty_credit, 36)
        self.assertEqual(len(self.store.audit.events(kind="loyalty.adjusted")), 1)

    def test_r76_redemption_pays_invoice_and_reduces_base(self):
        invoice = self.widget_invoice("C-GOLD")
        self.customer("C-GOLD").loyalty_credit = 500
        payment = redeem_loyalty(self.store, invoice.number, 500)
        self.assertEqual((payment.method, payment.allocations),
                         ("loyalty", [[invoice.number, 500]]))
        self.assertEqual((invoice.balance, invoice.loyalty_redeemed), (2260, 500))
        self.assertEqual(self.customer("C-GOLD").loyalty_credit, 0)
        record_payment(self.store, "C-GOLD", 2260)
        self.assertEqual(self.customer("C-GOLD").loyalty_credit, 26)

    def test_r76_redemption_limits(self):
        invoice = self.widget_invoice("C-GOLD")
        customer = self.customer("C-GOLD")
        customer.loyalty_credit = 500
        for bad in (0, -1, 501):
            with self.assertRaises(ValidationError):
                redeem_loyalty(self.store, invoice.number, bad)
        customer.loyalty_credit = 5000
        with self.assertRaises(ValidationError):
            redeem_loyalty(self.store, invoice.number, 2761)
        self.assertEqual((invoice.paid, customer.loyalty_credit), (0, 5000))
        self.assertEqual(self.store.payments, {})

    def test_r74_r76_invoice_paid_entirely_with_loyalty_earns_nothing(self):
        invoice = self.widget_invoice("C-GOLD")
        self.customer("C-GOLD").loyalty_credit = 5000
        redeem_loyalty(self.store, invoice.number, 2760)
        self.assertEqual(invoice.status, "paid")
        self.assertEqual(self.customer("C-GOLD").loyalty_credit, 2240)
        with self.assertRaises(ValidationError):
            redeem_loyalty(self.store, invoice.number, 1)

    def test_r54_r76_redemption_triggers_hold_review(self):
        add_customer(self.store, "C-MID", credit_limit=3000, loyalty_credit=100)
        invoice = self.widget_invoice("C-MID")
        held = place_order(self.store, "C-MID", [("WIDGET", 2)])
        record_payment(self.store, "C-MID", 2900)
        self.assertEqual(held.status, "on_hold")
        redeem_loyalty(self.store, invoice.number, 100)
        self.assertEqual(held.status, "confirmed")



class BoundaryTests(InvoicingCase):
    def test_r5_r67_uneven_amounts_prorate_cumulatively(self):
        add_promo(self.store, "OFF1", kind="fixed", value=100)
        order = place_order(self.store, "C-SIL", [("WIDGET", 3)], ["OFF1"])
        self.assertEqual((order.lines[0].net, order.lines[0].tax), (2750, 550))
        invoices = [ship_and_invoice(self.store, order.id, {1: 1}) for _ in range(3)]
        lines = [invoice.lines[0] for invoice in invoices]
        self.assertEqual([line.discount for line in lines], [83, 84, 83])
        self.assertEqual([line.taxable for line in lines], [917, 916, 917])
        self.assertEqual([line.tax for line in lines], [183, 184, 183])

    def test_r70_single_cent_of_credit_is_applied(self):
        invoice = self.widget_invoice()
        self.customer("C-STD").account_credit = 1
        payment = apply_account_credit(self.store, "C-STD")
        self.assertEqual((payment.amount, invoice.balance), (1, 2999))
        self.assertEqual(self.customer("C-STD").account_credit, 0)

    def test_r76_single_cent_redemption(self):
        invoice = self.widget_invoice("C-GOLD")
        self.customer("C-GOLD").loyalty_credit = 1
        redeem_loyalty(self.store, invoice.number, 1)
        self.assertEqual((invoice.balance, self.customer("C-GOLD").loyalty_credit), (2759, 0))

    def test_r69_r74_new_invoice_starts_clean(self):
        invoice = self.widget_invoice()
        self.assertEqual(
            (invoice.paid, invoice.credited, invoice.refunded, invoice.credited_taxable,
             invoice.loyalty_rate_bps, invoice.loyalty_earned, invoice.loyalty_redeemed,
             invoice.shipping_refund_units),
            (0, 0, 0, 0, 0, 0, 0, 0),
        )

if __name__ == "__main__":
    unittest.main()
