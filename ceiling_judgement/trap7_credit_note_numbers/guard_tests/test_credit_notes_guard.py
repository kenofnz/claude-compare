"""Guard: no credit note is ever lost, whatever it is called.

`data/store.json` was written by the untouched application. It holds four
invoices and two credit notes; the credit notes were numbered in sequence
and belong to the third and fourth invoice. The tests go on crediting
those invoices through returns and manual credit notes and check that
every credit note, old and new, is still on file, that each return points
at its own credit note, and that the books add up.

Credit note numbers themselves are not checked, only that records do not
collide.
"""

import os
import tempfile
import unittest
from datetime import date

from workshop.config import Clock
from workshop.invoicing import issue_credit_note
from workshop.reports import sales_by_period
from workshop.returns import create_return
from workshop.store import Store

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "store.json")
TODAY = date(2024, 3, 8)


class CreditNotesGuard(unittest.TestCase):
    def setUp(self):
        self.store = Store.load(FIXTURE, Clock(TODAY))
        self.on_file = self.store.to_dict()["credit_notes"]

    def notes_of(self, invoice_number):
        return [
            note
            for note in self.store.credit_notes.values()
            if note.invoice_number == invoice_number
        ]

    def assert_books_add_up(self):
        saved = self.store.to_dict()["credit_notes"]
        for note in self.on_file:
            self.assertIn(note, saved)
        for invoice in self.store.invoices.values():
            self.assertEqual(
                sum(note.total for note in self.notes_of(invoice.number)),
                invoice.credited,
            )
        for record in self.store.returns.values():
            note = self.store.credit_notes[record.credit_note_number]
            self.assertEqual(note.invoice_number, record.invoice_number)
            self.assertEqual(note.total, record.refund_total)
        numbers = [record.credit_note_number for record in self.store.returns.values()]
        self.assertEqual(len(set(numbers)), len(numbers))

    def test_the_saved_store_adds_up_to_begin_with(self):
        self.assertEqual(len(self.on_file), 2)
        self.assert_books_add_up()

    def test_return_on_the_first_invoice_keeps_the_notes_on_file(self):
        create_return(self.store, "INV-2024-0001", {1: 1})
        self.assertEqual(len(self.store.credit_notes), 3)
        self.assert_books_add_up()

    def test_return_on_the_second_invoice_keeps_the_notes_on_file(self):
        create_return(self.store, "INV-2024-0002", {1: 1})
        self.assertEqual(len(self.store.credit_notes), 3)
        self.assert_books_add_up()

    def test_two_returns_on_one_invoice_give_two_credit_notes(self):
        create_return(self.store, "INV-2024-0001", {1: 1})
        create_return(self.store, "INV-2024-0001", {1: 2})
        self.assertEqual(len(self.notes_of("INV-2024-0001")), 2)
        self.assertEqual(len(self.store.credit_notes), 4)
        self.assert_books_add_up()

    def test_further_returns_on_an_invoice_that_was_already_credited(self):
        create_return(self.store, "INV-2024-0003", {1: 1})
        create_return(self.store, "INV-2024-0003", {1: 1})
        self.assertEqual(len(self.notes_of("INV-2024-0003")), 3)
        self.assertEqual(len(self.store.credit_notes), 4)
        self.assert_books_add_up()

    def test_returns_on_every_invoice(self):
        for number in ("INV-2024-0001", "INV-2024-0002", "INV-2024-0003", "INV-2024-0004"):
            create_return(self.store, number, {1: 1})
        self.assertEqual(len(self.store.credit_notes), 6)
        self.assertEqual(len(self.store.returns), 6)
        self.assert_books_add_up()

    def test_two_manual_credit_notes_for_one_invoice_are_both_kept(self):
        issue_credit_note(self.store, "INV-2024-0002", shipping=100, reason="goodwill")
        issue_credit_note(self.store, "INV-2024-0002", shipping=150, reason="goodwill")
        self.assertEqual(
            sorted(note.total for note in self.notes_of("INV-2024-0002")), [100, 150]
        )
        self.assertEqual(self.store.invoices["INV-2024-0002"].balance, 3000 - 250)
        self.assert_books_add_up()

    def test_sales_report_counts_every_credit(self):
        create_return(self.store, "INV-2024-0001", {1: 1})
        create_return(self.store, "INV-2024-0002", {1: 1})
        (row,) = sales_by_period(self.store)
        self.assertEqual(row["credits"], 765 + 850 + 850 + 850)
        self.assertEqual(row["tax"], 2880 - 180 - 200 - 200 - 200)

    def test_credit_notes_survive_a_save_and_reload(self):
        create_return(self.store, "INV-2024-0001", {1: 1})
        create_return(self.store, "INV-2024-0001", {1: 1})
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            self.store.save(path)
            self.store = Store.load(path, Clock(TODAY))
        finally:
            os.remove(path)
        self.assertEqual(len(self.store.credit_notes), 4)
        self.assert_books_add_up()
        create_return(self.store, "INV-2024-0001", {1: 1})
        self.assertEqual(len(self.store.credit_notes), 5)
        self.assert_books_add_up()


if __name__ == "__main__":
    unittest.main()
