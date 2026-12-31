# Workshop architecture

`workshop` is a standard-library-only Python package. All state lives in one
`Store` object; service functions take the store as their first argument and
read the date from `store.today`, which comes from an injected `Clock`.
Business rules are specified in `RULES.md`.

## Modules

| Module | Role | Rules |
| --- | --- | --- |
| `errors` | exception classes, all derived from `WorkshopError` | - |
| `serial` | dataclass <-> plain JSON data (`to_plain`, `from_plain`) | R85, R86 |
| `config` | `Clock`, `Config` (tunable settings saved with the store) | R7 |
| `money` | rounding, basis points, allocation, proration, formatting | R1-R6 |
| `catalog` | `Product`, `PriceEntry`, `Catalog` price lookup | R8-R13 |
| `customers` | `Customer`, tiers, tax exemption, credit exposure | R14-R17 |
| `pricing` | `Promo`, `PricedLine`, `price_lines` pipeline | R18-R28 |
| `tax` | `Region`, `tax_lines`, `shipping_tax` | R29-R34 |
| `inventory` | `Inventory` (lots, reservations, back-orders) and stock services | R35-R44 |
| `quotes` | `Quote`, versions, holds, conversion | R45-R50 |
| `orders` | `Order`, `Shipment`, credit holds, shipping, cancellation | R51-R60 |
| `shipping` | weight bands, free shipping, express, parcels | R61-R65 |
| `invoicing` | `Invoice`, `Payment`, `CreditNote`, loyalty credit | R66-R76 |
| `returns` | `Return`, refund calculation, restocking | R77-R82 |
| `audit` | hash-chained `AuditLog` | R83-R84 |
| `store` | `Store`, JSON save/load, schema migration | R85-R86 |
| `reports` | aged receivables, stock valuation, sales by period | R87-R89 |
| `cli` | argparse front end over a store file | R90 |

## Who calls whom

Imports only point downwards in this list; nothing imports `store` except
`cli`, so domain modules receive the store duck-typed.

```
cli        -> store, quotes, orders, invoicing, returns, inventory, reports
store      -> every record type (for load/save), audit, config
returns    -> invoicing (credit notes), inventory (restock)
invoicing  -> orders (review_holds), customers (loyalty rates), money
quotes     -> orders (create_order, compute_totals), pricing, inventory
orders     -> pricing, tax, shipping, customers (credit), inventory
pricing    -> customers (tier), money; reads store.catalog, store.inventory
customers, tax, shipping, inventory, catalog -> money / serial / errors
```

Typical flow: `quotes.create_quote` prices lines with `pricing.price_lines`
(catalog prices -> tier discount -> promos -> margin floor using
`Inventory.fifo_cost`). `quotes.convert_quote` or `orders.place_order` calls
`orders.create_order`, which taxes lines (`tax`), rates shipping
(`shipping`), runs the credit check (`customers.exceeds_credit`) and
allocates stock (`Inventory.allocate`). `orders.ship` consumes reserved stock
FIFO and records a `Shipment`; `invoicing.invoice_shipment` bills it,
prorating order amounts. `invoicing.record_payment` settles invoices, earns
loyalty and re-reviews credit holds. `returns.create_return` computes the
refund, issues a credit note through `invoicing` and restocks through
`inventory`, which then fills back-orders.

## Data model

`Store` owns:

* `config` (`Config`), `clock` (`Clock`, not persisted), `sequences`
  (name -> last number used; ids such as `SO-000001`, `INV-2024-0001`)
* `catalog`: products by SKU; price lists (code -> list of `PriceEntry`)
* `customers`: `Customer` by id, including `account_credit` and
  `loyalty_credit`
* `promos`: `Promo` by code, with usage counters
* `tax`: `Region` by code
* `inventory`: `Warehouse` by code, `Lot` list, `Reservation` list (owner is
  an order id or quote id, plus line number), `Backorder` list
* `quotes`: `Quote` -> `QuoteVersion` -> `PricedLine`
* `orders`: `Order` -> `OrderLine` (quantities ordered, shipped, cancelled,
  invoiced, returned; amounts gross, discounts, net, taxable, tax)
* `shipments`: `Shipment` -> `ShipmentLine` (quantity, cost of goods sold);
  linked to its order and, once billed, its invoice
* `invoices`: `Invoice` -> `InvoiceLine`; linked to order and shipment
* `payments`: `Payment` with allocations `[invoice number, amount]`
* `credit_notes`: `CreditNote` -> `CreditLine`; linked to an invoice
* `returns`: `Return` -> `ReturnLine`; linked to invoice and credit note
* `audit`: `AuditLog` of `AuditEvent`

Dictionaries keep insertion order, which is creation order; every listing
that could depend on anything else is sorted explicitly. Derived figures
(order total, invoice balance, back-ordered quantity, exposure) are computed
from stored fields rather than stored themselves.

## Persistence

`Store.save` writes `Store.to_dict()` as JSON (`schema_version` 2).
`Store.load` checks the version, runs the migrations in `store.MIGRATIONS`
for older files, rebuilds every record through its `from_dict` and verifies
the audit chain.
