# Change request: filling back-orders with an approved substitute

## Why

When a product runs short, an order line sits on back-order until stock
arrives, even when an equivalent product is on the shelf. Sales want to be
able to ship an approved alternative instead, at the price the customer was
promised, without the order, its invoices or the customer's credit position
moving by a cent, and without quietly selling below our margin floor.

Everything not mentioned here keeps working as `RULES.md` describes, all
existing function signatures must keep working, and the existing tests must
still pass apart from assertions on the schema version number.

## New entry points

- **`workshop.catalog.approve_substitute(store, sku, substitute_sku)`**
  returns a list of the SKUs now approved as substitutes for `sku`, in the
  order they were approved.
- **`workshop.orders.substitute_backorder(store, order_id, line_no,
  substitute_sku)`** returns the order line that now carries the substitute:
  the very line object held in the order's `lines`.
- **`workshop.reports.substitution_report(store)`** returns a list of dicts,
  one per order line that carries a substitute (whatever the order's
  status), sorted by order id then line number, each with exactly the keys
  `order`, `line_no`, `ordered_sku` (the SKU originally ordered), `sku`,
  `qty`, `net`, `qty_shipped` and `cogs` (the cost of goods of that line's
  shipments so far).

## What we want

**Approving.** Both SKUs must exist (`NotFoundError`), be different and
have the same tax class (`ValidationError`), and a substitute can be
approved for a product only once (`DuplicateError`). Approval is
one-directional: approving B for A says nothing about A for B.
`substitute.approved` is logged against `sku`.

**Substituting.** The following are checked in this order, and a failure
changes nothing: the order exists (`NotFoundError`) and is confirmed or
partially shipped (`InvalidStateError`); the line exists (`NotFoundError`);
the substitute is approved for the line's SKU (`ValidationError`); the line
has a back-ordered quantity (`ValidationError`); the substitute has stock
available (R36) in at least one active warehouse (`InsufficientStockError`);
the margin check below passes (`ValidationError`). The quantity moved is the
smaller of the line's back-ordered quantity and the substitute's available
stock summed over the active warehouses.

If the quantity moved is the whole line, the line stays where it is, with
its line number, quantity and amounts, and simply changes SKU. Otherwise the
line is split. The original line keeps the rest of its quantity (and its
shipped, invoiced and returned quantities) and, of each of tier discount,
promo discount, net, taxable and tax, `prorate(amount, quantity kept,
quantity before)` by R5. A new line is added at the end of the order's
lines, numbered one above the order's highest line number, with the
substitute SKU, the quantity moved, the same unit price and tax class, and
whatever is left of each of those amounts. Gross is unit price times
quantity on both lines. In both cases the order's total, shipping charge and
status are unchanged; the line's back-order shrinks by the quantity moved
(and disappears at zero) while any remainder stays queued as before; the
substitute is reserved for the substitute line by the usual allocation rule
(R37); and `order.substituted` is logged against the order id.

**Margin check.** Take `cost` as the R41 cost estimate of the quantity moved
of the substitute (the estimate ignores reservations, as R41 says) and
`floor = cost + apply_bps(cost, min_margin_bps)`. The substitution is
refused if the net of the part moved is below `min(gross of the part
moved, floor)`; a net exactly at that figure is accepted.

**Billing a split line exactly.** A line may be split after part of it has
been invoiced, and its invoices must still add up to its amounts to the
cent. So for every order line, R67 now reads: discount, taxable and tax on
an invoice are each `prorate(order line amount, quantity invoiced including
this invoice, line quantity)` minus the amount already invoiced on that
order line by earlier invoices. Credit exposure (R16) follows suit: a line
with nothing left to invoice (quantity not cancelled equals quantity
invoiced) has no open value; otherwise each of taxable and tax counts
`prorate(amount, quantity not cancelled, line quantity)` minus the amount
already invoiced on the line. For lines that were never split this gives
exactly today's figures. Shipping is spread by units as before.

**Afterwards it is an ordinary line.** The substitute line ships its own
SKU from where it is reserved, takes its cost of goods from that SKU's lots,
is packed by that product's weight (the order's shipping charge is not
recalculated), is invoiced under its own SKU, and is returned and restocked
as that SKU.

**Command line.** `approve-substitute SKU SUBSTITUTE` prints `substitutes
for WIDGET: WIDGET-RED GIZMO` (the product, then every approved substitute
separated by single spaces). `substitute ORDER LINE SUBSTITUTE`, where LINE
is the line number, prints `order SO-000001 line 2 WIDGET-RED x 3` (the
order id, the number of the line that carries the substitute, its SKU and
its quantity). `report substitutions` prints one line per row of the
substitution report in the form `SO-000001 2 WIDGET WIDGET-RED qty=3
net=USD 30.00 cogs=USD 12.60` (order id, line number, ordered SKU, SKU).

**Saved files.** The saved format becomes schema version 3 and round-trips
approvals and substituted lines. Files saved by the current version (schema
2) must still load: no product in them has substitutes, no line carries
one, and their orders, including lines that are already partly invoiced
(with or without discounts), are billed and counted in exposure to the cent
as before and can be substituted like any other. The existing version 1
migration must keep working too.
