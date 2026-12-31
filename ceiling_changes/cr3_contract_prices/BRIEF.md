# Change request: customer contract prices

## Why

Our larger accounts negotiate their own prices: a fixed unit price for one
product, for a period, sometimes for a limited total quantity. Today we fake
this with one-customer price lists, which cannot express a quantity limit,
still attract the tier discount and promotions on top of an already
negotiated price, and earn loyalty credit we never meant to give. We want
contracts as a first-class thing that takes precedence over price lists and
is netted out of every discount and reward.

Everything not mentioned here keeps working as `RULES.md` describes, all
existing function signatures must keep working, and the existing tests must
still pass apart from assertions on the schema version number and on the
complete list of configuration settings.

## What we want

**Agreeing a contract.** New entry point in `workshop.pricing`:
`add_contract(store, customer_id, sku, unit_price, valid_from,
valid_to=None, min_qty=1, max_qty=None)`, returning the new contract's id,
numbered `CT-000001`, `CT-000002`, ... The customer and the product must
exist (`NotFoundError`). The price is an integer of cents, zero or more; the
minimum quantity an integer of at least 1; the maximum quantity, if given,
an integer not below the minimum quantity; the end date, if given, not
before the start date; anything else, bools included, raises
`ValidationError`. A contract is in force from its start date to its end
date, both inclusive, or indefinitely without an end date. Adding one logs
`contract.added` against the contract id.

**Which price a line gets.** When a line is priced for a customer, on the
price date, a contract of that customer for the line's SKU is a candidate
if it is in force, its minimum quantity is not above the line quantity and,
when it has a maximum quantity, it still has at least the line quantity
left, counting what earlier lines of the same document already take from
it. Among several candidates the greatest minimum quantity wins, then the
latest start date, then the contract added last. Only if the SKU itself has
no candidate, and it is a variant, are its parent's contracts tried in the
same way. If there is a contract, its price is the line's unit price,
whatever the price lists say and even if they hold no price at all; if
there is none, the line is priced as today. A line is either wholly under a
contract or not at all: a line too large for what is left of every
candidate falls back to the price lists in full. All the usual quantity
rules still apply to the line.

**No discounts on top.** A contract line gets no tier discount and takes
part in no promotion: for promotions it is treated exactly like a line of a
non-discountable product (not eligible, not counted in any promotion
minimum or in the base of the overall cap, and a promotion left with no
eligible line fails as today). The margin floor never changes a contract
line, even when the contract price is below cost.

**Using up the quantity.** Each contract counts the quantity consumed under
it. Pricing something and creating or revising a quote consume nothing.
Creating an order adds the quantity of each of its contract lines, also
when the order starts on hold. Converting a quote keeps its lines exactly
as quoted, as R50 says, contract lines included, and adds their quantities
without checking that the contract is still in force or has enough left, so
consumption can pass the maximum. When an order is cancelled or closed, the
quantities cancelled at that moment on contract lines are given back.
Returns give nothing back. What is left of a contract is its maximum minus
what is consumed, never less than zero, and `None` for a contract without a
maximum. New entry point `contract_usage(store, contract_id)` in
`workshop.pricing` returns `{"consumed": ..., "remaining": ...}`
(`NotFoundError` for an unknown id).

**Loyalty and returns.** Contract lines earn no loyalty credit: in R74 the
merchandise M and the credited amount C count only invoice lines that are
not contract lines (the redeemed amount R is unchanged), so a credit note
on a contract line claws nothing back either. Unwanted, resalable goods
from a contract line pay a restocking fee at a new setting,
`contract_restocking_fee_bps` (default 2500), instead of the usual rate;
each line of a return uses its own rate, and damaged and faulty returns
are unchanged. Tax, shipping, credit exposure and stock are not affected by
contracts except through the prices themselves.

**Reports and command line.** New entry point `contract_report(store)` in
`workshop.reports`: one dict per contract, sorted by contract id, with
exactly the keys `contract` (the id), `customer`, `sku`, `unit_price`,
`max_qty`, `consumed`, `remaining` (as above) and `billed`. `billed` is the
taxable amount of the invoice lines priced under the contract minus the
taxable amount of credit-note lines against those invoice lines (before
fees). On the command line, `add-contract CUSTOMER SKU PRICE [--from DATE]
[--to DATE] [--min-qty N] [--max-qty N]` adds a contract starting today
unless `--from` is given and prints `contract CT-000001 for C-1 WIDGET at
USD 8.00`; `report contracts` prints one line per row in the form
`CT-000001 C-1 WIDGET price=USD 8.00 consumed=4 remaining=2 billed=USD
24.00`, with `remaining=unlimited` for a contract without a maximum.

**Saved files.** The saved format becomes schema version 3. Contracts are
saved in a new section `contracts` of the file, a list in creation order
like the other record sections and subject to the same schema checks (the
section is required; records with unknown fields are rejected), and
everything above round-trips. Files saved by the current version (schema 2)
must still load: they have no contracts, none of their lines is a contract
line, and they get the default contract restocking fee. The existing
version 1 migration must keep working too.
