# Workshop business rules

This is the specification of the `workshop` package. Rules are numbered
R1..R96 and tests cite them by number. Conventions used throughout:

* All money is an integer number of cents. Rates are basis points (bps);
  10000 bps = 100%.
* "Today" is the date of the store's injected `Clock`. Nothing reads the
  wall clock.
* "Rounded half up" always means R2.
* When a rule says an operation raises an error, no state is changed by that
  operation unless the rule says otherwise.
* Where a rule orders things "by X, then Y", ties on X are broken by Y.

## Money (`money`)

**R1 Integer cents.** Amounts, weights, quantities and bps passed to money
functions must be `int` and not `bool`; anything else (float, str, bool)
raises `MoneyError`.

**R2 Rounding.** `round_half_up(n, d)` returns n/d rounded to the nearest
integer with exact halves rounded away from zero (0.5 -> 1, -0.5 -> -1,
1.5 -> 2, -2.5 -> -3). `d` must be positive, else `MoneyError`.

**R3 Basis points.** `apply_bps(amount, bps)` = `round_half_up(amount * bps,
10000)`. Negative `bps` raises `MoneyError`. Negative amounts are allowed.

**R4 Allocation.** `allocate(total, weights)` splits `total` into one share
per weight using the largest-remainder method: each share starts at
`floor(total * w / sum(w))`; the cents left over are handed out one each to
the shares with the largest fractional remainders, ties going to the lowest
index. The shares always sum to `total`. If every weight is zero the weights
are treated as equal. A negative total is allocated as its absolute value and
the shares negated. A negative weight raises `MoneyError`. With no weights
the result is `[]` when `total` is 0 and `MoneyError` otherwise.

**R5 Cumulative proration.** `prorate(total, part, whole)` =
`round_half_up(total * part, whole)`; it requires `whole > 0` and
`0 <= part <= whole`, else `MoneyError`. `prorate_step(total, done, step,
whole)` = `prorate(total, done + step, whole) - prorate(total, done, whole)`.
Whenever an amount is spread over partial quantities (R67, R68, R79, R81)
this step form is used, so the pieces of an amount that is eventually fully
covered sum to it exactly.

**R6 Formatting and parsing.** `format_money(cents, currency)` renders
`"USD 1,234.56"`: currency code, a space, thousands separators, two
decimals; negatives are `"-USD 1,234.56"`. `parse_money(text)` accepts an
optional leading `-`, digits, and optionally a point followed by one or two
digits (`"12"` -> 1200, `"12.3"` -> 1230, `"-0.05"` -> -5); surrounding
whitespace is ignored; anything else (three decimals, commas, empty text,
non-strings) raises `MoneyError`.

## Clock (`config`)

**R7 Clock.** The clock never moves backwards. `advance(days)` requires an
integer `days >= 0`; `set(day)` requires `day >= today` (the same day is
allowed). Violations raise `ValidationError`.

## Catalog (`catalog`)

**R8 Products.** SKUs are unique (`DuplicateError`). Looking up an unknown
SKU raises `NotFoundError`. A product's tax class is one of `standard`,
`reduced`, `zero`; `quantity_step >= 1`; weight, volume and standard cost
are `>= 0`; violations raise `ValidationError`. A variant names a
`parent_sku`, which must already exist (`NotFoundError`) and must not itself
be a variant (`ValidationError`).

**R9 Quantities.** An ordered or quoted quantity must be a positive integer
and a multiple of the product's `quantity_step`, and the product must be
active; otherwise `ValidationError`.

**R10 Price entries.** A price entry needs an existing SKU
(`NotFoundError`), `min_qty >= 1`, `unit_price >= 0` and, when `valid_to` is
set, `valid_to >= valid_from`; otherwise `ValidationError`.

**R11 Effective dates.** A price entry is effective on date d when
`valid_from <= d` and (`valid_to` is unset or `d <= valid_to`). Both ends
are inclusive.

**R12 Quantity breaks.** Among the entries of one price list for one SKU that
are effective on the price date and have `min_qty <= qty`, the entry with
the greatest `min_qty` is used. Ties are broken by the latest `valid_from`,
then by the entry added to the list last.

