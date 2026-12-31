# Change request: deposits on orders

## Why

Customers increasingly pay part of an order up front, and for some accounts
we want to insist on it before anything leaves the warehouse. Today the only
way to record such money is as an ordinary payment, which lands in account
credit and loses its link to the order. We want deposits to be a first-class
thing: taken against one order, visible while we hold them, used up
automatically when that order is billed, counted when we judge the
customer's credit, and handed back if the order is called off.

Everything not mentioned here keeps working as `RULES.md` describes, all
existing function signatures must keep working, and the existing tests must
still pass apart from the few assertions this brief deliberately changes
(the schema version number and the shape of the aged-receivables rows).

## What we want

**Deposit terms.** A customer record gains a deposit rate, `deposit_bps`, an
integer from 0 to 10000 that defaults to 0; any other value (a bool does not
count as an integer, as in R1) is rejected with `ValidationError` when the
customer is added. When an order is created,
whether placed directly or converted from a quote and whether it starts
confirmed or on hold, its *required deposit* is fixed as `apply_bps(order
total, the customer's rate on that day)` and never changes afterwards.
While the deposits received on an order add up to less than its required
deposit, the order cannot ship: both ways of shipping raise
`InvalidStateError`, checked straight after the order's status. "Received"
means ever received on that order, so the requirement stays met once the
money has been used on an invoice.

**Taking a deposit.** New entry point `record_deposit(store, order_id,
amount)` in `workshop.invoicing`. The order must be on hold, confirmed or
partially shipped (`InvalidStateError` otherwise); the amount must be a
positive integer of cents (`ValidationError`, or `MoneyError` for
non-integers, as for payments). A deposit may not take the money held on the
order above what is still to be billed on it: the amount must not exceed the
order's unbilled value less the deposit currently held on it
(`ValidationError`). The unbilled value is the R16 open value of the order
computed as if it were not on hold. The deposit is stored as a payment
record like any other: next `PAY` id, method `deposit`, the amount, today,
no allocations, nothing to account credit. That record is returned. It is
logged as `payment.recorded` like every payment, then `deposit.received` is
logged against the order id, and then the customer's held orders are
reviewed as after any payment. Taking a deposit never touches account credit
or existing invoices.

**What is held.** For each order, received minus applied minus refunded is
the deposit *held*. New entry point `deposit_status(store, order_id)` in
`workshop.invoicing` returns a dict with exactly the keys `required`,
`received`, `applied`, `refunded` and `held` (cents). Both new entry points
raise `NotFoundError` for an unknown order. Deposits held reduce
the customer's credit exposure (R16) cent for cent, on every order of theirs
including orders on hold, so exposure can go negative and a deposit can be
what releases a held order.

**Using a deposit.** When a shipment of the order is invoiced, the deposit
held on that order is put towards the new invoice straight after it is
issued and before any account credit (R70): as much as the invoice total
allows, the rest stays held for the order's later invoices. With several
deposits the oldest (lowest payment id) is used first. No new payment record
is created: each use is added to the deposit payment's own allocations as
`[invoice number, amount]`, and counts as paid on the invoice.
`deposit.applied` is logged against the invoice number, once, when anything
was applied; the invoice then settles, and earns loyalty, exactly as it
would for any other payment. A deposit is never used on another order's
invoices.

**Giving it back.** When an order is cancelled or closed, whatever deposit
is still held on it moves to the customer's account credit. The unapplied
rest of each deposit payment is recorded in that payment's `to_credit`, and
`deposit.refunded` is logged against the order id, once, directly after the
cancellation event and only if something was refunded. The credit is not
pushed onto open invoices at that moment; it behaves like any account
credit from then on.

**Reports and command line.** Each aged-receivables row gains `deposits`,
the deposits held on that customer's orders; it is not part of `total`, and
a customer with deposits held but no invoice balance gets a row too. Sales
figures are unaffected: a deposit is not a sale. On the command line:
`add-customer` accepts `--deposit-bps N`; a new command `deposit ORDER
AMOUNT` prints `deposit PAY-000001 on SO-000001 USD 10.00 held USD 10.00`
(the payment id, the order, this deposit, then the total now held on the
order); `order` and `quote-convert` print a second line `deposit required
USD 15.00` when the required deposit is above zero; `cancel` prints a second
line `deposit refunded USD 40.00` when a deposit was refunded; and every
`report aging` line ends with ` deposits=USD 0.00` after the total.

**Saved files.** The saved format becomes schema version 3 and round-trips
everything above. Files saved by the current version (schema 2) must still
load: their customers have a deposit rate of 0, their orders require no
deposit and none of their payments is a deposit; the existing version 1
migration must keep working too.
