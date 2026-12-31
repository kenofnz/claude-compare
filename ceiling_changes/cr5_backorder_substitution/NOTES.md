# Notes for maintainers: back-order substitution

## (a) Modules changed in the reference and why

| Module | Change |
| --- | --- |
| `catalog` | `Product.substitutes`; `approve_substitute` |
| `orders` | `OrderLine.ordered_sku` and the amounts already invoiced per line; `substitute_backorder` (checks, quantity moved, margin check, in-place change or split by R5, reservation) |
| `inventory` | `reduce_backorder` for one order line |
| `invoicing` | R67 restated: cumulative proration minus what the line has already been invoiced; keeps the per-line invoiced amounts up to date |
| `customers` | R16 restated the same way, with no open value on a line that has nothing left to invoice |
| `reports` | new `substitution_report` |
| `store` | `SCHEMA_VERSION` 3; the 2 -> 3 migration derives the invoiced amounts of existing lines by proration |
| `cli` | `approve-substitute`, `substitute`, `report substitutions` |
| `docs/RULES.md` | R16, R67, R84-R86, R90 amended in place; new R91-R93 |

`returns`, `pricing`, `tax`, `shipping`, `quotes` are unchanged in code but
exercised by the new tests (restocking the substitute, margin floor, tax
split, parcels by actual weight, converted quotes).

A naive implementation typically goes wrong in one of these places, each
of which has a test: recomputing "invoiced so far" from the new line
amounts after a split (one cent off, so invoices no longer add up to the
order); leaving a phantom cent of exposure on a closed, split line;
creating a zero-quantity line when the whole line moves; re-pricing or
re-taxing the substitute; re-rating shipping; estimating the substitute's
cost from free stock only instead of R41; limiting the quantity by one
warehouse instead of all active ones; forgetting inactive warehouses and
reservations; losing the remainder of the back-order.

## (b) Tests

Old tests amended (2 methods, 2 assertions): `test_store.RoundTripTests.
test_r85_file_format` (`SCHEMA_VERSION` 3) and `test_store.SchemaTests.
test_r86_version_1_is_migrated` (migrated version is 3).

New tests (64 methods: `test_substitution.py` and
`test_substitution_scenarios.py`; the eight methods of
`SubstitutionScenarios` are the end-to-end scenarios). Paragraph names
refer to BRIEF.md.

