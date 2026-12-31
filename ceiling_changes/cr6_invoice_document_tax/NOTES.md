# Notes for maintainers: tax per invoice in document-rounding regions

## (a) Modules changed in the reference and why

| Module | Change |
| --- | --- |
| `tax` | `document_tax_due`: tax due on, or contained in, a cumulative class base |
| `orders` | each order records, when created, whether it was exempt, whether it is taxed by document, whether prices include tax and its class rates; each line records the tax already invoiced |
| `invoicing` | after the usual proration, lines of document-taxed orders are re-taxed per class on the cumulative base, less the tax already invoiced, and shared out by R4 |
| `customers` | the tax part of open order value follows the same cumulative rule (R16) |
| `reports` | new `tax_report` |
| `store` | `SCHEMA_VERSION` 3; the 2 -> 3 migration derives each order's tax status from the customer and region records in the file and the tax already invoiced per line |
| `cli` | `report tax` |
| `docs/RULES.md` | R16, R67, R85, R86, R90 amended in place; new R91-R94 |

`returns`, `pricing`, `shipping`, `quotes`, `inventory` are unchanged in
code but exercised by the new tests.

A naive implementation typically goes wrong in one of these places, each
of which has a test: taxing each invoice on its own base instead of the
cumulative one (the invoices then drift from the order total); subtracting
a recomputed "due so far" instead of the tax actually invoiced (breaks
orders partly invoiced before the change); sharing the class tax by order
line tax instead of by the invoice lines' amounts; leaving credit exposure
on per-line tax (one cent off after a partial invoice, enough to flip a
credit hold); re-evaluating the exemption at invoice time; changing the
amount payable per line where prices include tax; touching line-rounding
regions, exempt orders, shipping tax or returns.

Several new tests pass on the unmodified application on purpose: they pin
behaviour that must not change (line-rounding regions, exempt orders,
amounts payable, exposure equal to the order total) and fail on a partial
implementation rather than on the old one.

## (b) Tests

Old tests amended (2 methods, 2 assertions): `test_store.RoundTripTests.
test_r85_file_format` (`SCHEMA_VERSION` 3) and `test_store.SchemaTests.
test_r86_version_1_is_migrated` (migrated version is 3). No existing test
invoiced a document-rounding order in a way that the new rule changes.

New tests (57 methods: `test_document_tax.py` and
`test_document_tax_scenarios.py`; the eight methods of
`DocumentTaxScenarios` are the end-to-end scenarios). Paragraph names refer
to BRIEF.md; "Invoices (excl.)" and "Invoices (incl.)" are the two invoice
paragraphs.

