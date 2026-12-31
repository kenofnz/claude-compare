# Change request: tax per invoice in document-rounding regions

## Why

In regions whose tax is rounded per document, the tax authority expects each
invoice to carry the tax computed on that invoice's own totals per tax
class. We only do that for the order; every invoice then takes a per-line
share by quantity, so partial invoices can show a cent more or less than the
rate applied to what they bill. We want invoices in those regions taxed as
documents, still adding up to the order to the cent, and we want a tax
report per class to file from.

Everything not mentioned here keeps working as `RULES.md` describes, all
existing function signatures must keep working, and the existing tests must
still pass apart from assertions on the schema version number.

## New entry point

- **`workshop.reports.tax_report(store)`** returns a list of dicts, one per
  calendar month and tax class, each with exactly the keys `period`
  (`"YYYY-MM"`), `tax_class`, `taxable` and `tax`, sorted by period and then
  tax class, leaving out rows whose `taxable` and `tax` are both zero.

## What we want

**Which orders.** An order is *taxed by document* when its customer's region
has rounding `document` and the order was not tax exempt on its order date
(R52). That is decided once, when the order is created, and governs all of
its invoices, also those issued after an exemption has expired. Orders in
line-rounding regions and exempt orders are invoiced exactly as today. The
order itself (its lines' taxable and tax, its total) is computed as today in
every region.

**Invoices where prices exclude tax.** The lines of an invoice get their
gross, discount and taxable amounts as today (R67). Their tax is then
worked out per tax class, for each class that has lines on the invoice.
Take B as the sum, over all the order's lines of that class, of
`prorate(line taxable, quantity invoiced including this invoice, line
quantity)`. The tax due to date is `apply_bps(B, the class's rate)`. The
invoice's tax for the class is that figure minus the tax already invoiced
for the class on the order's earlier invoices, meaning the tax those
invoices actually carry on their lines, not a recomputation. It is shared
out over this invoice's lines of the class by R4, weighted by their taxable
amounts, in the order of the invoice's lines. A class with no line on the
invoice gets nothing on it. So once every unit of an order is invoiced, its
invoices carry exactly the order's tax per class and add up to the order
total, although one line's invoices may differ by a cent from that order
line's own tax.

**Invoices where prices include tax.** The same, in terms of amounts
payable. A line's amount payable on the invoice is what it is today, its
prorated taxable plus its prorated tax, and does not change. B is the sum,
over the order's lines of the class, of `prorate(taxable, n, quantity) +
prorate(tax, n, quantity)`, n being the quantity invoiced including this
invoice. The tax due to date is the tax contained in B at the class's rate
(R32): `B - round_half_up(B * 10000, 10000 + rate)`. The invoice's tax for
the class is that minus the tax already invoiced for the class, shared by R4
weighted by the lines' amounts payable; each line's taxable becomes its
amount payable minus its share of the tax.

**What does not change.** Shipping and shipping tax are prorated by units as
today. Credit notes and returns still prorate the invoice line's own taxable
and tax (R79), so they follow whatever the invoice carries.

**Credit exposure.** Exposure must keep moving from the order to its
invoices cent for cent (R16). For an order taxed by document where prices
exclude tax, the tax part of the lines' open value is therefore, for each
tax class of the order, `apply_bps(B, rate)` minus the tax already invoiced
for the class, with B now the sum over the order's lines of that class of
`prorate(line taxable, quantity not cancelled, line quantity)`. The taxable
part and the shipping part are as today, and so is the whole formula where
prices include tax, because amounts payable per line are unchanged there.

**Tax report.** Each invoice line adds its taxable and tax to the tax class
of its order line, in the month of the invoice. An invoice's shipping and
shipping tax go to the shipping class of the customer's region. Credit
notes subtract in the month of the credit note: each credit line from the
class of the invoice line it refers to, and the note's shipping and shipping
tax from the region's shipping class; restocking fees are ignored. All
regions are reported together, and the report's tax for a month equals the
`tax` of the sales report for that month.

**Command line.** `report tax` (a new value for the existing `report`
command) prints one line per row of the tax report in the form `2024-03
standard taxable=USD 13.60 tax=USD 1.13`, and like the other reports does
not save. There are no new options.

**Saved files.** The saved format becomes schema version 3 and round-trips
everything needed for the above, including whether an order was exempt on
its order date. Files saved by the current version (schema 2) must still
load. Their orders are taxed by document or not by the same test, using R15
on the customer's record in the file and the order's `placed_on` date. An
order in such a file may be partly invoiced under the old proration; its
next invoices follow the new rule, and because that rule subtracts the tax
actually invoiced so far, the order's invoices still add up to the order
total. The existing version 1 migration must keep working too.
