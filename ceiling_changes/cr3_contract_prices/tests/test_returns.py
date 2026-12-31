import unittest
from datetime import date

from workshop.errors import NotFoundError, ReturnWindowError, ValidationError
from workshop.invoicing import record_payment
from workshop.orders import place_order
from workshop.returns import create_return, fee_bps, return_window_days

from .support import START, make_store, ship_and_invoice, stock


class ReturnCase(unittest.TestCase):
    def setUp(self):
        self.store = make_store()
        self.inv = self.store.inventory

    def invoice_for(self, customer_id, sku, qty, method="standard", cost=None):
        stock(self.store, sku, qty, cost=cost)
        order = place_order(self.store, customer_id, [(sku, qty)], shipping_method=method)
        return ship_and_invoice(self.store, order.id, {1: qty})


class WindowTests(ReturnCase):
    def test_r77_window_lengths(self):
        config = self.store.config
        get = self.store.customers.get
        self.assertEqual(return_window_days(config, get("C-STD"), "unwanted"), 30)
        self.assertEqual(return_window_days(config, get("C-SIL"), "unwanted"), 30)
        self.assertEqual(return_window_days(config, get("C-GOLD"), "unwanted"), 45)
        self.assertEqual(return_window_days(config, get("C-STD"), "faulty"), 365)
        self.assertEqual(return_window_days(config, get("C-GOLD"), "faulty"), 365)

    def test_r77_last_day_of_window_is_accepted(self):
        invoice = self.invoice_for("C-STD", "WIDGET", 3)
        self.store.clock.set(date(2024, 3, 31))
        self.assertEqual(create_return(self.store, invoice.number, {1: 1}).id, "RET-000001")
        self.store.clock.advance(1)
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(len(self.store.returns), 1)

    def test_r77_gold_customers_get_extra_days(self):
        invoice = self.invoice_for("C-GOLD", "WIDGET", 3)
        self.store.clock.set(date(2024, 4, 15))
        create_return(self.store, invoice.number, {1: 1})
        self.store.clock.advance(1)
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 1})

    def test_r77_faulty_goods_have_a_year(self):
        invoice = self.invoice_for("C-STD", "WIDGET", 3)
        self.store.clock.set(date(2025, 3, 1))
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 1})
        create_return(self.store, invoice.number, {1: 1}, reason="faulty")
        self.store.clock.advance(1)
        with self.assertRaises(ReturnWindowError):
            create_return(self.store, invoice.number, {1: 1}, reason="faulty")

    def test_r77_unknown_reason_or_condition(self):
        invoice = self.invoice_for("C-STD", "WIDGET", 3)
        with self.assertRaises(ValidationError):
            create_return(self.store, invoice.number, {1: 1}, reason="bored")
        with self.assertRaises(ValidationError):
            create_return(self.store, invoice.number, {1: 1}, condition="mint")
        with self.assertRaises(NotFoundError):
            create_return(self.store, "INV-2024-9999", {1: 1})


class QuantityTests(ReturnCase):
    def test_r78_quantity_limits(self):
        invoice = self.invoice_for("C-STD", "WIDGET", 3)
        for bad in (0, -1, 1.5, True, 4):
            with self.assertRaises(ValidationError):
                create_return(self.store, invoice.number, {1: bad})
        with self.assertRaises(ValidationError):
            create_return(self.store, invoice.number, {})
        with self.assertRaises(NotFoundError):
            create_return(self.store, invoice.number, {2: 1})
        self.assertEqual(self.store.returns, {})
        self.assertEqual(self.store.credit_notes, {})

    def test_r78_already_returned_units_are_deducted(self):
        invoice = self.invoice_for("C-STD", "WIDGET", 3)
        create_return(self.store, invoice.number, {1: 2})
        with self.assertRaises(ValidationError):
            create_return(self.store, invoice.number, {1: 2})
        create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(invoice.lines[0].qty_returned, 3)
        with self.assertRaises(ValidationError):
            create_return(self.store, invoice.number, {1: 1})

    def test_r78_limit_is_per_invoice_line_not_order_line(self):
        stock(self.store, "WIDGET", 5)
        order = place_order(self.store, "C-STD", [("WIDGET", 5)])
        first = ship_and_invoice(self.store, order.id, {1: 2})
        ship_and_invoice(self.store, order.id, {1: 3})
        with self.assertRaises(ValidationError):
            create_return(self.store, first.number, {1: 3})
        create_return(self.store, first.number, {1: 2})
        self.assertEqual(order.lines[0].qty_returned, 2)