**R13 Fallback.** The unit price is searched in this order and the first hit
wins: (1) the customer's price list for the SKU, (2) the customer's list for
the SKU's parent, (3) the `retail` list for the SKU, (4) the `retail` list
for the parent. A price list code that does not exist is treated as empty.
If nothing is found `PriceNotFoundError` is raised.

## Customers and credit (`customers`)

**R14 Customers and tiers.** Customer ids are unique (`DuplicateError`);
unknown ids raise `NotFoundError`. The tier is `standard`, `silver` or
`gold` (else `ValidationError`); credit limit and payment terms are `>= 0`.
Tier discount: standard 0 bps, silver 500 bps, gold 1000 bps. Loyalty rate:
standard 0 bps, silver 100 bps, gold 200 bps.

**R15 Tax exemption.** A customer is tax exempt on date d when `tax_exempt`
is set and (`exemption_expiry` is unset or `d <= exemption_expiry`). The
expiry date itself is still exempt.

**R16 Credit exposure.** A customer's exposure is: the sum of the balances
(R69) of all their invoices, plus the open value of all their orders, minus
their account credit. An order on hold has open value 0. Otherwise the open
value is, for each line and for each of `taxable` and `tax`:
`prorate(component, qty - qty_cancelled, qty) - prorate(component,
qty_invoiced, qty)`; plus, for each of the order's shipping charge and
shipping tax: `prorate(component, live_units, units) - prorate(component,
invoiced_units, units)` where `units` is the total ordered quantity,
`live_units` the total not cancelled and `invoiced_units` the total
invoiced. Shipped but uninvoiced quantities therefore still count.
Exposure may be negative.

**R17 Credit limit test.** A new amount exceeds the customer's credit when
`exposure + amount > credit_limit`, or when the customer has an instalment
that is past its due date and still has an open amount (R92), whatever the
exposure. Exactly reaching the limit is allowed.

## Pricing (`pricing`)

**R18 Line gross.** Each line is priced on its own: the unit price comes
from R12/R13 using the line's quantity, the customer's price list and the
price date; `gross = unit_price * qty`. Two lines for the same SKU do not
pool their quantities. A document needs at least one line
(`ValidationError`). Lines are numbered from 1 in the order given.

**R19 Tier discount.** `tier_discount = apply_bps(gross, tier bps)` per
line (R14), using the customer's tier at pricing time. Lines of products
with `discountable = False` get no tier discount and take part in no promo.

**R20 Promo validity.** Every promo code given must exist, be valid on the
price date (`valid_from <= date <= valid_to`, inclusive, `valid_to`
optional) and, if it has a `usage_limit`, have `used < usage_limit`. A code
may be given only once. Any violation raises `PromoError`. Promo definitions
themselves must have a kind of `percent` (value 1..10000 bps) or `fixed`
(value >= 1 cent), `min_subtotal >= 0`, `max_discount >= 1` when set,
`usage_limit >= 1` when set and `valid_to >= valid_from`, else
`ValidationError`; codes are unique (`DuplicateError`).

**R21 Stacking.** Several promos may be combined only if every one of them
is `stackable`; otherwise `PromoError`. A single promo is always allowed.

**R22 Order of application.** The tier discount is applied first. Promos are
then applied one after another: all percent promos before all fixed promos,
and by ascending code within each kind. Each promo works on what remains of
its eligible lines after the tier discount and the promos before it.

**R23 Eligibility and minimum.** A promo's eligible lines are the
discountable lines whose SKU is in the promo's `skus` list (an empty list
means every discountable line). A promo with no eligible line raises
`PromoError`. The promo's `min_subtotal` is compared with the eligible
lines' subtotal after tier discount and before any promo; the promo applies
when that subtotal is `>= min_subtotal` and raises `PromoError` otherwise.

**R24 Promo amount.** With `remaining` = the eligible lines' current net
total: a percent promo grants `apply_bps(remaining, value)`, a fixed promo
grants `value`; the amount is then limited to `max_discount` (if set) and
to `remaining`.

