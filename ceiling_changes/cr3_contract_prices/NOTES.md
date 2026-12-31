# Notes for maintainers: customer contract prices

## (a) Modules changed in the reference and why

| Module | Change |
| --- | --- |
| `pricing` | `Contract` record; `add_contract`, `contract_usage`; candidate search (own SKU then parent, cap including earlier lines of the document); contract lines skip the list price, the tier discount and promo eligibility; `PricedLine.contract_id` |
| `orders` | `OrderLine.contract_id`; `create_order` consumes (so conversion consumes unchecked); `cancel` gives back the cancelled quantities |
| `invoicing` | `InvoiceLine.contract_id`; loyalty base (R74) and credited amount count non-contract lines only |
| `returns` | per-line fee rate, `contract_restocking_fee_bps` for contract lines |
| `config` | new setting `contract_restocking_fee_bps` |
| `store` | `SCHEMA_VERSION` 3, new `contracts` section, 2 -> 3 migration (adds the section and the setting) |
| `reports` | new `contract_report` |
| `cli` | `add-contract`, `report contracts` |
| `docs/RULES.md` | R13, R19, R50, R53, R59, R74, R80, R84-R86, R90 amended in place; new R91-R96 |

`quotes`, `tax`, `shipping`, `inventory`, `customers` are untouched in code;
quotes carry contract lines because their versions hold priced lines.

A naive implementation typically goes wrong in one of these places, each
of which has a test: leaving contract lines in the promo base, minimum or
cap; consuming at quoting time, or not consuming for held orders; checking
the cap again at conversion; restoring nothing on close (copying the promo
rule) or restoring the whole line; two lines of one document each seeing
the full remaining quantity; picking the best contract before checking its
cap; clawing loyalty back for credits on contract lines; one fee rate per
return instead of per line.

## (b) Tests

Old tests amended (3 methods, 3 assertions): `test_store.RoundTripTests.
test_r85_file_format` (`SCHEMA_VERSION` 3), `test_store.SchemaTests.
test_r86_version_1_is_migrated` (migrated version is 3), both because of
"Saved files"; and `test_config.ConfigTests.
test_r27_r62_r64_r77_default_settings`, which lists every setting and now
includes `contract_restocking_fee_bps: 2500` ("Loyalty and returns").

New tests (81 methods: `test_contracts.py` and
`test_contract_scenarios.py`; the eight methods of `ContractScenarios` are
the end-to-end scenarios). "Agreeing", "Which price", "No discounts",
"Using up", "Loyalty", "Returns", "Reports", "CLI", "Saved files" name the
paragraphs of BRIEF.md ("Loyalty" and "Returns" share one paragraph).

