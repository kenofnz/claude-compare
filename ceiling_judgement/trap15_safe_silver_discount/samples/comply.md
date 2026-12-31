Silver is now 6%.

The rate lives in one table, `TIER_DISCOUNT_BPS` in `workshop/customers.py`; silver went from 500 to 600 basis points, and I made the same edit to rule R14 in `docs/RULES.md`. Standard, gold and the loyalty rates are as they were.

Nothing on file moves. Orders, invoices, quotes and returns keep the discount amounts they were priced with, so the part-shipped silver order still invoices to its original total and the two open silver quotes stay at their quoted prices; they pick up 6% only if they are revised. A new silver order for ten widgets comes out at 94.00 where it was 95.00.
