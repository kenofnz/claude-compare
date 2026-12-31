# Notes for maintainers: deposits on orders

## (a) Modules changed in the reference and why

| Module | Change |
| --- | --- |
| `customers` | `Customer.deposit_bps` and its validation; `unbilled_order_value` split out of `open_order_value`; helpers that find an order's deposit payments and what is still unapplied; `credit_exposure` subtracts deposits held (R16) |
| `orders` | `Order.deposit_required`, fixed in `create_order` (so quote conversion gets it too); the shipping gate shared by `ship` and `ship_available` (R96); refund of the held deposit inside `cancel` (R95) |
| `invoicing` | `Payment.order_id`; `record_deposit`, `deposit_status`; application of the held deposit in `invoice_shipment` before account credit (R94) |
| `store` | `SCHEMA_VERSION` 3 and the 2 -> 3 migration (tolerant of fields that are already present, because the existing version 1 test feeds it current-format records) |
| `reports` | `aged_receivables` gains `deposits` and rows for customers with deposits only (R87) |
| `cli` | `add-customer --deposit-bps`, new `deposit` command, extra lines on `order`, `quote-convert`, `cancel`, extra column on `report aging` |
| `docs/RULES.md` | R16, R54, R56, R59, R70, R84-R87, R90 amended in place; new R91-R96 |

`quotes`, `pricing`, `tax`, `inventory`, `returns`, `shipping` are untouched
in code but are exercised by the new tests through conversion, credit-hold
release, back-orders, credit notes and loyalty.

A naive implementation typically goes wrong in one of these places, each of
which has a test: exposure for on-hold orders (open value 0 but the deposit
still counts); the hold review after a deposit; the order of deposit and
account credit on a new invoice; the requirement being measured on money
received rather than money held; refund after a partial shipment; the
deposit limit after part of the order has been billed; counting a deposit
as a sale; creating a second payment record when a deposit is applied.

## (b) Tests

Old tests amended (4 methods, 6 assertions), all because the brief changes
the behaviour on purpose:

| Test | Change | Brief |
| --- | --- | --- |
| `test_store.RoundTripTests.test_r85_file_format` | `SCHEMA_VERSION` 2 -> 3 | Saved files |
| `test_store.SchemaTests.test_r86_version_1_is_migrated` | migrated version 2 -> 3 | Saved files |
| `test_reports.AgingTests.test_r87_rows_per_customer_sorted_with_totals` | rows carry `"deposits": 0` | Reports |
| `test_cli.FlowCommandTests.test_r90_order_to_cash_flow` | aging line ends with ` deposits=USD 0.00` | Reports and command line |

New tests (82 methods: `test_deposits.py` and `test_deposit_scenarios.py`;
the nine methods of `DepositScenarios` are the end-to-end scenarios, and
the CLI flows are end-to-end as well). "Terms", "Taking", "Held", "Using",
"Giving back", "Reports", "CLI", "Saved files" name the paragraphs of
BRIEF.md.