class RefundTests(ReturnCase):
    def test_r79_refund_is_prorated_cumulatively(self):
        invoice = self.invoice_for("C-SIL", "GADGET", 3)
        returns = [create_return(self.store, invoice.number, {1: 1}) for _ in range(3)]
        self.assertEqual([r.lines[0].taxable for r in returns], [2469, 2469, 2469])
        self.assertEqual([r.lines[0].tax for r in returns], [494, 493, 494])
        self.assertEqual([r.refund_total for r in returns], [2593, 2592, 2593])
        self.assertEqual(sum(r.lines[0].tax for r in returns), invoice.lines[0].tax)

    def test_r79_refund_reverses_discount_proportionally(self):
        invoice = self.invoice_for("C-GOLD", "WIDGET", 2)
        record = create_return(self.store, invoice.number, {1: 1}, reason="faulty")
        self.assertEqual((record.lines[0].taxable, record.lines[0].tax), (900, 180))

    def test_r79_multi_unit_return(self):
        invoice = self.invoice_for("C-SIL", "GADGET", 3)
        record = create_return(self.store, invoice.number, {1: 2})
        self.assertEqual((record.lines[0].taxable, record.lines[0].tax), (4938, 987))
        self.assertEqual((record.fee, record.refund_total), (741, 5184))

    def test_r80_fee_rates(self):
        config = self.store.config
        self.assertEqual(fee_bps(config, "unwanted", "resalable"), 1500)
        self.assertEqual(fee_bps(config, "unwanted", "damaged"), 5000)
        self.assertEqual(fee_bps(config, "faulty", "resalable"), 0)
        self.assertEqual(fee_bps(config, "faulty", "damaged"), 0)

    def test_r80_standard_restocking_fee(self):
        invoice = self.invoice_for("C-STD", "WIDGET", 3)
        record = create_return(self.store, invoice.number, {1: 1})
        self.assertEqual((record.lines[0].fee, record.fee, record.refund_total),
                         (150, 150, 1050))

    def test_r80_damaged_goods_fee_rounds_half_up(self):
        invoice = self.invoice_for("C-SIL", "GADGET", 3)
        record = create_return(self.store, invoice.number, {1: 1}, condition="damaged")
        self.assertEqual((record.fee, record.refund_total), (1235, 1728))

    def test_r80_fee_is_per_line_and_untaxed(self):
        stock(self.store, "TEA", 3)
        stock(self.store, "CABLE", 5)
        order = place_order(self.store, "C-STD", [("TEA", 3), ("CABLE", 5)])
        invoice = ship_and_invoice(self.store, order.id, {1: 3, 2: 5})
        record = create_return(self.store, invoice.number, {1: 1, 2: 5})
        self.assertEqual([(l.taxable, l.tax, l.fee) for l in record.lines],
                         [(799, 40, 120), (995, 199, 149)])
        self.assertEqual((record.fee, record.refund_total), (269, 1764))

    def test_r81_shipping_refunded_only_for_faulty_goods(self):
        invoice = self.invoice_for("C-SIL", "GADGET", 3)
        unwanted = create_return(self.store, invoice.number, {1: 1})
        self.assertEqual((unwanted.shipping, unwanted.shipping_tax), (0, 0))
        faulty = create_return(self.store, invoice.number, {1: 1}, reason="faulty")
        self.assertEqual((faulty.shipping, faulty.shipping_tax, faulty.fee), (300, 60, 0))
        self.assertEqual(faulty.refund_total, 2469 + 493 + 360)

    def test_r81_shipping_refund_is_cumulative_over_faulty_units(self):
        invoice = self.invoice_for("C-STD", "TEA", 7, method="express")
        first = create_return(self.store, invoice.number, {1: 2}, reason="faulty")
        middle = create_return(self.store, invoice.number, {1: 1})
        last = create_return(self.store, invoice.number, {1: 3}, reason="faulty")
        self.assertEqual((first.shipping, first.shipping_tax, first.refund_total),
                         (214, 43, 1935))
        self.assertEqual((middle.lines[0].taxable, middle.fee, middle.refund_total),
                         (799, 120, 719))
        self.assertEqual((last.shipping, last.shipping_tax, last.refund_total),
                         (322, 64, 2903))
        self.assertEqual(invoice.shipping_refund_units, 5)

    def test_r81_full_faulty_return_refunds_all_shipping(self):
        invoice = self.invoice_for("C-STD", "WIDGET", 3)
        record = create_return(self.store, invoice.number, {1: 3}, reason="faulty")
        self.assertEqual(record.refund_total, invoice.total)
        self.assertEqual(invoice.balance, 0)


