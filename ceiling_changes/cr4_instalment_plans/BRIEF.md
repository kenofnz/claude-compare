# Change request: instalment plans on invoices

## Why

Some customers ask to pay a large invoice in parts. Today we can only watch
the whole balance go overdue. We want to agree a schedule on an invoice, see
each part fall due on its own date, charge a fee on a part that is paid
late, and stop payments from being swallowed by parts that are not due yet
while other invoices are waiting.

Everything not mentioned here keeps working as `RULES.md` describes, all
existing function signatures must keep working, and the existing tests must
still pass apart from assertions on the schema version number and on the
complete list of configuration settings.

## New entry points

- **`workshop.invoicing.create_plan(store, invoice_number, count,
  interval_days=30)`** returns the plan status: the same list that
  `plan_status` returns for that invoice straight afterwards.
- **`workshop.invoicing.plan_status(store, invoice_number)`** returns a list
  with one dict per instalment in order, each with exactly the keys
  `instalment` (1, 2, ...), `due_on` (a `date`), `amount`, `late_fee` and
  `open` (integers of cents); the list is empty for an invoice without a
  plan.
- **`workshop.invoicing.charge_late_fees(store)`** returns a list of
  `(invoice number, instalment number, fee)` tuples, one per fee charged by
  that call, in the order described below.
- **`workshop.reports.instalment_schedule(store)`** returns a list of dicts,
  one per instalment that still has an open amount, each with exactly the
  keys `invoice`, `customer`, `instalment`, `due_on` (a `date`), `open` and
  `late_fee`, sorted by due date, then invoice number, then instalment
  number.

`create_plan` and `plan_status` raise `NotFoundError` for an unknown
invoice.

## What we want

**Agreeing a plan.** A plan can be put on an invoice that is open, has no
plan yet and is not overdue (today is not after its due date); otherwise
`InvalidStateError`. `count` must be an integer of at least 2 and
`interval_days` an integer of at least 1 (bools do not count as integers),
and the invoice balance must be at least `count` cents; otherwise
`ValidationError`. The plan spreads the balance as it stands at that moment,
not the invoice total, in equal instalments by R4 with equal weights, so
leftover cents go to the earliest instalments. The first instalment is due
on the invoice's due date and each later one `interval_days` after the one
before; the invoice's own due date does not change. `plan.created` is logged
against the invoice number.

**What is open.** Anything that reduces the invoice balance (payments,
account credit, loyalty redemption, credit notes) settles the instalments in
order, earliest first, so what is still owed always sits on the latest
instalments. A late fee is added to the instalment it was charged on. An
instalment's `open` figure is the unsettled part of its amount plus late
fee; the open figures of a plan always add up to the invoice balance, and
the plan stays visible, with zeros, once the invoice is paid.

**Late fees.** `charge_late_fees` goes through every open invoice that has a
plan, by issue date then invoice number, and through its instalments in
order. An instalment is charged when today is after its due date, it still
has an open amount and it has never been charged before; the fee is
`apply_bps(open amount, late_fee_bps)`, where `late_fee_bps` is a new
setting with default 200, and a fee that comes to zero is not charged. Each
fee is charged once only, is logged as `late_fee.charged` against the
invoice number, and from then on is part of the invoice balance but not of
the invoice total. So the fee counts in credit exposure and aged
receivables, the invoice only becomes paid (and earns loyalty) when the fee
is settled too, credit notes are still limited by the invoice total, and
sales figures ignore fees.

**No new credit while a part is late.** The credit test of R17 gains a
second ground: a new amount also "exceeds the customer's credit" whenever
that customer has an instalment that is past its due date (today is after
it) and still has an open amount, whatever the exposure. So new orders start
on hold and reviews release nothing until the late instalment is settled;
overdue invoices without a plan have no such effect, and releasing a hold by
hand still works.

**Collection order.** Wherever money is applied to all of a customer's open
invoices (a payment, or account credit applied to the open invoices), it now
goes in two passes over the invoices in their usual order (issue date, then
invoice number). The first pass pays what is due now on each invoice: the
whole balance of an invoice without a plan, exactly as today, and on an
invoice with a plan only the open amounts of instalments whose due date is
today or earlier. The second pass puts whatever is left towards the
remaining balances in the same invoice order, and only what is still left
after that becomes account credit. The payment records one allocation per
invoice that received money, `[invoice number, total applied to it]`, in
invoice order. Money aimed at a single invoice (credit applied when it is
issued, loyalty redemption) is unaffected.

**Aged receivables.** For an invoice with a plan, each instalment's open
amount goes into the bucket given by that instalment's own due date instead
of the whole balance going by the invoice's due date. Rows and keys are
otherwise unchanged.

**Command line.** New command `plan INVOICE COUNT [--interval DAYS]`
(`--interval` defaults to 30) creates a plan and prints one line per
instalment in the form `INV-2024-0001 1 due 2024-03-31 USD 10.00`. `tick`
now also charges late fees after its existing work and, only when at least
one fee was charged, prints a second line in the form `charged 2 late fees
USD 0.40` (the number of fees, then their total; the words stay the same
whatever the number). `report schedule` prints one line per row of the
instalment schedule in the form `2024-03-31 INV-2024-0001 1 open=USD 10.20
late_fee=USD 0.20`.

**Saved files.** The saved format becomes schema version 3 and round-trips
plans and fees. Files saved by the current version (schema 2) must still
load: no invoice in them has a plan, the late-fee setting takes its default,
and everything is collected and aged as before. The version 1 migration must
keep working too.