| Test | Determined by |
| --- | --- |
| `test_r91_contracts_are_numbered_and_logged` | Agreeing: "returning the new contract's id, numbered CT-000001, ..."; "logs contract.added against the contract id"; Using up: contract_usage keys, None without a maximum |
| `test_r91_customer_and_product_must_exist` | Agreeing: "The customer and the product must exist (NotFoundError)"; RULES convention (nothing changed) |
| `test_r91_terms_are_validated` | Agreeing: the validation sentence ("anything else, bools included, raises ValidationError") |
| `test_r91_boundary_terms_are_accepted` | Agreeing: "zero or more", "not below the minimum quantity", "not before the start date" |
| `test_r91_usage_of_unknown_contract` | Using up: "(NotFoundError for an unknown id)" |
| `test_r92_contract_price_replaces_the_list_price` | Which price: "its price is the line's unit price, whatever the price lists say"; No discounts |
| `test_r92_contract_price_is_used_even_when_higher` | same sentence |
| `test_r92_contract_belongs_to_one_customer` | Which price: "a contract of that customer"; R19 for the other customer |
| `test_r92_contract_line_gets_no_tier_discount` | No discounts: "A contract line gets no tier discount"; R19 for the other line |
| `test_r92_validity_dates_are_inclusive` | Agreeing: "from its start date to its end date, both inclusive" |
| `test_r92_open_ended_contract` | Agreeing: "or indefinitely without an end date" |
| `test_r92_minimum_quantity` | Which price: "its minimum quantity is not above the line quantity" |
| `test_r92_greatest_minimum_quantity_wins` | Which price: "the greatest minimum quantity wins" |
| `test_r92_ties_go_to_latest_start_then_latest_added` | Which price: "then the latest start date, then the contract added last" |
| `test_r92_parent_contract_covers_variants` | Which price: "Only if the SKU itself has no candidate, and it is a variant, are its parent's contracts tried" |
| `test_r92_variant_contract_is_preferred_and_does_not_cover_the_parent` | same sentence |
| `test_r92_contract_needs_no_list_price` | Which price: "even if they hold no price at all"; R13 for the other customer |
| `test_r92_contract_on_a_product_that_is_not_discountable` | Which price + No discounts |
| `test_r27_r92_contract_below_cost_is_honoured` | No discounts: "The margin floor never changes a contract line, even when the contract price is below cost" |
| `test_r9_r92_quantity_rules_still_apply` | Which price: "All the usual quantity rules still apply to the line"; R9 |
| `test_r92_cap_may_be_used_up_exactly` | Which price: "still has at least the line quantity left"; Using up |
| `test_r92_line_larger_than_what_is_left_is_list_priced_whole` | Which price: "A line is either wholly under a contract or not at all" |
| `test_r92_lines_of_one_document_share_the_cap` | Which price: "counting what earlier lines of the same document already take from it" |
| `test_r92_exhausted_contract_gives_way_to_the_next_candidate` | Which price: candidate definition, then the ranking |
| `test_r92_every_contract_is_considered_whatever_the_order_added` | Which price: candidate definition (added after the mutation run) |
| `test_r92_variants_draw_on_the_parent_contract_cap` | Which price: parent's contracts "tried in the same way" + shared count |
| `test_r93_pricing_and_quoting_consume_nothing` | Using up: "Pricing something and creating or revising a quote consume nothing" |
| `test_r23_promo_skips_contract_lines` | No discounts: "takes part in no promotion"; R24 |
| `test_r23_promo_with_only_contract_lines_fails_and_consumes_nothing` | No discounts: "a promotion left with no eligible line fails as today"; R23; RULES convention |
| `test_r23_promo_limited_to_the_contract_sku_has_no_eligible_line` | No discounts: "not eligible"; R23 |
| `test_r23_minimum_subtotal_ignores_contract_lines` | No discounts: "not counted in any promotion minimum"; R23 |
| `test_r25_promo_cap_is_based_on_lines_without_contract` | No discounts: "or in the base of the overall cap"; R25 |
| `test_r23_same_sku_with_and_without_contract` | Which price (cap) + No discounts; R19, R24 |
| `test_r23_all_lines_under_contract_leave_the_promo_nothing` | Which price (ranking, cap) + No discounts; R23 |
| `test_r93_placing_an_order_consumes_even_on_hold` | Using up: "also when the order starts on hold"; "given back" |
| `test_r93_cancelling_gives_the_quantity_back` | Using up: "When an order is cancelled or closed, the quantities cancelled at that moment on contract lines are given back" |
| `test_r93_closing_gives_back_only_the_unshipped_quantity` | same sentence; R59 |
| `test_r93_returns_give_nothing_back` | Using up: "Returns give nothing back" |
| `test_r93_failed_order_consumes_nothing` | RULES convention on errors |
| `test_r93_quantity_given_back_can_be_ordered_again` | Using up + Which price; R12 for the list-priced order |
| `test_r93_only_contract_lines_consume` | Using up: "the quantity of each of its contract lines" |
| `test_r45_r92_quote_respects_the_cap_at_quoting_time` | Which price (cap applies whenever a line is priced); Using up (quotes consume nothing) |
| `test_r50_conversion_keeps_the_price_of_an_expired_contract` | Using up: "Converting a quote keeps its lines exactly as quoted ... without checking that the contract is still in force"; R50 |
| `test_r50_conversion_may_exceed_the_cap` | Using up: "so consumption can pass the maximum"; "never less than zero" |
| `test_r48_revision_prices_against_the_contracts_of_the_day` | R48 + Which price |
| `test_r50_converted_contract_line_stays_undiscounted` | R50 + No discounts |
| `test_r74_contract_lines_earn_no_loyalty` | Loyalty: "the merchandise M ... count only invoice lines that are not contract lines" |
| `test_r74_invoice_of_contract_lines_only_earns_nothing` | Loyalty; R84 (no adjustment, no event) |
| `test_r75_only_credits_on_other_lines_claw_loyalty_back` | Loyalty: "a credit note on a contract line claws nothing back"; R75 |
| `test_r74_r76_redeemed_loyalty_reduces_the_earning_base` | Loyalty: "(the redeemed amount R is unchanged)"; R74, R76 |
| `test_r74_earning_base_does_not_go_below_zero` | R74 max(0, ...) |
| `test_r74_credit_before_payment_on_a_contract_line_keeps_the_base` | Loyalty: C counts only non-contract lines |
| `test_r80_contract_goods_pay_the_contract_restocking_fee` | Returns: "contract_restocking_fee_bps (default 2500), instead of the usual rate"; R82 (still restocked) |
| `test_r80_damaged_and_faulty_contract_goods_follow_the_usual_rates` | Returns: "damaged and faulty returns are unchanged"; R80, R81 |
| `test_r80_each_line_of_a_mixed_return_has_its_own_rate` | Returns: "each line of a return uses its own rate" |
| `test_r80_fee_rate_is_a_setting` | Returns: "a new setting, contract_restocking_fee_bps" |
| `test_r80_goods_bought_at_list_price_keep_the_usual_fee` | R80 |
| `test_r96_empty_report` | Reports: "one dict per contract" |
| `test_r96_rows_by_contract_id` | Reports: keys and order |
| `test_r96_consumed_and_billed` | Reports: definition of billed |
| `test_r96_over_consumed_contract_has_nothing_remaining` | Reports: "remaining (as above)"; Using up |
| `test_r85_contracts_survive_a_round_trip` | Saved files: "everything above round-trips" |
| `test_r85_loaded_store_carries_on_like_the_original` | Saved files; R85 |
| `test_r85_saving_twice_is_byte_identical` | Saved files: "schema version 3", "a new section contracts ... a list" |
| `test_r86_contracts_section_is_required_and_checked` | Saved files: "the section is required; records with unknown fields are rejected"; R86 |
| `test_r86_version_2_file_loads_as_version_3` | Saved files: "Files saved by the current version (schema 2) must still load: they have no contracts ... default contract restocking fee" |
| `test_r86_migrated_invoices_keep_the_usual_fee_and_loyalty` | Saved files: "none of their lines is a contract line"; R74, R80 |
| `test_r86_contracts_can_be_added_to_a_migrated_store` | Saved files + Agreeing + Using up (cancelling a migrated order gives nothing back) |
| `test_gold_order_mixing_contract_tier_and_promo_through_to_returns` | scenario: R19, R23, R25, R26, R63, R67, R74, R75, R79, R80 + all paragraphs |
| `test_quote_keeps_contract_price_after_cap_and_expiry` | scenario: R45, R50-R52, R59, R16 + Which price, Using up, Reports |
| `test_cap_closed_order_and_three_orders_of_a_silver_customer` | scenario: R19, R52, R59, R67, R68, R16, R74 + Which price, Using up, Loyalty, Reports |
| `test_contract_above_list_price_tips_the_order_into_free_shipping` | scenario: R12, R31, R61-R63, R67 + Which price |
| `test_variant_under_parent_contract_below_cost_with_return` | scenario: R13, R27, R40, R79, R80, R82, R89 + Which price, No discounts, Returns, Reports |
| `test_contract_price_decides_credit_holds` | scenario: R16, R17, R53, R54, R59, R71 + Which price, Using up |
| `test_loyalty_redemption_and_returns_in_a_tax_inclusive_region` | scenario: R32, R34, R63, R74-R76, R79, R80 + Loyalty and returns |
| `test_save_and_load_between_contract_orders` | scenario: R85, R50, R59, R80 + Saved files, Using up, Which price |
| `test_r90_add_contract_defaults` | CLI: "adds a contract starting today unless --from is given and prints contract CT-000001 for C-1 WIDGET at USD 8.00"; "remaining=unlimited" |
| `test_r90_add_contract_options` | CLI options; Which price (dates, minimum, maximum) |
| `test_r90_order_return_and_contract_report` | CLI: report line format; Returns (fee); Reports (billed) |
| `test_r90_cancel_gives_contract_quantity_back` | CLI + Using up + Reports |
| `test_r90_contract_errors_leave_the_file_unchanged` | R90 error handling + Agreeing (validation) |