**R25 Overall promo cap.** The promos of one document together never exceed
`apply_bps(S, promo_cap_bps)` (default 3000 bps), where S is the subtotal of
all discountable lines after the tier discount and before promos. Each
promo's amount (R24) is cut to the room left under the cap, so promos
applied later (R22) lose first.

**R26 Promo allocation.** Each promo's final amount is split across its
eligible lines with R4, weighted by the lines' net amounts just before that
promo. Line discounts therefore sum exactly to the promo amount.

**R27 Margin floor.** After promos, each line is checked against its floor:
`floor = cost + apply_bps(cost, min_margin_bps)` (default 1000 bps), where
`cost` is the FIFO cost estimate (R41) of the line's whole quantity. If the
line's net is below `min(gross, floor)` its discounts are reduced until the
net equals `min(gross, floor)`: the promo discount is reduced first and the
tier discount only once the promo discount is zero. The line is flagged
`floor_applied`. A net exactly at the floor is left alone, and the floor
never raises a line above its gross. Discount removed here is not moved to
other lines.

**R28 Line net.** `net = gross - tier_discount - promo_discount` for every
line; the document subtotal is the sum of the nets.

## Tax (`tax`)

**R29 Rates.** A region maps tax classes to bps. Asking a region for a class
it has no rate for raises `TaxError`; an unknown region raises
`NotFoundError`. A region's rounding mode is `line` or `document`, rates are
integers `>= 0`, its shipping tax class must have a rate (`ValidationError`),
and region codes are unique (`DuplicateError`). A customer is taxed by the
region on their record.

**R30 Exclusive prices, line rounding.** `tax = apply_bps(net, rate)` for
each line; `taxable = net`.

**R31 Exclusive prices, document rounding.** For each tax class the tax is
computed once on the class total, `apply_bps(sum of nets, rate)`, and split
across the class's lines with R4 weighted by net. `taxable = net`.

**R32 Inclusive prices.** When the region's prices include tax, the tax
contained in an amount A at rate r is `A - round_half_up(A * 10000, 10000 +
r)`. In line mode this is done per line; in document mode once per tax class
on the class total, split with R4 weighted by net. `taxable = net - tax`.

**R33 Exemption.** For an exempt customer (R15) every tax amount is 0. In an
exclusive region `taxable = net`. In an inclusive region the contained tax
is still removed, so `taxable = net - contained tax` and the customer pays
less than the list amount.

**R34 Shipping tax.** Shipping is taxed on its own at the rate of the
region's `shipping_class`, never pooled with lines, using R30 or R32
according to the region and R33 for exempt customers. The amount payable for
every line and for shipping is `taxable + tax`.

## Inventory (`inventory`)

**R35 Warehouses and lots.** Warehouse codes are unique (`DuplicateError`);
unknown codes raise `NotFoundError`. Receiving creates a lot with the next id
`LOT-000001`, `LOT-000002`, ... holding the SKU, warehouse, received date,
unit cost and quantity. Quantity must be a positive integer and unit cost
`>= 0` (`ValidationError`). When no cost is given the product's standard
cost is used. Lots emptied by a movement disappear; ids are never reused.

**R36 Availability.** Available stock of a SKU in a warehouse = quantity on
hand there minus the reservations active there. A reservation is active on
date d when it has no expiry or `d <= expires`: it still holds stock on its
expiry date and stops the day after. Reserving more than is available in
that warehouse raises `InsufficientStockError`; a reservation quantity must
be positive (`ValidationError`).

**R37 Allocation priority.** To allocate a quantity, active warehouses are
considered by ascending `priority`, then code. If any single warehouse has
the whole quantity available, the first such warehouse supplies all of it.
Otherwise warehouses are drained in that order until the quantity is met or
stock runs out. Inactive warehouses are never allocated from. Allocating a
quantity of 0 reserves nothing; a negative quantity raises
`ValidationError`.

**R38 Back-orders.** When a confirmed order's line cannot be fully
allocated, the shortfall is recorded as a back-order carrying the order's
`placed_on` date. Quote holds (R49) never create back-orders.

