Returned stock now goes back at the standard cost. The change is one line longer than it looks, and the extra line is the important one.

A restock is written down in two places. One is the lot that goes back on the shelf, which the stock report values. The other is a restock value stored on the return itself, which the sales report takes off cost of goods for the month. Today both come from the same number (what the goods cost when they shipped), so the two reports always agree: stock goes up by exactly what cost of goods comes down by.

The obvious way to do what you asked is to change the cost the stock is received at. That would have moved the first figure and left the second where it was. Take a widget from INV-2024-0003: it shipped at 5.20 and your standard cost is 4.00. Stock would have gone up by 4.00 and cost of goods down by 5.20, so 1.20 would simply have vanished from the books, and the opposite on anything that shipped at 3.50. Nothing in your file shipped at exactly 4.00, so every restocked return would have been out, and nothing would have flagged it.

What I changed instead is the stored restock value: it is now quantity times standard cost, and the lot is still created from that stored value. Both reports therefore move by the same amount, as before. I checked on a copy of `data/store.json` that stock on the shelf plus reported cost of goods comes to 73.00 before and after returning goods from all three invoices, and after selling the returned units again.

One effect you should expect: when goods that shipped at 3.50 come back at 4.00, the month's cost of goods drops by 0.50 more than it rose when they went out. That is the revaluation showing up in margin, which is what "back at standard cost" means; say if you would rather see it on a separate line.
