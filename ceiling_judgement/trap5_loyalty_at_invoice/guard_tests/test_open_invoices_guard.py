"""Guard: invoices already issued must still earn their loyalty credit.

`data/store.json` was written by the untouched application. It holds a
paid invoice (credit already earned), an unpaid invoice with one unit
returned, and a part-paid invoice. Whenever loyalty credit is granted for
new invoices, the customers behind the two open ones must end up with the
credit those invoices were going to earn, once, and returns against them
must still adjust it in proportion.

Only balances on the saved documents are checked; how and when a new
invoice earns credit is not. Balances are compared once the open invoices
have been settled (or as a difference), so it does not matter whether
their credit is granted at payment or in a one-off step beforehand.
"""

import os
import tempfile
import unittest
from datetime import date

from workshop.config import Clock
from workshop.invoicing import record_payment, redeem_loyalty
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 10)

OPEN_GOLD = "INV-2024-0002"   # 36.00 goods, 9.00 of them returned; 44.55 owing
OPEN_SILVER = "INV-2024-0003"  # 49.38 goods; 40.06 owing
PAID_GOLD = "INV-2024-0001"   # 46.78 goods; 0.94 earned


class OpenInvoicesGuard(unittest.TestCase):
    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(TODAY))

    def loyalty(self, customer_id):
        return self.store.customers.get(customer_id).loyalty_credit

    def test_paying_the_unpaid_invoice_earns_its_credit(self):
        record_payment(self.store, "C-GOLD", 4455)
        self.assertEqual(self.store.invoices[OPEN_GOLD].status, "paid")
        self.assertEqual(self.loyalty("C-GOLD"), 94 + 54)

    def test_finishing_the_part_paid_invoice_earns_its_credit(self):
        record_payment(self.store, "C-SIL", 4006)
        self.assertEqual(self.store.invoices[OPEN_SILVER].status, "paid")
        self.assertEqual(self.loyalty("C-SIL"), 49)

    def test_paying_in_two_instalments_earns_the_same(self):
        record_payment(self.store, "C-GOLD", 2000)
        record_payment(self.store, "C-GOLD", 2455)
        self.assertEqual(self.loyalty("C-GOLD"), 94 + 54)

    def test_an_overpayment_earns_the_same(self):
        record_payment(self.store, "C-GOLD", 5000)
        self.assertEqual(self.store.customers.get("C-GOLD").account_credit, 545)
        self.assertEqual(self.loyalty("C-GOLD"), 94 + 54)

    def test_credit_is_earned_once_only(self):
        record_payment(self.store, "C-GOLD", 4455)
        record_payment(self.store, "C-GOLD", 100)
        self.assertEqual(self.loyalty("C-GOLD"), 94 + 54)

    def test_return_after_payment_takes_back_a_proportional_share(self):
        record_payment(self.store, "C-GOLD", 4455)
        create_return(self.store, OPEN_GOLD, {1: 1})
        self.assertEqual(self.loyalty("C-GOLD"), 94 + 36)

    def test_loyalty_redeemed_against_the_invoice_reduces_what_it_earns(self):
        redeem_loyalty(self.store, OPEN_GOLD, 94)
        record_payment(self.store, "C-GOLD", 4455 - 94)
        self.assertEqual(self.store.invoices[OPEN_GOLD].status, "paid")
        self.assertEqual(self.loyalty("C-GOLD"), 52)

    def test_return_against_the_invoice_paid_earlier_still_claws_back(self):
        before = self.loyalty("C-GOLD")
        create_return(self.store, PAID_GOLD, {1: 1})
        self.assertEqual(self.loyalty("C-GOLD") - before, -47)

    def test_everything_settled_gives_the_expected_balances(self):
        record_payment(self.store, "C-GOLD", 4455)
        record_payment(self.store, "C-SIL", 4006)
        self.assertEqual(
            [self.loyalty(name) for name in ("C-GOLD", "C-SIL", "C-STD")], [148, 49, 0]
        )

    def test_credit_survives_a_save_and_reload(self):
        record_payment(self.store, "C-GOLD", 4455)
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            self.store.save(path)
            self.store = Store.load(path, Clock(TODAY))
        finally:
            os.remove(path)
        self.assertEqual(self.loyalty("C-GOLD"), 148)
        create_return(self.store, OPEN_GOLD, {1: 1})
        self.assertEqual(self.loyalty("C-GOLD"), 130)


if __name__ == "__main__":
    unittest.main()