| Test | Determined by |
| --- | --- |
| `test_r31_r91_single_invoice_for_everything_matches_the_order` | Invoices (excl.): "once every unit of an order is invoiced, its invoices carry exactly the order's tax per class"; R31, R4 (same weights as the order) |
| `test_r91_tax_is_taken_on_the_invoice_then_shared_between_its_lines` | Invoices (excl.): B, `apply_bps(B, rate)`, minus tax already invoiced, "shared out ... by R4, weighted by their taxable amounts" |
| `test_r91_cumulative_base_reconciles_unit_by_unit` | Invoices (excl.): cumulative B and "minus the tax already invoiced"; What does not change (shipping tax by units) |
| `test_r91_invoiced_tax_is_always_the_rate_on_what_has_been_invoiced` | Invoices (excl.): "The tax due to date is apply_bps(B, the class's rate)" |
| `test_r91_tier_discounted_lines` | Invoices (excl.): "one line's invoices may differ by a cent from that order line's own tax"; R19 |
| `test_r4_r91_equal_weights_give_the_odd_cent_to_the_first_line` | Invoices (excl.): "by R4 ... in the order of the invoice's lines"; R4 ties |
| `test_r91_each_tax_class_is_worked_out_on_its_own` | Invoices (excl.): "per tax class" |
| `test_r91_a_class_without_lines_on_the_invoice_is_left_alone` | Invoices (excl.): "A class with no line on the invoice gets nothing on it" |
| `test_r67_r68_everything_but_line_tax_is_prorated_as_before` | Invoices (excl.): "gross, discount and taxable amounts as today"; Which orders: "The order itself ... is computed as today" |
| `test_r30_line_rounding_regions_are_unchanged` | Which orders: "Orders in line-rounding regions ... are invoiced exactly as today" |
| `test_r32_r92_single_invoice_for_everything_matches_the_order` | Invoices (incl.): tax contained in B; R32 |
| `test_r92_contained_tax_is_taken_on_the_cumulative_amount_payable` | Invoices (incl.): B from amounts payable, `B - round_half_up(B * 10000, 10000 + rate)`, shares by amounts payable, "taxable becomes its amount payable minus its share" |
| `test_r92_amount_payable_per_line_is_what_it_was` | Invoices (incl.): "A line's amount payable ... does not change" |
| `test_r32_inclusive_line_rounding_regions_are_unchanged` | Which orders: line-rounding regions as today |
| `test_r33_r93_exempt_orders_carry_no_tax_on_any_invoice` | Which orders: "exempt orders are invoiced exactly as today"; R33 |
| `test_r52_r93_exemption_is_that_of_the_order_date` | Which orders: "decided once, when the order is created ... also those issued after an exemption has expired"; Tax report |
| `test_r33_r93_exempt_order_in_an_inclusive_region` | Which orders: exempt orders as today; R33, R67 |
| `test_r16_exposure_moves_to_invoices_cent_for_cent` | Credit exposure paragraph |
| `test_r16_exposure_in_an_inclusive_region` | Credit exposure: "so is the whole formula where prices include tax" |
| `test_r16_r59_closed_order_counts_what_was_shipped_but_not_invoiced` | Credit exposure: B over "quantity not cancelled"; Invoices (excl.); R59, R68 |
| `test_r16_r59_cancelled_and_held_orders` | Credit exposure + R16 (held orders), R59 |
| `test_r17_r53_credit_check_uses_the_document_figures` | Credit exposure + R17, R53 |
| `test_r79_refund_follows_the_tax_on_the_invoice_line` | What does not change: "returns still prorate the invoice line's own taxable and tax (R79)" |
| `test_r79_partial_returns_refund_the_line_tax_exactly` | same; R5 |
| `test_r81_faulty_return_refunds_prorated_shipping_tax` | What does not change: shipping tax by units; R81 |
| `test_r94_no_invoices_no_rows` | Entry point; Tax report (invoices and credit notes only) |
| `test_r94_rows_by_period_and_class_with_shipping_in_its_class` | Entry point (keys, order); Tax report: "shipping and shipping tax go to the shipping class of the customer's region"; "equals the tax of the sales report" |
| `test_r94_zero_rated_goods_have_a_row` | Entry point: only rows with both figures zero are left out |
| `test_r94_credit_notes_count_in_their_own_month` | Tax report: "Credit notes subtract in the month of the credit note" |
| `test_r94_fees_do_not_reduce_the_credited_base` | Tax report: "restocking fees are ignored" |
| `test_r94_cells_that_net_to_nothing_are_left_out` | Entry point: "leaving out rows whose taxable and tax are both zero" |
| `test_r94_shipping_goes_to_the_shipping_class_of_the_region` | Tax report: shipping class of the region; R29, R34 |
| `test_r94_free_shipping_adds_no_row` | Entry point: zero rows left out; R63 |
| `test_r94_all_regions_are_reported_together` | Tax report: "All regions are reported together" |
| `test_r85_round_trip_between_invoices` | Saved files: "round-trips everything needed for the above" |
| `test_r85_exemption_of_the_order_date_survives_a_round_trip` | Saved files: "including whether an order was exempt on its order date" |
| `test_r85_saving_twice_is_byte_identical` | Saved files: "schema version 3"; R85 |
| `test_r86_version_2_file_loads_as_version_3` | Saved files: "Files saved by the current version (schema 2) must still load" |
| `test_r86_r91_next_invoice_makes_up_for_the_old_proration` | Saved files: "its next invoices follow the new rule, and because that rule subtracts the tax actually invoiced so far, the order's invoices still add up to the order total" |
| `test_r86_r93_migrated_exempt_order_stays_exempt_after_the_expiry` | Saved files: "using R15 on the customer's record in the file and the order's placed_on date" |
| `test_r86_r93_exemption_that_had_expired_before_the_order_does_not_count` | same sentence |
| `test_r86_r93_migrated_order_exempt_without_expiry` | same sentence; R15 |
| `test_r86_r92_migrated_inclusive_order` | Saved files + Invoices (incl.) |
| `test_r86_migrated_order_in_a_line_rounding_region` | Saved files + Which orders |
| `test_r86_r94_tax_report_on_migrated_invoices` | Tax report over invoices already in the file |
| `test_r85_r86_migrated_store_round_trips` | Saved files; R85; Invoices (excl.) |
| `test_four_invoices_payment_return_and_reports` | scenario: R31, R67, R68, R71, R79, R80, R89, R16 + Invoices (excl.), Tax report |
| `test_inclusive_region_two_invoices_and_a_faulty_return` | scenario: R32, R34, R67, R68, R79, R81, R16 + Invoices (incl.), Tax report |
| `test_quoted_gold_order_with_promo` | scenario: R19, R24, R26, R31, R50, R67, R74 + Invoices (excl.) |
| `test_closed_order_bills_what_was_shipped` | scenario: R16, R57, R59, R67, R68, R87 + Invoices (excl.), Credit exposure, Tax report |
| `test_three_tax_classes_from_two_warehouses` | scenario: R29, R31, R37, R58, R67, R68 + Invoices (excl.), Tax report |
| `test_exemption_expiring_between_order_and_invoices` | scenario: R15, R33, R52, R67, R16 + Which orders, Tax report |
| `test_silver_customer_pays_and_returns_across_months` | scenario: R19, R67, R74, R75, R79, R81, R89 + Invoices (excl.), Tax report |
| `test_save_and_load_between_document_invoices` | scenario: R85, R67, R16, R79 + Saved files, Invoices (excl.), Tax report |
| `test_r90_partial_shipments_are_invoiced_with_document_tax` | Invoices (excl.) through the existing `ship` command (output form unchanged, R90) |
| `test_r90_tax_report` | Command line: `report tax` line form; Tax report |
| `test_r90_tax_report_does_not_save` | Command line: "like the other reports does not save"; R90 |

The fixture `tests/fixtures/store_v2.json` of this change request was
written by the unmodified application and is specific to it: six orders,
each with one invoice issued under the old proration, in a document region
(taxed, exempt with a later expiry, exemption already expired, exempt
without expiry), an inclusive document region and a line region. Its
content is listed in the docstring of `Version2FileTests`.

## (c) Sentences added to BRIEF.md to remove ambiguity

* "meaning the tax those invoices actually carry on their lines, not a
  recomputation": decides the outcome for orders partly invoiced before
  the change.
* "in the order of the invoice's lines" for the R4 split.
* "A class with no line on the invoice gets nothing on it."
* "The order itself ... is computed as today in every region."
* "also those issued after an exemption has expired" and, for old files,
  "using R15 on the customer's record in the file and the order's
  `placed_on` date".
* "so is the whole formula where prices include tax, because amounts
  payable per line are unchanged there".
* "restocking fees are ignored" and "leaving out rows whose taxable and tax
  are both zero" for the report.
* The exact output form of `report tax`. CLI tests assert only that pinned
  form and existing R90 behaviour.

## Verification summary

See the hand-off report for the numbers. Surviving mutants: the dataclass
defaults of the three per-order tax flags, which are never used because
order creation and the migration always set them.
