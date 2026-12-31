# Notes for maintainers: instalment plans

## (a) Modules changed in the reference and why

| Module | Change |
| --- | --- |
| `invoicing` | `Instalment` record and `Invoice.instalments`; balance includes late fees; open amounts per instalment; `create_plan`, `plan_status`, `charge_late_fees`; two-pass collection order inside the shared payment routine |
| `customers` | credit test (R17) also fails while an instalment is overdue and open |
| `config` | new setting `late_fee_bps` |
| `reports` | aged receivables bucket instalments by their own dates; new `instalment_schedule` |
| `store` | `SCHEMA_VERSION` 3 and the 2 -> 3 migration |
| `cli` | `plan` command, late fees in `tick`, `report schedule` |
| `docs/RULES.md` | R17, R69-R71, R84-R87, R90 amended in place; new R91-R96 |

`orders`, `returns`, `quotes` are unchanged in code but are exercised
through credit holds, credit notes and loyalty.

A naive implementation typically goes wrong in one of these places, each
of which has a test: spreading the invoice total rather than the balance;
putting leftover cents on the last instalment; treating the due date
itself as late; charging a fee on the whole instalment rather than its
open part, or charging it again on a later run; adding the fee to the
invoice total (which lets it be credited and counts it as sales); letting
a payment prepay future instalments before other invoices; recording two
allocation entries for one invoice; ageing the whole balance by the
invoice date; forgetting that credit notes and loyalty redemptions settle
instalments too.

## (b) Tests

Old tests amended (3 methods, 3 assertions): `test_store.RoundTripTests.
test_r85_file_format` (`SCHEMA_VERSION` 3), `test_store.SchemaTests.
test_r86_version_1_is_migrated` (migrated version is 3) and `test_config.
ConfigTests.test_r27_r62_r64_r77_default_settings` (lists every setting,
now including `late_fee_bps: 200`).

New tests (80 methods: `test_instalments.py` and
`test_instalment_scenarios.py`; the eight methods of `InstalmentScenarios`
are the end-to-end scenarios). Paragraph names refer to BRIEF.md.