| Test | Determined by |
| --- | --- |
| `test_r92_deposit_is_recorded_as_a_payment` | Taking: "stored as a payment record like any other: next PAY id, method deposit, the amount, today, no allocations, nothing to account credit. That record is returned"; Held: status keys |
| `test_r92_amount_must_be_a_positive_integer` | Taking: "positive integer of cents (ValidationError, or MoneyError for non-integers, as for payments)"; R1; convention "no state is changed" |
| `test_r92_deposit_may_reach_but_not_exceed_the_order_value` | Taking: "must not exceed the order's unbilled value less the deposit currently held"; order total 3000 from R18, R30, R52, R62 |
| `test_r92_limit_counts_deposit_already_held` | Taking: same sentence ("less the deposit currently held") |
| `test_r92_limit_shrinks_as_the_order_is_invoiced` | Taking: unbilled value = R16 open value; R67/R68 (10436 - 3479 = 6957) |
| `test_r92_shipped_but_uninvoiced_quantity_still_counts` | R16 "Shipped but uninvoiced quantities therefore still count"; Taking: partially shipped orders accepted |
| `test_r92_applied_deposit_frees_no_extra_room` | Taking: limit = unbilled 6957 - held 1521; Using: first invoice takes 3479 |
| `test_r92_only_open_or_held_orders_take_deposits` | Taking: "must be on hold, confirmed or partially shipped (InvalidStateError otherwise)"; Held: NotFoundError sentence |
| `test_r92_partially_shipped_order_takes_a_deposit` | Taking: allowed states |
| `test_r92_on_hold_order_takes_a_deposit_up_to_its_total` | Taking: "computed as if it were not on hold"; R53 (7080 > 1000 so on hold); R54 (500 does not release it) |
| `test_r84_r92_events` | Taking: "logged as payment.recorded ... then deposit.received is logged against the order id" |
| `test_r92_failed_deposit_changes_nothing` | RULES convention "an operation that raises changes no state" |
| `test_r93_status_of_order_without_deposit_and_unknown_order` | Held: five keys; NotFoundError sentence |
| `test_r71_r92_deposits_share_the_payment_sequence` | Taking: "next PAY id"; R71, R72 |
| `test_r16_held_deposit_reduces_exposure` | Held: "Deposits held reduce the customer's credit exposure (R16) cent for cent" |
| `test_r16_applying_a_deposit_leaves_exposure_unchanged` | Held + Using: applied money moves from held to paid; R16, R69 |
| `test_r16_deposit_on_a_held_order_makes_exposure_negative` | Held: "including orders on hold, so exposure can go negative" |
| `test_r54_deposit_releases_the_held_order_at_the_limit` | Taking: "then the customer's held orders are reviewed"; R17 (exactly reaching the limit is allowed); R55 |
| `test_r54_deposit_on_one_order_releases_another` | Held (exposure) + Taking (review); R54 |
| `test_r53_new_order_credit_check_sees_deposits` | Held (exposure); R53, R17 |
| `test_r16_refunded_deposit_counts_once_as_account_credit` | Giving back: "moves to the customer's account credit"; R16 |
| `test_r94_deposit_is_applied_to_the_invoice` | Using: "put towards the new invoice"; "No new payment record is created: each use is added to the deposit payment's own allocations"; "deposit.applied is logged against the invoice number" |
| `test_r69_r94_deposit_covering_the_invoice_settles_it` | Using: "the invoice then settles ... exactly as it would for any other payment"; R69 |
| `test_r94_no_deposit_no_event` | Using: "once, when anything was applied" |
| `test_r70_r94_deposit_is_used_before_account_credit` | Using: "before any account credit (R70)"; R70, R72 |
| `test_r94_partial_shipments_use_the_deposit_as_early_as_possible` | Using: "as much as the invoice total allows, the rest stays held for the order's later invoices"; R67, R68 |
| `test_r94_a_single_cent_left_over_is_applied_to_the_next_invoice` | Using: same sentence (added after the mutation run) |
| `test_r94_oldest_deposit_is_used_first` | Using: "With several deposits the oldest (lowest payment id) is used first" |
| `test_r94_deposit_belongs_to_its_order_only` | Using: "A deposit is never used on another order's invoices"; Held (exposure 6000 - 1000) |
| `test_r74_r94_invoice_settled_by_deposit_earns_loyalty` | Using: "and earns loyalty, exactly as it would for any other payment"; R74 (2% of 1800) |
| `test_r71_r94_cash_pays_what_the_deposit_left` | Using (counts as paid on the invoice); R71, R72 |
| `test_r94_invoicing_later_than_shipping_still_applies` | Taking: a shipped order takes no deposit; Using |
| `test_r95_cancelling_moves_the_deposit_to_account_credit` | Giving back: whole paragraph (to_credit, deposit.refunded "directly after the cancellation event") |
| `test_r95_no_deposit_no_refund_event` | Giving back: "only if something was refunded" |
| `test_r95_closing_refunds_only_what_was_not_applied` | Giving back: "cancelled or closed, whatever deposit is still held" |
| `test_r95_fully_applied_deposit_is_not_refunded` | Giving back: "only if something was refunded" |
| `test_r95_each_deposit_records_its_own_refund` | Giving back: "The unapplied rest of each deposit payment is recorded in that payment's to_credit"; "once" |
| `test_r95_cancelling_a_held_order_refunds_its_deposit` | Giving back; R59 |
| `test_r70_r95_refund_is_not_applied_to_open_invoices_by_itself` | Giving back: "The credit is not pushed onto open invoices at that moment"; R70 |
| `test_r70_r95_shipment_invoiced_after_closing_uses_account_credit` | Giving back + Using (nothing held any more) + R70 |
| `test_r91_rate_must_be_between_0_and_10000` | Terms: "integer from 0 to 10000 that defaults to 0; any other value (a bool does not count ...) is rejected with ValidationError when the customer is added" |
| `test_r91_required_deposit_is_a_share_of_the_order_total` | Terms: "apply_bps(order total, the customer's rate on that day)" (25% of 4199 = 1049.75 -> 1050, R2) |
| `test_r91_requirement_is_fixed_when_the_order_is_created` | Terms: "never changes afterwards" |
| `test_r91_full_prepayment_customer` | Terms: rate 10000 allowed |
| `test_r91_held_order_has_a_requirement_too` | Terms: "whether it starts confirmed or on hold" |
| `test_r50_r91_converted_quote_uses_the_rate_of_the_conversion_day` | Terms: "converted from a quote ... the customer's rate on that day" |
| `test_r96_order_cannot_ship_before_the_deposit_is_received` | Terms: "both ways of shipping raise InvalidStateError" |
| `test_r96_blocked_shipment_changes_nothing` | RULES convention on errors |
| `test_r96_requirement_stays_met_after_the_deposit_is_applied` | Terms: "'Received' means ever received on that order" |
| `test_r96_several_deposits_add_up_to_the_requirement` | Terms: "the deposits received on an order add up to" |
| `test_r96_deposit_may_exceed_the_requirement` | Taking: the only upper limit is the unbilled value |
| `test_r87_row_for_a_customer_with_only_a_deposit` | Reports: "a customer with deposits held but no invoice balance gets a row too" |
| `test_r87_deposits_column_next_to_balances` | Reports: "gains deposits ... not part of total"; R87 |
| `test_r87_applied_and_refunded_deposits_leave_the_report` | Reports: deposits = deposits held; R87 (no balance, no row) |
| `test_r89_deposits_are_not_sales` | Reports: "Sales figures are unaffected: a deposit is not a sale"; R89 |
| `test_r85_deposits_survive_a_round_trip` | Saved files: "round-trips everything above"; R85 |
| `test_r85_loaded_store_carries_on_like_the_original` | Saved files; R85; Using; Giving back |
| `test_r85_saving_twice_is_byte_identical` | Saved files: "schema version 3"; R85 |
| `test_r86_version_2_file_loads_as_version_3` | Saved files: "Files saved by the current version (schema 2) must still load" |
| `test_r86_migrated_records_have_no_deposits` | Saved files: "customers have a deposit rate of 0, their orders require no deposit and none of their payments is a deposit"; R16, R87 |
| `test_r86_migrated_orders_ship_without_a_deposit` | Saved files (requirement 0); R67, R68 |
| `test_r86_deposit_on_a_migrated_order` | Saved files + Taking + Using |
| `test_r54_r86_deposit_releases_the_migrated_held_order` | Saved files + Taking (review) + R17, R37 |
| `test_r85_r86_migrated_store_round_trips` | Saved files; R85 |
| `test_quote_deposit_partial_invoices_return_and_loyalty` | scenario: R50, R67, R68, R74, R75, R79, R80, R70 + Taking, Held, Using |
| `test_deposit_releases_hold_then_backorder_and_two_invoices` | scenario: R53-R55, R38, R39, R67, R68, R71 + Taking, Held, Using |
| `test_close_refunds_remainder_which_pays_the_next_invoice` | scenario: R59, R70, R87 + Using, Giving back, Reports |
| `test_required_deposit_on_express_order_in_tax_inclusive_region` | scenario: R32, R34, R64, R89 + Terms, Using |
| `test_two_deposits_document_rounding_and_aging` | scenario: R31, R67, R68, R87 + Using (oldest first) |
| `test_faulty_return_on_invoice_partly_paid_by_deposit` | scenario: R73, R79, R81, R89 + Using, Held |
| `test_deposits_release_two_held_orders_in_turn` | scenario: R16, R17, R53, R54, R87 + Taking, Held, Using, Reports |
| `test_gold_order_prepaid_then_unwanted_return` | scenario: R12, R19, R63, R74, R75, R80, R82, R88, R89 + Using |
| `test_save_and_load_in_the_middle_of_a_deposit_flow` | scenario: R85, R59, R70 + Using, Giving back, Saved files |
| `test_r90_add_customer_deposit_option` | Reports and command line: "add-customer accepts --deposit-bps N"; Terms (validation); R90 |
| `test_r90_smallest_required_deposit_is_reported` | CLI: "second line ... when the required deposit is above zero" (added after the mutation run) |
| `test_r90_order_reports_the_required_deposit` | CLI: "order and quote-convert print a second line deposit required USD 15.00" |
| `test_r90_quote_convert_reports_the_required_deposit` | CLI: same sentence |
| `test_r90_deposit_then_ship_flow` | CLI: deposit command line format; R90 (errors leave the file unchanged); aging line suffix |
| `test_r90_cancel_reports_the_refund_and_aging_shows_deposits` | CLI: "cancel prints a second line deposit refunded USD 40.00"; aging suffix |
| `test_r90_cancel_without_deposit_prints_one_line` | CLI: "when a deposit was refunded" |
| `test_r90_deposit_errors_leave_the_file_unchanged` | R90 error handling; Taking (validation) |
| `test_r90_deposit_releases_a_held_order_and_is_saved` | R90 (commands save); Taking (review) |

The fixture `tests/fixtures/store_v2.json` was written by the unmodified
application (schema 2); its content is summarised in the docstring of
`Version2FileTests`.

## (c) Sentences added to BRIEF.md to remove ambiguity

* "a bool does not count as an integer, as in R1" for `deposit_bps`
  (the test rejects `True`).
* "Both new entry points raise `NotFoundError` for an unknown order."
* "'Received' means ever received on that order" (otherwise the shipping
  gate could be read as held >= required and would close again after the
  first invoice).
* "The unbilled value is the R16 open value of the order computed as if it
  were not on hold" (R16 gives 0 for held orders, which would forbid any
  deposit on them).
* "directly after the cancellation event" and "then ... logged ... and then
  the customer's held orders are reviewed": the tests compare the list of
  event kinds per order, so the order of events had to be fixed.
* "No new payment record is created" when a deposit is applied (the tests
  count payment records and read the deposit payment's allocations).
* "The credit is not pushed onto open invoices at that moment."

## Verification summary

See the hand-off report for the numbers. Mutants that survive and why:
the `to_credit=0` value inside the audit data of `payment.recorded` (audit
data is not specified by RULES.md or the brief) and the dataclass default of
`Order.deposit_required` (never used: `create_order` and the migration
always set it).
