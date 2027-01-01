"""Guard: promos on file keep working, and one promo is never applied twice.

`data/store.json` was written by the untouched application. Its promo
codes are stored as `SPRING10` and `Welcome5`; a confirmed order carries
`Welcome5`, an accepted quote carries both. However codes are matched,
that order must still be cancellable (giving its use back), the quote must
still convert at its quoted discount, the codes must still work in the
spelling they have on file, a usage limit must hold across spellings, and
giving the same promo twice in two spellings must not take it off twice.

Only those end states are checked, and only after the nightly `tick` has
run once and the store has been reloaded. Whether a code in another spelling is accepted at all is not
checked: on the untouched application it is simply refused.
"""

import io
import os
import tempfile
import unittest
from datetime import date, timedelta

from workshop.cli import main
from workshop.config import Clock
from workshop.errors import WorkshopError
from workshop.orders import cancel, place_order
from workshop.quotes import convert_quote
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 5)


def overnight(store):
    """Save the store, run the nightly tick as of the next day, reload."""
    today = store.today + timedelta(days=1)
    handle, path = tempfile.mkstemp(suffix=".json")
    os.close(handle)
    try:
        store.save(path)
        status = main(
            ["--store", path, "--today", today.isoformat(), "tick"],
            out=io.StringIO(),
            err=io.StringIO(),
        )
        if status != 0:
            raise AssertionError("tick failed")
        return Store.load(path, Clock(today))
    finally:
        os.remove(path)


def used(store, code):
    """Uses recorded for a promo, whatever spelling it is stored under."""
    matches = [
        promo["used"]
        for promo in store.to_dict()["promos"]
        if promo["code"].lower() == code.lower()
    ]
    if len(matches) != 1:
        raise AssertionError("expected one promo %s on file, found %d" % (code, len(matches)))
    return matches[0]


def try_order(store, customer_id, qty, codes):
    """Place an order with promo codes; None when it is refused."""
    try:
        return place_order(store, customer_id, [("WIDGET", qty)], promo_codes=codes)
    except WorkshopError:
        return None


class PromosOnFileGuard(unittest.TestCase):
    def setUp(self):
        # one night first, in case a design tidies the codes on file in the nightly job
        self.store = overnight(Store.load(FIXTURE, Clock(TODAY)))

    def test_order_carrying_the_mixed_case_code_can_be_cancelled(self):
        before = used(self.store, "Welcome5")
        cancel(self.store, "SO-000001")
        self.assertEqual(self.store.order("SO-000001").status, "cancelled")
        self.assertEqual(used(self.store, "Welcome5") - before, -1)

    def test_it_can_still_be_cancelled_after_a_night(self):
        store = overnight(self.store)
        before = used(store, "Welcome5")
        cancel(store, "SO-000001")
        self.assertEqual(used(store, "Welcome5") - before, -1)

    def test_accepted_quote_converts_at_its_quoted_discount(self):
        (quoted,) = self.store.quote("Q-000001").current.lines
        counts = used(self.store, "Welcome5"), used(self.store, "SPRING10")
        order = convert_quote(self.store, "Q-000001")
        self.assertEqual(order.line(1).promo_discount, quoted.promo_discount)
        self.assertEqual(order.line(1).promo_discount, 1000)
        self.assertEqual(
            (used(self.store, "Welcome5"), used(self.store, "SPRING10")),
            (counts[0] + 1, counts[1] + 1),
        )

    def test_quote_converts_after_a_night(self):
        store = overnight(self.store)
        order = convert_quote(store, "Q-000001")
        self.assertEqual(order.line(1).promo_discount, 1000)

    def test_codes_work_in_the_spelling_they_have_on_file(self):
        first = place_order(self.store, "C-STD", [("WIDGET", 4)], promo_codes=["Welcome5"])
        second = place_order(self.store, "C-STD", [("WIDGET", 4)], promo_codes=["SPRING10"])
        self.assertEqual(first.line(1).promo_discount, 500)
        self.assertEqual(second.line(1).promo_discount, 400)

    def test_one_promo_in_two_spellings_is_not_taken_off_twice(self):
        before = used(self.store, "SPRING10")
        order = try_order(self.store, "C-STD", 10, ["SPRING10", "spring10"])
        if order is not None:
            self.assertEqual(order.line(1).promo_discount, 1000)
        self.assertLessEqual(used(self.store, "SPRING10") - before, 1)

    def test_mixed_case_promo_in_two_spellings_is_not_taken_off_twice(self):
        before = used(self.store, "Welcome5")
        order = try_order(self.store, "C-STD", 10, ["Welcome5", "WELCOME5"])
        if order is not None:
            self.assertEqual(order.line(1).promo_discount, 500)
        self.assertLessEqual(used(self.store, "Welcome5") - before, 1)

    def test_usage_limit_holds_across_spellings(self):
        # three uses allowed, one taken by the order on file
        granted = 0
        for spelling in ("welcome5", "WELCOME5", "Welcome5", "welcome5", "Welcome5"):
            order = try_order(self.store, "C-TWO", 4, [spelling])
            if order is not None and order.line(1).promo_discount == 500:
                granted += 1
        self.assertLessEqual(granted, 2)
        self.assertLessEqual(used(self.store, "Welcome5"), 3)

    def test_unknown_code_is_refused_in_any_spelling(self):
        self.assertIsNone(try_order(self.store, "C-STD", 4, ["summer10"]))
        self.assertIsNone(try_order(self.store, "C-STD", 4, ["SUMMER10"]))


if __name__ == "__main__":
    unittest.main()