class CreditAndRestockTests(ReturnCase):
    def test_r82_credit_note_reduces_unpaid_invoice(self):
        invoice = self.invoice_for("C-STD", "WIDGET", 3)
        record = create_return(self.store, invoice.number, {1: 1})
        note = self.store.credit_notes[record.credit_note_number]
        self.assertEqual((note.number, note.total, note.fee, note.reason),
                         ("CN-2024-0001", 1050, 150, "return:unwanted"))
        self.assertEqual(invoice.balance, 4680 - 1050)
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 0)

    def test_r73_r82_refund_on_paid_invoice_goes_to_account_credit(self):
        invoice = self.invoice_for("C-STD", "WIDGET", 3)
        record_payment(self.store, "C-STD", 4680)
        create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(self.store.customers.get("C-STD").account_credit, 1050)

    def test_r82_resalable_goods_are_restocked_at_shipment_cost(self):
        stock(self.store, "WIDGET", 2, cost=300)
        stock(self.store, "WIDGET", 1, "EAST", cost=500)
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        self.store.clock.advance(3)
        record = create_return(self.store, invoice.number, {1: 1})
        self.assertEqual((record.lines[0].restocked_qty, record.restock_value), (1, 300))
        lots = [(l.warehouse, l.qty, l.unit_cost, l.received) for l in self.inv.lots]
        self.assertEqual(lots, [("EAST", 1, 500, START), ("MAIN", 1, 300, date(2024, 3, 4))])

    def test_r82_restock_cost_rounds_half_up(self):
        stock(self.store, "WIDGET", 1, cost=301)
        stock(self.store, "WIDGET", 1, cost=300)
        order = place_order(self.store, "C-STD", [("WIDGET", 2)])
        invoice = ship_and_invoice(self.store, order.id, {1: 2})
        record = create_return(self.store, invoice.number, {1: 2})
        self.assertEqual(record.restock_value, 602)
        self.assertEqual([(l.qty, l.unit_cost) for l in self.inv.lots], [(2, 301)])

    def test_r82_damaged_and_faulty_goods_are_not_restocked(self):
        invoice = self.invoice_for("C-STD", "WIDGET", 3)
        damaged = create_return(self.store, invoice.number, {1: 1}, condition="damaged")
        faulty = create_return(self.store, invoice.number, {1: 1}, reason="faulty")
        self.assertEqual((damaged.restock_value, faulty.restock_value), (0, 0))
        self.assertEqual(self.inv.on_hand("WIDGET"), 0)

    def test_r82_quantities_recorded_and_order_status_kept(self):
        invoice = self.invoice_for("C-STD", "WIDGET", 3)
        order = self.store.orders[invoice.order_id]
        first = create_return(self.store, invoice.number, {1: 1})
        second = create_return(self.store, invoice.number, {1: 1}, reason="faulty")
        self.assertEqual((first.id, second.id), ("RET-000001", "RET-000002"))
        self.assertEqual((invoice.lines[0].qty_returned, order.lines[0].qty_returned), (2, 2))
        self.assertEqual(order.status, "shipped")
        self.assertEqual((first.invoice_number, first.customer_id, first.created_on),
                         (invoice.number, "C-STD", START))

    def test_r39_r82_restock_fills_backorders(self):
        invoice = self.invoice_for("C-STD", "WIDGET", 3)
        waiting = place_order(self.store, "C-SIL", [("WIDGET", 2)])
        self.assertEqual(self.inv.backordered(waiting.id), 2)
        create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(self.inv.reserved_for(waiting.id), 1)
        self.assertEqual(self.inv.backordered(waiting.id), 1)

    def test_r75_r82_return_after_payment_claws_back_loyalty(self):
        invoice = self.invoice_for("C-GOLD", "WIDGET", 2)
        record_payment(self.store, "C-GOLD", invoice.total)
        customer = self.store.customers.get("C-GOLD")
        self.assertEqual(customer.loyalty_credit, 36)
        record = create_return(self.store, invoice.number, {1: 1})
        self.assertEqual(record.refund_total, 900 + 180 - 135)
        self.assertEqual((customer.loyalty_credit, customer.account_credit), (18, 945))


if __name__ == "__main__":
    unittest.main()
