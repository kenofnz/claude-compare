# Change request: selling in packs as well as singles

## Why

Many of our products leave the supplier boxed, and customers want to order
"two packs" rather than "twenty-four". Today every quantity in the system is
a count of individual pieces. We want a product to be orderable in a second
unit, the pack, with its own price where we set one, while the warehouse
keeps counting, costing and weighing individual pieces exactly as it does
now. In this brief a *single* is one piece and a *pack* is a fixed number of
singles of one product.

Everything not mentioned here keeps working as `RULES.md` describes, all
existing function signatures must keep working (a two-element item still
means singles), and the existing tests must still pass apart from
assertions on the schema version number.

## What we want

**Products and prices.** A product record may be given `pack_size`, the
number of singles in a pack; without one (the default, `None`) the product
is sold in singles only. A pack size must be an integer of at least 2 and a
multiple of the product's quantity step, otherwise adding the product
raises `ValidationError`. A price entry gains `unit`, `"each"` by default or
`"pack"`: a pack entry is the price of one pack, its minimum quantity counts
packs, and it may only be added for a product that has a pack size
(`ValidationError`, also for any other unit value).

**Ordering and quoting.** Wherever items are given as `(sku, qty)` they may
also be given as `(sku, qty, unit)`, the unit being exactly `"each"` or
`"pack"`. A pack line needs a product with a pack size and any positive
whole number of packs; the quantity step applies to single lines only. A
wrong unit, or a pack line for a product without a pack size, raises
`ValidationError` like the other quantity errors of R9. On a pack line every
quantity we record, on the quote, the order, its shipments, invoices,
credit notes and returns, counts packs, and the unit price is the price of
one pack, so gross is still unit price times quantity and the tier
discount, promotions, tax and all per-line proration work on the line as
they do today. A pack line and a single line for the same product are
separate lines and never pool.

**Which price.** A single line is priced exactly as today and never looks
at pack entries. For a pack line we look, first hit wins, for a pack entry
for that very SKU in the customer's price list, then for one in the retail
list, in each list choosing among effective pack entries by the number of
packs under the usual break and tie rules (R11, R12). Pack entries are never
inherited from a parent product. If there is no pack entry, the pack costs
the single price times the pack size, where the single price is the one the
existing search (R12, R13, including the parent fallback) gives for the
line's total number of singles.

**Stock, cost and weight stay in singles.** Lots, availability,
reservations, back-orders, adjustments, transfers and the stock valuation
count singles. A pack line reserves and back-orders its singles (packs times
pack size), but a warehouse only ever commits whole packs to it: if one
warehouse can cover the whole line it does, as today; otherwise each
warehouse in the usual order contributes the largest whole number of packs
it has available, and the rest is back-ordered. The same holds when
back-orders are filled and for quote holds (which still back-order
nothing). Shipping a pack line names packs and needs that many packs'
singles reserved in that warehouse (`InsufficientStockError` otherwise, with
nothing changed, as in R56); cost of goods is FIFO over the singles actually
taken. The margin floor uses the cost estimate of all the singles
on the line. Shipping weight and volume count every single. When parcels are
planned, a pack is one indivisible unit weighing pack size times the
product's weight: it is never split between parcels, and a pack heavier
than the parcel limit raises `ShippingError`.

**Money that follows the goods.** Wherever shipping charges are spread "by
units", they are now spread by singles, so a pack of twelve carries twelve
times the share of one single: this applies to shipping and shipping tax on
invoices (R68), to the shipping part of an order's open value in credit
exposure (R16) and to the shipping refund on faulty returns (R81). Line
amounts are still spread by the line's own quantity. A returned pack that
is restocked comes back as its singles, in one new lot, at a unit cost of
the shipment line's cost of goods divided (rounded half up) by the singles
on that shipment line; the restocked value follows from that.

**Reports and command line.** New entry point `sales_by_product(store)` in
`workshop.reports`: a list of rows sorted by SKU, one for each SKU that
appears on an invoice, each a dict with exactly `sku`, `units` and
`merchandise`. `units` is the singles on that SKU's invoice lines minus the
singles of the quantities on credit-note lines against those invoice lines;
`merchandise` is the taxable amount of those invoice lines minus the taxable
amount of those credit-note lines (before fees). On the command line,
`add-product` accepts `--pack-size N`; `set-price` accepts `--unit pack`;
`quote` and `order` items are written `SKU=QTY` for singles (`SKU:each=QTY`
is accepted too) and `SKU:pack=QTY` for packs; the unit count that `ship`
prints is in singles; and `report products` prints one line per row in the
form `FILTER units=15 merchandise=USD 137.97`.

**Saved files.** The saved format becomes schema version 3 and round-trips
everything above. Files saved by the current version (schema 2) must still
load: none of their products has a pack size, all their prices are single
prices and all their lines are single lines, and everything in them (open
orders, back-orders, invoices, returns) must carry on to the cent as before.
The existing version 1 migration must keep working too.