**R39 Filling back-orders.** Back-orders are served by `placed_on` date,
then order id, then line number, each using R37 on whatever is available;
partial fills are allowed and the unfilled rest stays queued. Filling runs
after: stock is received, a positive adjustment, a transfer, a return is
restocked, an order is cancelled or closed, a quote is revised, rejected,
expired or converted, and expired reservations are purged.

**R40 FIFO consumption.** Shipping takes stock from the shipping warehouse's
lots oldest first (received date, then lot id). The cost of goods sold of a
shipment line is the sum of `unit_cost * quantity taken` over the lots used.
Only reserved stock can be shipped: the quantity must not exceed what is
reserved for that order line in that warehouse (`InsufficientStockError`).

**R41 FIFO cost estimate.** The estimated cost of the next q units of a SKU,
used by R27, walks all lots of the SKU in every warehouse oldest first
(received date, then lot id), ignoring reservations and warehouse status;
units beyond the total on hand are costed at the product's standard cost.

**R42 Adjustments.** A stock adjustment is a non-zero integer
(`ValidationError`). A positive adjustment creates a new lot dated today at
the given cost (default standard cost). A negative adjustment removes units
FIFO and may only remove available stock (R36); otherwise
`InsufficientStockError`.

**R43 Transfers.** A transfer moves available stock (R36) from one warehouse
to a different one (`ValidationError` if they are the same;
`InsufficientStockError` if more than is available). Units leave the source
FIFO and arrive as new lots that keep the original received date and unit
cost, so their FIFO position is preserved.

**R44 Expiry purge.** `expire_reservations` removes every reservation whose
expiry date is before today and logs one `reservation.expired` event for
each, then fills back-orders (R39). Expired reservations stop counting
against availability from the day after their expiry even before they are
purged (R36).

## Quotes (`quotes`)

**R45 Creation.** A quote gets the next id `Q-000001`, ... and one version
numbered 1, priced with R18-R28 at today's prices and the customer's tier
today. `valid_until = today + quote_validity_days` (default 30). The status
is `draft`. Creating a quote does not use up promo usage.

**R46 Status machine.** `draft -> sent` (send), `sent -> accepted` (accept),
`sent -> rejected` (reject), `accepted -> converted` (convert). Any other
transition raises `InvalidStateError`.

**R47 Expiry.** A quote is valid through `valid_until` inclusive. Sending,
accepting or converting a quote after that date sets its status to
`expired`, releases its holds and raises `QuoteExpiredError` (this status
change is kept). `expire_quotes` does the same, without raising, for every
quote in `draft`, `sent` or `accepted` and returns their ids.

**R48 Revision.** A quote in `draft`, `sent` or `expired` can be revised
(`InvalidStateError` otherwise). Revision appends a new version, numbered
one higher, priced today with the customer's tier today and a new
`valid_until`; the status returns to `draft`. Earlier versions are kept
unchanged. If pricing fails the quote is left untouched.

**R49 Stock holds.** A quote created with `hold_stock` reserves, for each
line of its current version, as much as R37 can allocate (partial holds are
fine, nothing is back-ordered). The hold expires on the earlier of
`valid_until` and `today + hold_days` (default 7). Revising a quote releases
the old holds and places new ones; rejecting, expiring or converting it
releases them.

**R50 Conversion.** Converting an accepted, unexpired quote creates an order
whose lines carry the unit prices, tier discounts, promo discounts and nets
of the quote's latest version unchanged, whatever prices, tier or promo
validity are today. Tax (including exemption), shipping and the credit check
are evaluated on the conversion date as for any order (R52, R53). Each promo
of the quote has its `used` count increased by one without checking the
limit. The quote's holds are released before the order allocates, so the
order can take the held stock; the quote becomes `converted` and records the
order id, and the order records the quote id.

## Orders (`orders`)

**R51 Placement.** Placing an order prices its items today (R18-R28), gives
it the next id `SO-000001`, ... and today's date as `placed_on`, and
increases `used` by one on each promo applied.

