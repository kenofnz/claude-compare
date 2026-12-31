# Notes for maintainers: selling in packs

## (a) Modules changed in the reference and why

| Module | Change |
| --- | --- |
| `catalog` | `Product.pack_size` and its validation; `PriceEntry.unit`; `check_quantity` and `unit_price` take a unit; pack price search (own SKU, customer list then retail, else derived from the single price for the line's singles) |
| `pricing` | items may carry a unit; `PricedLine` remembers unit and pack size; margin floor costs the line's singles |
| `inventory` | `allocate` takes the pack size as a multiple and drains warehouses in whole packs; `Backorder` remembers the multiple so fills stay whole |
| `orders` | `OrderLine` carries unit and pack size; weight and volume in singles; allocation and back-order in singles; `ship` converts packs to singles for the reservation check, FIFO consumption and parcel planning; `ship_available` converts reserved singles back to packs; `Shipment.singles` |
| `quotes` | holds reserve singles in whole packs |
| `customers` | shipping part of the open order value prorated by singles (R16) |
| `invoicing` | `InvoiceLine.pack_size`; shipping prorated by singles (R68); `Invoice.units` in singles |
| `returns` | faulty shipping refund by singles (R81); restock in singles at cost per single (R82) |
| `reports` | new `sales_by_product` |
| `store` | `SCHEMA_VERSION` 3 and the 2 -> 3 migration |
| `cli` | `--pack-size`, `--unit`, `SKU:pack=QTY` items, singles in the `ship` line, `report products` |
| `docs/RULES.md` | conventions; R8-R10, R12, R13, R16, R18, R27, R37-R40, R49, R56, R60, R61, R65, R68, R81, R82, R85, R86, R90 amended in place; new R91 |

`tax` and `shipping` are unchanged in code. A naive implementation
typically goes wrong where a line quantity silently stands in for a number
of pieces: shipping proration on invoices, exposure and faulty refunds;
the margin floor; chargeable weight; parcel planning; restock cost; and
allocation that leaves a pack split across warehouses where it can never
ship. Each has a test with a mixed pack-and-single order.

## (b) Tests

Old tests amended (2 methods, 2 assertions): `test_store.RoundTripTests.
test_r85_file_format` (`SCHEMA_VERSION` 3) and `test_store.SchemaTests.
test_r86_version_1_is_migrated` (migrated version is 3), both because of
"Saved files". `tests/support.py` gained the helper `add_pack_products`
(used by new tests only).

New tests (81 methods: `test_packs.py` and `test_pack_scenarios.py`; the
nine methods of `PackScenarios` are the end-to-end scenarios). "Products",
"Ordering", "Which price", "Stock", "Money", "Reports", "CLI", "Saved
files" name the paragraphs of BRIEF.md.

| Test | Determined by |
| --- | --- |
| `test_r8_pack_size_must_be_at_least_two` | Products: "A pack size must be an integer of at least 2 ... otherwise adding the product raises ValidationError"; default None |
| `test_r8_pack_size_must_be_a_multiple_of_the_quantity_step` | Products: "and a multiple of the product's quantity step" |
| `test_r9_pack_items_need_a_product_sold_in_packs` | Ordering: "a pack line for a product without a pack size raises ValidationError"; RULES convention (nothing created) |
| `test_r9_unit_must_be_each_or_pack` | Ordering: "the unit being exactly each or pack ... A wrong unit ... raises ValidationError" |
| `test_r9_pack_quantity_must_be_a_positive_integer` | Ordering: "any positive whole number of packs"; R9 (active product), R8 (unknown SKU) |
| `test_r9_quantity_step_applies_to_singles_only` | Ordering: "the quantity step applies to single lines only" |
| `test_r10_pack_price_entries_are_validated` | Products: "may only be added for a product that has a pack size (ValidationError, also for any other unit value)"; R10 |
| `test_r12_pack_without_pack_price_uses_the_single_price_break` | Which price: "the pack costs the single price times the pack size, where the single price is the one the existing search gives for the line's total number of singles" |
| `test_r12_pack_prices_break_on_the_number_of_packs` | Which price: "choosing among effective pack entries by the number of packs under the usual break and tie rules" |
| `test_r12_single_lines_never_use_pack_prices` | Which price: "A single line is priced exactly as today and never looks at pack entries" |
| `test_r18_pack_and_single_lines_do_not_pool` | Ordering: "separate lines and never pool"; R18 |
| `test_r13_retail_pack_price_beats_a_customer_single_price` | Which price: order of the search (customer pack entry, retail pack entry, then derived) |
| `test_r13_customer_pack_price_wins_over_retail_pack_price` | Which price: "first hit wins ... in the customer's price list, then ... the retail list" |
| `test_r13_derived_pack_price_follows_the_single_price_fallback` | Which price: derived price uses R13 (customer list hit wins over a retail break) |
| `test_r13_pack_prices_are_not_inherited_from_the_parent` | Which price: "Pack entries are never inherited from a parent product"; "including the parent fallback" for the single price |
| `test_r11_r12_pack_prices_are_date_effective` | Which price: "effective pack entries ... usual break and tie rules (R11, R12)" |
| `test_r13_no_price_for_a_pack` | Which price + R13 (PriceNotFoundError) |
| `test_r19_r24_tier_and_promo_work_on_the_pack_line` | Ordering: "tier discount, promotions ... work on the line as they do today"; R19, R24 |
| `test_r27_margin_floor_uses_the_cost_of_every_single_in_the_pack` | Stock: "The margin floor uses the cost estimate of all the singles on the line"; R27 |
| `test_r41_pack_cost_estimate_walks_lots_then_standard_cost` | same sentence; R41 |
| `test_r36_pack_order_reserves_singles` | Stock: "A pack line reserves and back-orders its singles" |
| `test_r37_first_warehouse_with_the_whole_quantity_supplies_it` | Stock: "if one warehouse can cover the whole line it does, as today"; R37 |
| `test_r37_split_across_warehouses_in_whole_packs` | Stock: "otherwise each warehouse in the usual order contributes the largest whole number of packs it has available" |
| `test_r38_loose_singles_do_not_make_a_pack` | same sentence; "and the rest is back-ordered"; R37 for the single line |
| `test_r38_shortfall_is_back_ordered_in_singles` | Stock: "reserves and back-orders its singles" |
| `test_r39_back_orders_fill_in_whole_packs` | Stock: "The same holds when back-orders are filled"; R39, R37 |
| `test_r55_pack_and_single_lines_share_the_stock_in_line_order` | R55 + Stock paragraph |
| `test_r49_quote_holds_whole_packs_only` | Stock: "and for quote holds (which still back-order nothing)"; R49 |
| `test_r56_shipped_quantities_count_packs` | Ordering: "every quantity we record ... counts packs"; Stock: shipping sentence |
| `test_r56_a_warehouse_ships_only_the_packs_reserved_there` | Stock: "needs that many packs' singles reserved in that warehouse (InsufficientStockError otherwise, with nothing changed)" |
| `test_r58_ship_available_sends_packs_from_each_warehouse` | R58 + Stock paragraph |
| `test_r58_ship_available_sends_a_single_reserved_pack` | R58 + Stock paragraph |
| `test_r40_cost_of_goods_is_fifo_over_the_singles` | Stock: "cost of goods is FIFO over the singles actually taken"; R40 |
| `test_r65_a_pack_is_never_split_between_parcels` | Stock: "a pack is one indivisible unit weighing pack size times the product's weight"; R65 |
| `test_r65_parcels_mix_packs_and_singles_in_line_order` | same; R65 |
| `test_r65_a_pack_heavier_than_the_parcel_limit_cannot_ship` | Stock: "a pack heavier than the parcel limit raises ShippingError" |
| `test_r61_r62_shipping_charge_weighs_every_single` | Stock: "Shipping weight and volume count every single"; R61, R62 |
| `test_r61_volumetric_weight_counts_every_single` | same; R61 |
| `test_r59_closing_cancels_the_unshipped_packs` | Ordering (quantities count packs); R59 |
| `test_r67_invoice_line_counts_packs` | Ordering: "gross is still unit price times quantity ... per-line proration work on the line as they do today"; R67 |
| `test_r67_discount_is_prorated_by_packs` | same; R67 |
| `test_r67_r68_three_partial_invoices_add_up` | R67, R68, R5; Which price (60 singles -> 85) |
| `test_r68_shipping_is_prorated_by_singles` | Money: "shipping and shipping tax on invoices (R68)" by singles |
| `test_r16_exposure_moves_to_invoices_cent_for_cent` | Money: "the shipping part of an order's open value in credit exposure (R16)" |
| `test_r16_shipping_exposure_of_a_closed_order_counts_singles` | same; R16, R59, R68 |
| `test_r78_returned_quantities_count_packs` | Ordering (returns count packs); R78, R79, R80 |
| `test_r82_a_returned_pack_is_restocked_as_singles` | Money: "comes back as its singles, in one new lot, at a unit cost of the shipment line's cost of goods divided (rounded half up) by the singles on that shipment line"; R82, R88, R89 |
| `test_r80_r82_damaged_packs_are_not_restocked` | R80, R82 |
| `test_r81_faulty_shipping_refund_is_prorated_by_singles` | Money: "the shipping refund on faulty returns (R81)" by singles |
| `test_r81_returning_every_pack_refunds_all_shipping` | same; R5 |
| `test_r45_quote_prices_pack_lines` | Ordering (quotes take unit items); Which price; R45, R61 |
| `test_r50_conversion_keeps_the_quoted_pack_price` | R50 + Which price (derived price follows R12 ties) |
| `test_r48_r49_revision_replaces_the_pack_holds` | R48, R49 + Stock (whole packs) |
| `test_r91_no_invoices_no_rows` | Reports: "one for each SKU that appears on an invoice" |
| `test_r91_units_are_singles_and_rows_are_sorted` | Reports: definition of units and merchandise, "sorted by SKU" |
| `test_r91_returns_reduce_units_and_merchandise` | Reports: "minus the singles of the quantities on credit-note lines" |
| `test_r91_credit_note_without_quantity_reduces_merchandise_only` | Reports: same definition with a zero quantity |
| `test_r85_pack_data_survives_a_round_trip` | Saved files: "round-trips everything above"; R85 |
| `test_r85_loaded_store_carries_on_like_the_original` | Saved files; R85 |
| `test_r85_saving_twice_is_byte_identical` | Saved files: "schema version 3"; R85 |
| `test_r86_version_2_file_loads_as_version_3` | Saved files: "Files saved by the current version (schema 2) must still load" |
| `test_r86_migrated_products_are_sold_in_singles_only` | Saved files: "none of their products has a pack size, all their prices are single prices" |
| `test_r86_migrated_order_ships_invoices_and_returns_as_before` | Saved files: "must carry on to the cent as before"; R67, R68, R81 |
| `test_r39_r86_migrated_back_order_still_fills` | Saved files: back-orders carry on; R39 |
| `test_r86_r91_product_report_on_migrated_invoices` | Saved files + Reports |
| `test_r85_r86_packs_can_be_added_to_a_migrated_store` | Saved files + Products + Stock |
| `test_mixed_units_two_warehouses_express_promo_and_loyalty` | scenario: R12, R19, R24, R26, R37, R58, R60, R64, R67, R68, R74 + Which price, Stock, Money, Reports |
| `test_pack_back_order_filled_in_whole_packs_with_fifo_cost` | scenario: R37-R40, R67, R68, R88, R89 + Stock, Money |
| `test_quoted_packs_held_converted_returned_and_restocked` | scenario: R45, R49, R50, R27, R74, R75, R79, R80, R82, R88, R89 + Which price, Stock, Money, Reports |
| `test_faulty_returns_on_a_mixed_invoice_refund_shipping_by_singles` | scenario: R68, R71, R73, R79, R81, R16, R89 + Money, Reports |
| `test_margin_floor_on_a_pack_in_a_document_rounding_region` | scenario: R22, R26, R27, R31, R63, R67, R68, R74 + Stock (floor), Money |
| `test_closed_pack_order_exposure_decides_a_credit_hold` | scenario: R16, R17, R53, R54, R59, R68, R71 + Money |
| `test_inclusive_region_express_packs_parcels_and_damaged_return` | scenario: R12, R32, R34, R62, R64, R65, R67, R68, R79, R80, R82 + Which price, Stock, Money, Reports |
| `test_back_orders_of_pack_and_single_orders_compete_for_receipts` | scenario: R37-R39, R58, R67, R68, R74 + Stock |
| `test_save_and_load_between_pack_shipments` | scenario: R85, R39, R40, R58, R67, R82 + Saved files, Stock, Money |
| `test_r90_master_data_options` | CLI: "add-product accepts --pack-size N; set-price accepts --unit pack" |
| `test_r90_order_ship_return_and_reports_with_packs` | CLI: item syntax, "the unit count that ship prints is in singles", report products line format |
| `test_r90_partial_shipment_of_packs` | CLI + Ordering (ship quantities count packs) |
| `test_r90_quote_with_packs` | CLI item syntax for quote; Stock (holds in whole packs); R63 |
| `test_r90_explicit_each_unit` | CLI: "SKU:each=QTY is accepted too" |
| `test_r90_pack_errors_leave_the_file_unchanged` | R90 error handling + validation sentences |

## (c) Sentences added to BRIEF.md to remove ambiguity

* "(`InsufficientStockError` otherwise, with nothing changed, as in R56)":
  a test checks that a refused pack shipment does not consume a shipment
  number.
* "Pack entries are never inherited from a parent product", while the
  derived price does use the parent fallback: without this the R13 chain
  could be read either way for variants with a different pack size.
* The order of the pack price search (customer pack entry, retail pack
  entry, then derived): a customer list with only single prices would
  otherwise be ambiguous against a retail pack price.
* "the single price is the one the existing search gives for the line's
  total number of singles": fixes which quantity break a derived pack
  price uses.
* "Line amounts are still spread by the line's own quantity": only the
  shipping components move to singles.
* "in one new lot" and the restock unit cost formula.
* The exact definition of `units` and `merchandise` in the product report,
  including credit notes that carry no quantity.
* "`SKU:each=QTY` is accepted too" and the output line of `report
  products`.

## Verification summary

See the hand-off report for the numbers. The surviving mutants are all
unused defaults (dataclass defaults for `pack_size`, `multiple`, `singles`,
the default of `add_backorder(multiple=1)`) or the `units` value inside the
audit data of `order.shipped`, which neither RULES.md nor the brief fixes.