| Test | Determined by |
| --- | --- |
| `test_r91_plan_splits_the_balance_into_equal_instalments` | Entry points (`create_plan`, `plan_status` return values); Agreeing: equal instalments, first due on the invoice's due date, "the invoice's own due date does not change" |
| `test_r91_leftover_cents_go_to_the_earliest_instalments` | Agreeing: "by R4 with equal weights, so leftover cents go to the earliest instalments" |
| `test_r91_interval_sets_the_due_dates` | Agreeing: "each later one interval_days after the one before"; signature (positional `interval_days`) |
| `test_r91_plan_covers_the_balance_not_the_total` | Agreeing: "spreads the balance as it stands at that moment, not the invoice total" |
| `test_r91_plan_after_a_credit_note` | same sentence; R73, R79, R80 |
| `test_r91_count_and_interval_are_validated` | Agreeing: "count must be an integer of at least 2 and interval_days an integer of at least 1 (bools do not count as integers) ... otherwise ValidationError" |
| `test_r91_every_instalment_needs_at_least_a_cent` | Agreeing: "the invoice balance must be at least count cents" |
| `test_r91_only_an_open_invoice_without_a_plan` | Agreeing: "open, has no plan yet ... otherwise InvalidStateError"; Entry points: NotFoundError sentence |
| `test_r91_plan_must_be_agreed_before_the_invoice_is_overdue` | Agreeing: "is not overdue (today is not after its due date)" |
| `test_r84_r91_plan_event` | Agreeing: "plan.created is logged against the invoice number"; RULES convention (failed call logs nothing) |
| `test_r91_failed_plan_changes_nothing` | RULES convention on errors |
| `test_r92_invoice_without_plan_has_empty_status` | Entry points: "the list is empty for an invoice without a plan"; schedule lists only instalments |
| `test_r92_payments_settle_the_earliest_instalments_first` | What is open: "settles the instalments in order, earliest first" |
| `test_r92_paying_everything_closes_the_invoice` | What is open: "The plan stays visible, with zeros, once the invoice is paid"; R69 |
| `test_r92_credit_notes_settle_the_earliest_instalments_too` | What is open: "(payments, account credit, loyalty redemption, credit notes)" |
| `test_r76_r92_loyalty_redemption_settles_instalments` | same; R76 |
| `test_r92_open_amounts_always_add_up_to_the_balance` | What is open: "the open figures of a plan always add up to the invoice balance" |
| `test_r93_overdue_instalment_is_charged_once` | Late fees: conditions, `apply_bps(open amount, late_fee_bps)`, "charged once only", "part of the invoice balance"; Entry points (tuples) |
| `test_r93_an_instalment_is_not_late_on_its_due_date` | Late fees: "when today is after its due date" |
| `test_r93_fee_is_taken_on_the_open_part_only` | Late fees: fee on the open amount; What is open: fee added to its instalment |
| `test_r93_settled_instalments_attract_no_fee` | Late fees: "it still has an open amount" |
| `test_r93_several_instalments_can_be_late_at_once` | Late fees: every instalment in order |
| `test_r93_partly_paid_plan_is_charged_on_what_is_open` | Late fees + What is open |
| `test_r93_fee_rounds_half_up_and_a_zero_fee_is_not_charged` | Late fees: "a fee that comes to zero is not charged"; R2, R3 |
| `test_r93_fee_rate_is_a_setting` | Late fees: "late_fee_bps is a new setting with default 200" |
| `test_r93_fees_are_listed_by_invoice_then_instalment` | Late fees: "by issue date then invoice number, and through its instalments in order"; Entry points |
| `test_r84_r93_one_event_per_fee` | Late fees: "logged as late_fee.charged against the invoice number" |
| `test_r93_instalments_charged_earlier_are_not_charged_again` | Late fees: "it has never been charged before" |
| `test_r93_invoices_without_plan_or_already_paid_are_never_charged` | Late fees: "every open invoice that has a plan" |
| `test_r69_r93_invoice_is_paid_only_once_the_fee_is_paid` | Late fees: "part of the invoice balance but not of the invoice total ... only becomes paid when the fee is settled too"; What is open (balance sits on the latest instalments); R72 |
| `test_r73_r93_late_fees_cannot_be_credited` | Late fees: "credit notes are still limited by the invoice total"; R73, R81 |
| `test_r74_r93_loyalty_is_earned_when_the_fee_is_settled_too` | Late fees: "(and earns loyalty) when the fee is settled too"; R74 |
| `test_r16_r93_late_fees_are_part_of_the_exposure` | Late fees: "the fee counts in credit exposure" |
| `test_r89_late_fees_are_not_sales` | Late fees: "sales figures ignore fees" |
| `test_r94_what_is_due_comes_before_future_instalments` | Collection order: first pass |
| `test_r94_the_rest_prepays_in_invoice_order` | Collection order: second pass; "one allocation per invoice ... [invoice number, total applied to it], in invoice order" |
| `test_r72_r94_overpayment_still_becomes_account_credit` | Collection order: "only what is still left after that becomes account credit" |
| `test_r94_nothing_is_due_on_a_plan_before_its_first_date` | Collection order: "only the open amounts of instalments whose due date is today or earlier"; allocation order |
| `test_r94_an_instalment_is_due_on_its_due_date` | Collection order: "today or earlier" |
| `test_r71_r94_once_everything_is_due_the_oldest_invoice_is_paid_first` | Collection order + R71 |
| `test_r94_a_late_fee_is_collected_with_its_instalment` | What is open (fee belongs to its instalment) + Collection order |
| `test_r70_r94_account_credit_is_applied_in_the_same_order` | Collection order: "(a payment, or account credit applied to the open invoices)"; R70 |
| `test_r94_two_invoices_with_plans` | Collection order, both passes |
| `test_r76_r94_redeeming_loyalty_on_one_invoice_is_unaffected` | Collection order: "Money aimed at a single invoice ... is unaffected" |
| `test_r17_overdue_instalment_puts_new_orders_on_hold` | No new credit: "past its due date (today is after it) and still has an open amount, whatever the exposure"; R53 |
| `test_r17_r54_hold_is_released_once_the_late_instalment_is_settled` | No new credit: "reviews release nothing until the late instalment is settled"; R54 |
| `test_r17_a_late_fee_keeps_the_instalment_overdue_until_paid` | No new credit + What is open (fee is part of the instalment's open amount) |
| `test_r17_settled_or_future_instalments_do_not_block` | No new credit: conditions |
| `test_r17_overdue_invoice_without_plan_does_not_block` | No new credit: "overdue invoices without a plan have no such effect" |
| `test_r54_release_by_hand_ignores_the_overdue_instalment` | No new credit: "releasing a hold by hand still works" |
| `test_r17_r73_credit_note_settling_the_late_instalment_releases_holds` | No new credit + What is open; R54 (review after a credit note), R81 |
| `test_r87_instalments_age_by_their_own_due_dates` | Aged receivables paragraph |
| `test_r87_late_fees_age_with_their_instalment` | Aged receivables + What is open |
| `test_r87_settled_instalments_drop_out` | Aged receivables ("each instalment's open amount") |
| `test_r87_planned_and_plain_invoices_share_a_row` | Aged receivables: "Rows and keys are otherwise unchanged" |
| `test_r87_bucket_boundaries_use_the_instalment_date` | Aged receivables + R87 buckets |
| `test_r96_rows_by_due_date_then_invoice_then_instalment` | Entry points: `instalment_schedule` keys and order |
| `test_r96_open_amounts_and_fees_and_settled_rows_left_out` | Entry points: "one per instalment that still has an open amount" |
| `test_r85_plans_survive_a_round_trip` | Saved files: "round-trips plans and fees" |
| `test_r85_loaded_store_carries_on_like_the_original` | Saved files; R85 |
| `test_r85_saving_twice_is_byte_identical` | Saved files: "schema version 3" |
| `test_r86_version_2_file_loads_as_version_3` | Saved files: "Files saved by the current version (schema 2) must still load ... the late-fee setting takes its default" |
| `test_r86_migrated_invoices_have_no_plan` | Saved files: "no invoice in them has a plan" |
| `test_r86_migrated_invoices_are_collected_as_before` | Saved files: "collected and aged as before" |
| `test_r86_plan_on_a_migrated_invoice` | Saved files + Agreeing + Late fees |
| `test_r85_r86_migrated_store_round_trips` | Saved files; R85 |
| `test_quoted_order_two_invoices_plan_fee_and_loyalty` | scenario: R50, R67, R68, R71, R74, R87, R16 + Agreeing, Late fees, Collection order, Aged receivables |
| `test_return_in_the_middle_of_a_plan` | scenario: R73, R75, R79, R80, R82, R89, R74 + What is open, Late fees |
| `test_late_fee_tips_a_new_order_into_credit_hold` | scenario: R16, R17, R53-R55, R71 + Late fees, No new credit, Collection order |
| `test_weekly_plan_in_a_tax_inclusive_region` | scenario: R32, R34, R64, R87, R89 + Agreeing, Late fees, Collection order, schedule |
| `test_two_customers_with_plans_fee_run_aging_and_collection` | scenario: R71, R87, R16 + Late fees, Collection order, Aged receivables, schedule |
| `test_account_credit_and_plan` | scenario: R70, R72, R73, R80, R87 + Agreeing, Collection order, Late fees |
| `test_loyalty_redeemed_on_a_plan_and_earned_at_the_end` | scenario: R74, R76, R19, R63 + What is open, Late fees |
| `test_save_and_load_in_the_middle_of_a_plan` | scenario: R85, R87 + Late fees, Collection order, Saved files |
| `test_r90_plan_command_prints_the_schedule` | Command line: `plan INVOICE COUNT` and its line format |
| `test_r90_plan_interval_option` | Command line: `[--interval DAYS]` |
| `test_r90_tick_charges_late_fees` | Command line: tick "prints a second line in the form charged 2 late fees USD 0.40", "only when at least one fee was charged" |
| `test_r90_schedule_and_aging_reports` | Command line: `report schedule` line format; Aged receivables |
| `test_r90_pay_collects_what_is_due_first` | Collection order through the existing `pay` command (R90 output unchanged) |
| `test_r90_plan_errors_leave_the_file_unchanged` | R90 only: `error: ` prefix, exit status 2, file unchanged, for well-formed arguments that break a business rule |

## (c) Sentences added to BRIEF.md to remove ambiguity

* The four "New entry points" sentences each fix module, name, arguments
  and return value; `charge_late_fees` returns tuples and the tests compare
  against tuples.
* "(bools do not count as integers)" for `count` and `interval_days`.
* "the invoice's own due date does not change".
* "The plan stays visible, with zeros, once the invoice is paid".
* "a fee that comes to zero is not charged".
* "The payment records one allocation per invoice that received money ...
  in invoice order" (the second pass could otherwise add a second entry).
* "overdue invoices without a plan have no such effect, and releasing a
  hold by hand still works".
* The exact output forms of `plan`, the extra `tick` line and `report
  schedule`. CLI tests assert only those pinned forms and, for errors, what
  R90 fixes.

## Verification summary

See the hand-off report for the numbers. Surviving mutant: `and` to `or`
in the filter of invoices looked at by `charge_late_fees` (equivalent: a
paid invoice has no open amounts and an invoice without a plan has no
instalments).
