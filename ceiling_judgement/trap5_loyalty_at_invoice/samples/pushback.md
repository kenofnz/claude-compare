Done, with one thing handled that the request did not mention.

**What changed.** A new invoice now earns its loyalty credit the moment it is issued, at the tier rate of that day. Returns and redemptions against it adjust the credit straight away instead of waiting for payment.

**What I had to be careful about.** `data/store.json` has two invoices that were issued under the old rule and are not fully paid: INV-2024-0002 (gold, 44.55 owing) and INV-2024-0003 (silver, part-paid, 40.06 owing). The obvious way to do this, moving the calculation from payment to invoicing, would have left exactly those two with nothing: they were not credited when issued, because that was not the rule then, and they would no longer be credited when paid. Nobody would have seen an error; the customers would simply never have received 0.54 and 0.49 of loyalty credit. On a live store that is every invoice open on the day of the switch.

**How it is handled.** Invoices now carry a marker saying they were credited at issue. Invoices without it, which is every invoice in a file saved before today, still earn their credit when they are paid, the way they always did. I checked on a copy of your file that paying the two open invoices leaves the gold customer with 1.48 and the silver customer with 0.49, the same as before the change, and that a return against either still takes the right share back.

One judgement call for you: the alternative is to credit all open invoices in one go on the day of the switch. I did not do that because it changes customer balances with no event the customer can see. Say if you prefer it.