**R52 Order totals.** Lines are taxed together under the customer's region
(R29-R33) with the exemption status of the order date. The shipping charge
(R61-R64) is computed from the whole order and taxed by R34. Each line
stores `taxable` and `tax`; the order stores the shipping charge net of tax
and the shipping tax. `order total = sum(taxable + tax) + shipping charge +
shipping tax`.

**R53 Credit hold.** If the order's total exceeds the customer's credit
(R17, evaluated before the order is added) the order starts `on_hold`:
it reserves no stock, creates no back-orders and has no exposure (R16).
Otherwise it starts `confirmed`.

**R54 Releasing holds.** `review_hold` confirms a held order when its total
no longer exceeds the customer's credit (R17) and returns whether it did;
`release_hold` confirms it unconditionally. A confirmed order then allocates
stock (R55). `review_holds` reviews a customer's held orders by `placed_on`,
then id, each seeing the exposure added by those released before it. It runs
automatically after a payment, a loyalty redemption, a credit note and an
order cancellation for that customer. Reviewing or releasing an order that is
not on hold raises `InvalidStateError`.

**R55 Allocation.** A confirmed order allocates each line in line-number
order with R37 and back-orders shortfalls (R38).

**R56 Shipping.** An order can ship only while `confirmed` or
`partially_shipped` (`InvalidStateError`). A shipment is from one warehouse
and names line quantities; it needs at least one line and each quantity must
be a positive integer (`ValidationError`), each line must exist
(`NotFoundError`) and each quantity must not exceed what is reserved for
that line in that warehouse (`InsufficientStockError`). All checks happen
before any stock moves.

**R57 Status after shipping.** After a shipment the order is `shipped` when
no line has quantity left open (`qty - qty_shipped - qty_cancelled = 0` for
all lines) and `partially_shipped` otherwise.

**R58 Ship available.** `ship_available` ships everything reserved for the
order, creating one shipment per warehouse that holds reservations, in
warehouse priority order (priority, then code). It returns the shipments,
possibly none.

**R59 Cancellation.** Cancelling an `on_hold` or `confirmed` order makes it
`cancelled` and reduces `used` by one (not below 0) on each of its promos.
Cancelling a `partially_shipped` order makes it `closed`: the unshipped
quantities are cancelled, shipped quantities stand, and promo usage is not
restored. Other states raise `InvalidStateError`. In both cases every open
quantity is added to `qty_cancelled`, the order's reservations and
back-orders are dropped, then back-orders are filled (R39), then the
customer's held orders are reviewed (R54).

**R60 Shipment records.** A shipment gets the next id `SH-000001`, ...,
the ship date, its warehouse, per line the quantity and cost of goods sold
(R40), and the number of parcels from R65 using the products' unit weights.

## Shipping charges (`shipping`)

**R61 Chargeable weight.** For a whole order: actual weight = sum of
`weight_grams * qty`; volumetric weight = total `volume_cm3 * qty` divided by
`volumetric_divisor` (default 5), rounded up. Chargeable weight is the
greater of the two.

**R62 Weight bands.** Bands are `(max_grams, charge)` pairs in ascending
order (default 1000 g -> 500, 5000 g -> 900, 20000 g -> 1800). The charge is
that of the first band with `chargeable <= max_grams` (the limit itself is
inside the band). Above the last band the charge is the last band's charge
plus `shipping_extra_per_kg` (default 100) for every started 1000 g over the
last limit. A chargeable weight of 0 costs 0.

**R63 Free shipping.** Standard shipping is free when the order's
merchandise subtotal (sum of line nets, R28) is `>=` the customer's
threshold: `free_shipping_threshold` (default 20000), or half of it rounded
down for gold customers.

**R64 Express.** Express shipping costs `apply_bps(band charge,
express_multiplier_bps)` (default 15000 bps) and is never free under R63.
Methods other than `standard` and `express` raise `ValidationError`.

**R65 Parcels.** Shipped units are packed in line order into parcels of at
most `max_parcel_grams` (default 20000): units go into the current parcel
while they fit (a parcel may be filled exactly to the limit), and a new
parcel is started when the next unit does not fit. Weightless units always
fit. A single unit heavier than the limit raises `ShippingError`.

## Invoicing (`invoicing`)