| Test | Determined by |
| --- | --- |
| `test_r91_approval_returns_the_substitutes_in_order` | Entry points: `approve_substitute` "returns a list of the SKUs now approved as substitutes for sku, in the order they were approved" |
| `test_r91_both_products_must_exist_and_differ` | Approving: "Both SKUs must exist (NotFoundError), be different ... (ValidationError)" |
| `test_r91_substitute_must_share_the_tax_class` | Approving: "have the same tax class (ValidationError)" |
| `test_r91_a_substitute_is_approved_once` | Approving: "approved for a product only once (DuplicateError)" |
| `test_r91_approval_works_in_one_direction_only` | Approving: "one-directional"; Substituting: approval check |
| `test_r84_r91_approval_event_and_failed_approvals_change_nothing` | Approving: "substitute.approved is logged against sku"; RULES convention on errors |
| `test_r92_back_ordered_quantity_moves_to_a_new_line` | Entry points (`substitute_backorder` returns the line object); Substituting: split paragraph, "order's total, shipping charge and status are unchanged" |
| `test_r92_stock_moves_with_the_line` | Substituting: "back-order shrinks by the quantity moved (and disappears at zero)", "reserved for the substitute line by the usual allocation rule (R37)" |
| `test_r92_amounts_are_split_by_proration` | Substituting: "prorate(amount, quantity kept, quantity before) by R5 ... whatever is left of each of those amounts" |
| `test_r92_split_the_other_way_round` | same sentence |
| `test_r92_tier_discount_and_price_follow_the_original_line` | Substituting: "the same unit price"; split of tier discount; shipping charge unchanged |
| `test_r92_new_line_takes_the_next_number_and_other_lines_stay` | Substituting: "added at the end of the order's lines, numbered one above the order's highest line number"; Afterwards: ordinary line (R56, R57) |
| `test_r92_substitute_stock_limits_the_quantity_moved` | Substituting: "the smaller of the line's back-ordered quantity and the substitute's available stock"; "any remainder stays queued" |
| `test_r92_whole_line_changes_sku_in_place` | Substituting: "If the quantity moved is the whole line, the line stays where it is ... and simply changes SKU" |
| `test_r92_whole_line_on_back_order_but_only_part_available` | Substituting: quantity moved, then split |
| `test_r37_r92_substitute_is_allocated_across_warehouses` | Substituting: "reserved ... by the usual allocation rule (R37)" |
| `test_r37_r92_one_warehouse_with_everything_supplies_it` | same; R37 |
| `test_r36_r92_only_free_stock_in_active_warehouses_counts` | Substituting: "available stock summed over the active warehouses"; R36; InsufficientStockError |
| `test_r92_a_line_can_be_substituted_twice` | Substituting (a remainder is an ordinary back-order); Margin check (net equal to gross passes) |
| `test_r39_r92_what_stays_on_back_order_still_fills` | Substituting: "any remainder stays queued as before"; R39 |
| `test_r84_r92_event` | Substituting: "order.substituted is logged against the order id" |
| `test_r92_substitute_must_be_approved_for_the_line` | Substituting: approval check (ValidationError); "a failure changes nothing" |
| `test_r92_line_needs_a_back_order` | Substituting: "the line has a back-ordered quantity (ValidationError)" |
| `test_r92_no_free_substitute_stock` | Substituting: InsufficientStockError |
| `test_r92_unknown_order_or_line` | Substituting: NotFoundError for order and line |
| `test_r92_only_confirmed_or_partially_shipped_orders` | Substituting: "checked in this order ... confirmed or partially shipped (InvalidStateError)" |
| `test_r92_partially_shipped_order_can_be_substituted` | Substituting: allowed states; original line keeps its shipped quantity |
| `test_r27_r92_margin_floor_refuses_a_costly_substitute` | Margin check paragraph; R27 |
| `test_r27_r92_margin_floor_uses_the_substitute_lot_cost` | Margin check: "R41 cost estimate of the quantity moved of the substitute" |
| `test_r27_r92_a_net_exactly_at_the_floor_is_allowed` | Margin check: "a net exactly at that figure is accepted"; R3 rounding of the floor |
| `test_r41_r92_cost_estimate_ignores_reservations` | Margin check: "(the estimate ignores reservations, as R41 says)" |
| `test_r40_r58_both_lines_ship_with_their_own_cost` | Afterwards: "ships its own SKU ... takes its cost of goods from that SKU's lots"; R40, R58 |
| `test_r61_r65_charge_is_kept_but_parcels_use_what_is_shipped` | Afterwards: "packed by that product's weight (the order's shipping charge is not recalculated)" |
| `test_r59_cancelling_releases_the_substitute_stock` | R59 applied to both lines |
| `test_r67_invoices_before_and_after_a_split_add_up_exactly` | Billing: the restated R67 |
| `test_r16_exposure_is_unchanged_by_substitution_and_invoicing` | Billing: the restated R16; "order's total ... unchanged" |
| `test_r67_split_before_any_invoice` | Billing + Substituting (split amounts), R5 |
| `test_r16_r59_exposure_after_closing_a_split_order` | Billing: "a line with nothing left to invoice ... has no open value"; R59, R68 |
| `test_r74_loyalty_is_earned_on_both_lines` | Afterwards: ordinary line; R74 |
| `test_r79_r82_return_of_a_substitute_restocks_the_substitute` | Afterwards: "returned and restocked as that SKU"; R79, R80, R82 |
| `test_r93_no_substitutions_no_rows` | Entry points: report rows only for lines that carry a substitute |
| `test_r93_row_follows_the_line_through_shipping` | Entry points: report keys, `cogs` "of that line's shipments so far" |
| `test_r93_rows_by_order_then_line_including_lines_replaced_in_place` | Entry points: "sorted by order id then line number"; whole-line case |
| `test_r85_substitutions_survive_a_round_trip` | Saved files: "round-trips approvals and substituted lines" |
| `test_r85_loaded_store_carries_on_like_the_original` | Saved files; R85; Billing |
| `test_r85_saving_twice_is_byte_identical` | Saved files: "schema version 3" |
| `test_r86_version_2_file_loads_as_version_3` | Saved files: "Files saved by the current version (schema 2) must still load" |
| `test_r86_migrated_products_have_no_substitutes` | Saved files: "no product in them has substitutes" |
| `test_r67_r86_partly_invoiced_migrated_order_bills_the_rest_as_before` | Saved files: "lines that are already partly invoiced ... are billed and counted in exposure to the cent as before" |
| `test_r67_r86_discounted_migrated_line_bills_the_rest_as_before` | same sentence ("with or without discounts") |
| `test_r86_r92_substitution_on_a_partly_invoiced_migrated_line` | Saved files: "and can be substituted like any other"; Substituting; Billing |
| `test_r86_r92_substitution_on_a_migrated_back_order` | Saved files + Substituting |
| `test_invoice_then_substitute_then_pay_and_return` | scenario: R19, R24, R67, R68, R74, R75, R79, R80, R82, R88, R89 + Substituting, Billing, report |
| `test_margin_floor_decides_which_substitute_is_acceptable` | scenario: R19, R27, R41, R40, R52, R89 + Margin check, Substituting, report |
| `test_two_orders_compete_for_the_substitute` | scenario: R37-R39, R59, R67 + Substituting (split, then whole remaining line), report incl. a cancelled order |
| `test_converted_quote_in_a_document_rounding_region` | scenario: R31, R50, R67, R68 + Substituting (locked price, document tax split) |
| `test_express_order_in_a_tax_inclusive_region` | scenario: R32, R34, R64, R16, R67, R68 + Substituting, Billing |
| `test_substitution_leaves_exposure_and_credit_holds_alone` | scenario: R16, R17, R53, R54, R71 + Substituting |
| `test_substitute_from_two_warehouses_then_returns` | scenario: R37, R58, R60, R67, R68, R79-R82 + Substituting (whole line), report |
| `test_save_and_load_after_a_split` | scenario: R85, R67, R16, R80 + Saved files, Billing |
| `test_r90_approve_substitute_command` | Command line: `approve-substitute SKU SUBSTITUTE` and its output form |
| `test_r90_substitute_ship_and_report` | Command line: `substitute ORDER LINE SUBSTITUTE` output, `report substitutions` line form |
| `test_r90_whole_line_substitution_keeps_the_line_number` | Command line: "the number of the line that carries the substitute" |
| `test_r90_substitution_errors_leave_the_file_unchanged` | R90 only: `error: ` prefix, exit status 2, file unchanged, for well-formed arguments that break a business rule |

The fixture `tests/fixtures/store_v2.json` of this change request was
written by the unmodified application and differs from the one used by the
other change requests: it adds a discounted, partly invoiced order with a
back-order (SO-000005), described in the docstring of `Version2FileTests`.

## (c) Sentences added to BRIEF.md to remove ambiguity

* The three "New entry points" sentences; in particular that
  `substitute_backorder` returns "the very line object held in the order's
  lines" (tests use `assertIs`).
* "The following are checked in this order": several conditions can fail at
  once (a held order has no back-order either), so the error raised would
  otherwise be open.
* "If the quantity moved is the whole line ... simply changes SKU".
* "added at the end of the order's lines, numbered one above the order's
  highest line number".
* "(and disappears at zero)" for the back-order.
* "a net exactly at that figure is accepted" and "the estimate ignores
  reservations, as R41 says".
* The restated R67 and R16, including "a line with nothing left to invoice
  ... has no open value" (otherwise a closed, split line can keep one cent
  of exposure for ever).
* "the order's shipping charge is not recalculated".
* The exact output forms of the three commands. CLI tests assert only
  those pinned forms and, for errors, what R90 fixes.

## Verification summary

See the hand-off report for the numbers. No mutant survived the final run.