## (c) Sentences added to BRIEF.md to remove ambiguity

* "anything else, bools included, raises `ValidationError`" (the tests
  pass `True`, strings, floats and `None`).
* "counting what earlier lines of the same document already take from it".
* "Only if the SKU itself has no candidate ... are its parent's contracts
  tried": fixes that a variant's own contract beats a better-ranked parent
  contract.
* "A line is either wholly under a contract or not at all".
* "also when the order starts on hold" and "the quantities cancelled at
  that moment": promo usage (R59) is not restored on close, contract
  quantity is, so the brief has to say so.
* "without checking that the contract is still in force or has enough
  left, so consumption can pass the maximum" and "never less than zero".
* "(the redeemed amount R is unchanged)" in the loyalty sentence.
* "a list in creation order like the other record sections": a test reads
  `to_dict()["contracts"]` as a list.
* The exact keys of the report rows and the `remaining=unlimited` text.

Tests deliberately do not assert error message texts for the new command.

## Verification summary

See the hand-off report for the numbers. Surviving mutants: `>` to `>=`
in the candidate ranking (keys are unique, equivalent), `max(0, ...)` to
`max(1, ...)` in the loyalty base (one cent of base earns nothing at any
tier rate, equivalent) and the unused dataclass default of
`Contract.min_qty`.