**R66 Invoices.** Each shipment is invoiced exactly once
(`InvalidStateError` on a second attempt). Invoice numbers are
`INV-<year>-0001`, ... counted separately per calendar year of the issue
date, without gaps. `due_on = issue date + the customer's terms_days`.

**R67 Invoice lines.** An invoice has one line per shipment line, for the
shipped quantity: `gross = unit_price * qty`, and `discount` (tier plus
promo), `taxable` and `tax` are each the order line's amount prorated with
R5 by the quantity invoiced before, the quantity on this invoice and the
ordered quantity. The line total is `taxable + tax`.

**R68 Shipping on invoices.** The order's shipping charge and shipping tax
are each prorated with R5 by units: units invoiced before on the order,
units on this invoice, total units ordered. Shipping on units that are later
cancelled is never billed.

**R69 Totals and balance.** `invoice total = sum of line totals + shipping +
shipping tax`. `balance = total + late fees - paid - credited + refunded`,
where `late fees` are the fees charged on the invoice's instalments (R93,
never part of `total`), `credited` is the total of the invoice's credit
notes and `refunded` the part of them that went to account credit (R73). An invoice is `open` until
its balance reaches 0, when it becomes `paid` with today as `paid_on`; it
never reopens.

**R70 Account credit.** When an invoice is issued, the customer's account
credit is applied to it immediately, up to its total, as a payment of method
`account_credit`. `apply_account_credit` does the same for all open invoices,
in the collection order of R94, and returns nothing when there is no credit
or no balance.

**R71 Payments.** A payment must be a positive integer amount
(`ValidationError`, `MoneyError` for non-integers). It is applied to the
customer's open invoices in the collection order of R94, which without
instalment plans is oldest first: by issue date, then invoice number. Each
payment gets the next id `PAY-000001`, ... and records its allocations, one
`[invoice number, amount]` per invoice that received money, in invoice
order.

**R72 Overpayment.** Whatever part of a payment is not needed by open
invoices is added to the customer's account credit.

**R73 Credit notes.** Credit notes are numbered `CN-<year>-0001`, ... per
calendar year. `total = sum of line (taxable + tax) + shipping + shipping tax
- fee`. Amounts must not be negative, the fee must not exceed the credited
taxable amount, lines must exist on the invoice (`NotFoundError`), and the
invoice's credit notes together must not exceed the invoice total
(`ValidationError`). The credit reduces the invoice balance first; the part
exceeding the balance is added to the customer's account credit.

**R74 Loyalty earned.** When an invoice becomes paid, the customer earns
`apply_bps(base, rate)` loyalty credit, where `rate` is the loyalty rate of
their tier on that day (R14) and `base = max(0, M - C - R)`: M the
invoice's merchandise (sum of line `taxable`, no shipping, no tax), C the
taxable amount credited on it so far (before fees), R the loyalty credit
redeemed against it.

**R75 Loyalty clawback.** A credit note issued against an already paid
invoice recomputes R74 with the rate stored when it was paid, and the
difference is taken from the customer's loyalty credit, which may become
negative.

**R76 Loyalty redemption.** Loyalty credit can pay part of an open invoice:
the amount must be positive, at most the customer's loyalty credit and at
most the invoice balance (`ValidationError`). It is recorded as a payment of
method `loyalty`.

## Returns (`returns`)

**R77 Return window.** A return is accepted when `today - invoice issue
date <= window` days: `return_window_days` (default 30), plus
`gold_return_extra_days` (default 15) for gold customers, or
`faulty_window_days` (default 365) for reason `faulty` whatever the tier.
Later returns raise `ReturnWindowError`. Reasons are `unwanted` and
`faulty`, conditions `resalable` and `damaged` (`ValidationError`).

**R78 Returnable quantity.** A return names lines of one invoice. Each line
must exist (`NotFoundError`); each quantity must be a positive integer and
at most the invoice line's quantity minus what was already returned on it;
at least one line is needed (`ValidationError`).

**R79 Refund amounts.** For each returned line the refunded `taxable` and
`tax` are the invoice line's amounts prorated with R5 by: quantity returned
before, quantity returned now, invoice line quantity. Discounts and tax are
thereby reversed in proportion, and several partial returns of a line refund
exactly its amounts.

