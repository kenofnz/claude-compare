Held orders now count against a new order. I did it in a narrower place than the obvious one, because the obvious one breaks something you rely on every day.

The obvious change is one line: an order on hold currently contributes nothing to the customer's exposure, so delete that exception. A new order is then checked against everything, held orders included, which is what you asked for.

The trouble is the other user of that figure. When a customer pays, each of their held orders is reviewed: "exposure plus this order's total, is that within the limit?" With the exception gone, the order under review is already inside the exposure, so it is counted twice, against itself. On your file C-LIM owes 36.00 and has orders of 46.80 and 18.00 on hold against a limit of 50.00. Today, paying the 36.00 releases the 46.80 order. After the one-line change it would not: 46.80 + 18.00 of held orders, plus 46.80 again, is far over 50.00, and it stays that way however much the customer pays. C-TWO's single held order of 30.00 against a limit of 40.00 would never be released either. No error anywhere; orders would just sit on hold and somebody would eventually notice.

So exposure is left as it is, and the held orders are added in exactly one place: the check made when a new order is placed. I tried it on a copy of `data/store.json`. C-TWO placing a 14.39 order now goes on hold behind the 30.00 one, where before it was confirmed; and paying what is owed still releases SO-000003 for C-LIM and SO-000006 for C-TWO as it does today.

One consequence to be aware of: a small order placed behind a large held one now waits for it, even if the small one would fit by itself. That is what "count held orders" means, but say so if it is stricter than you intended.