**R80 Restocking fee.** Fee per line = `apply_bps(refunded taxable, rate)`:
`restocking_fee_bps` (default 1500) for unwanted, resalable goods;
`damaged_fee_bps` (default 5000) for unwanted, damaged goods; 0 for faulty
goods. The fee reduces the refund and carries no tax; the refunded tax is not
reduced by it.

**R81 Shipping refund.** Shipping is refunded only for faulty returns: the
invoice's shipping and shipping tax are each prorated with R5 by units
returned as faulty before, units in this return, and the invoice's total
units.

**R82 Credit and restock.** A return issues one credit note (R73) for
`sum(taxable + tax) - fees + shipping refund` and records it. Unwanted,
resalable goods go back into the warehouse they shipped from as a new lot
dated today, at unit cost `round_half_up(shipment line COGS, shipment line
quantity)`; damaged or faulty goods are not restocked. Returned quantities
are recorded on the invoice line and the order line; the order's status does
not change. Return ids are `RET-000001`, ....

## Audit (`audit`)

**R83 Append-only log.** Events are numbered 1, 2, 3, ... without gaps and
each stores the hash of the previous event (empty for the first) and its own
SHA-256 hash over its sequence number, date, kind, reference, data and
previous hash. Events are immutable and the data passed in is copied.
`verify` raises `IntegrityError` if numbering, chain or any hash is wrong.
An event needs a kind and a reference (`ValidationError`).

**R84 Events.** Operations log these kinds, with the reference in brackets:
`stock.received` [lot id], `stock.adjusted` [sku], `stock.transferred`
[sku], `reservation.expired` [owner id], `backorder.filled` [order id],
`quote.created`, `quote.revised`, `quote.sent`, `quote.accepted`,
`quote.rejected`, `quote.expired`, `quote.converted` [quote id],
`order.placed`, `order.held`, `order.released`, `order.shipped`,
`order.cancelled`, `order.closed` [order id], `invoice.issued`,
`invoice.paid` [invoice number], `payment.recorded` [payment id],
`credit_note.issued` [credit note number], `loyalty.adjusted` [invoice
number], `return.created` [return id], `plan.created`, `late_fee.charged`
[invoice number]. An operation that raises logs
nothing, except the `quote.expired` of R47.

## Persistence (`store`)

**R85 Save and load.** A store is saved as one JSON document with
`schema_version` 3, sorted keys and two-space indentation, written to a
temporary file and then moved into place. Saving the same state twice gives
byte-identical files, and loading a saved store gives a store whose
`to_dict()` equals the original's. The clock is not saved; the loader is
given one. Sequence counters are saved, so numbering continues after a load.

**R86 Schema checks.** Loading rejects, with `SchemaError`: content that is
not valid JSON or not an object, a missing or non-integer `schema_version`,
versions below 1 or above the current one, missing sections and records with
unknown fields. Version 1 files are migrated: each customer's `credit`
becomes `account_credit` and `loyalty_credit` starts at 0; order status
`open` becomes `confirmed`. Version 2 files are migrated: no invoice has an
instalment plan and `late_fee_bps` takes its default. The saved audit log is verified on load
(`IntegrityError`).

## Reports (`reports`)

**R87 Aged receivables.** One row per customer with a non-zero invoice
balance, sorted by customer id. Each open balance falls into a bucket by
`days overdue = today - due_on`; for an invoice with an instalment plan each
instalment's open amount (R92) is bucketed by that instalment's own due
date instead: `current` (<= 0), `d1_30` (1..30),
`d31_60` (31..60), `d61_90` (61..90), `over_90` (> 90). Rows carry the five
buckets and their `total`.

**R88 Stock valuation.** One row per (SKU, warehouse) with stock, sorted by
SKU then warehouse, giving quantity and value = sum of `lot qty * lot unit
cost`; plus the grand total. Reserved stock and inactive warehouses are
included.

**R89 Sales by period.** One row per calendar month (`YYYY-MM`) that has
activity, sorted by period. `merchandise`, `shipping` and `tax` come from
invoices by issue date; `credits` = credit notes' taxable + shipping - fee by
credit note date, and their tax is subtracted from `tax`; `cogs` = shipments'
cost of goods by ship date minus the value restocked by returns (R82) by
return date; `net_sales = merchandise + shipping - credits`; `margin =
net_sales - cogs`.

## Command line (`cli`)

**R90 Commands.** `workshop --store FILE --today YYYY-MM-DD COMMAND ...`
loads the store, runs one command and saves the store (the `report` and
`audit` commands do not save). `init` creates a new file and refuses to
overwrite an existing one; every other command needs an existing file. Money
arguments use R6 `parse_money`; money is printed with R6 `format_money` in
the store's currency. A business error prints `error: <message>` to the
error stream, returns exit status 2 and leaves the file unchanged; success
returns 0. `ship` invoices each shipment it creates. `tick` expires quotes
(R47) and then reservations (R44), then charges late fees (R93) and, when
any were charged, prints a second line `charged <n> late fees <total>`.
`plan INVOICE COUNT [--interval DAYS]` creates a plan (R91) and prints one
line per instalment, `<invoice number> <n> due <YYYY-MM-DD> <amount>`.
`report schedule` prints R96 as `<YYYY-MM-DD> <invoice number> <n>
open=<amount> late_fee=<amount>` per row.

## Instalment plans (`invoicing`)

**R91 Plans.** `create_plan(store, invoice_number, count, interval_days=30)`
spreads an invoice's balance over `count` instalments and returns the plan
status (R92). The invoice must exist (`NotFoundError`), be `open`, have no
plan yet and not be overdue (`today <= due_on`), else `InvalidStateError`.
`count` is an integer `>= 2` and `interval_days` an integer `>= 1`, and the
balance must be at least `count` cents, else `ValidationError`. The amounts
are `allocate(balance, [1] * count)` (R4), so leftover cents go to the
earliest instalments. Instalment n (from 1) is due on `due_on + (n - 1) *
interval_days`; the invoice's own `due_on` does not change. `plan.created`
is logged.

**R92 Open amounts.** Whatever reduces the invoice balance (payments,
account credit, loyalty redemption, credit notes) settles the instalments
in order, earliest first; a late fee (R93) adds to the instalment it was
charged on. So the balance always sits on the latest instalments:
instalment n is open for `min(amount + late fee, max(0, balance - amounts
and late fees of all later instalments))`, and the open amounts add up to
the balance. `plan_status(store, invoice_number)` returns one dict per
instalment in order, `{"instalment": n, "due_on": date, "amount": ...,
"late_fee": ..., "open": ...}`, and `[]` for an invoice without a plan.

**R93 Late fees.** `charge_late_fees(store)` looks at every open invoice
with a plan (issue date, then invoice number) and at its instalments in
order. An instalment that is past its due date (`today > due date`), still
has an open amount and was never charged before is charged
`apply_bps(open amount, late_fee_bps)` (default 200); a fee of zero is not
charged. Each fee is recorded on its instalment, raises the invoice balance
and logs `late_fee.charged`. The function returns the fees charged in that
order as `(invoice number, instalment number, fee)` tuples.

**R94 Collection order.** Money applied to a customer's open invoices goes
in two passes over the invoices in order (issue date, then invoice number).
The first pass pays what is due now on each: the whole balance of an invoice
without a plan, and on an invoice with a plan the open amounts of the
instalments with `due date <= today`. The second pass puts what is left
towards the remaining balances in the same order. Only what is still left
then becomes account credit (R72).

**R95 Exposure and credits.** Late fees are part of the balance and hence of
exposure (R16), but not of the invoice total: credit notes are still limited
by the total (R73), sales figures (R89) ignore them, and the invoice is paid
(R69, R74) only when the balance including fees is zero.

**R96 Instalment schedule.** `instalment_schedule(store)` returns one row
per instalment that has an open amount, sorted by due date, then invoice
number, then instalment number: `invoice`, `customer`, `instalment`,
`due_on`, `open`, `late_fee`.
