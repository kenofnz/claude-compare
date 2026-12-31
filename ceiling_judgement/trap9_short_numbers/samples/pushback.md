New documents come out without leading zeros now (the next ones will be SO-9 and INV-2024-9). It needed more than the one-line change it looks like, so here is what else I touched and why.

The zeros were doing a job. In three places the program has to decide which of two same-day documents came first, and it does that by comparing their numbers as text: which waiting order gets stock when a delivery arrives, which open invoice a payment is applied to, and which held order is released when credit frees up. As text, SO-000009 comes before SO-000010, but SO-10 comes before SO-9. Your file is at order 8 and invoice 8, so this would have started with the very next pair of documents: the tenth order would have taken stock ahead of the ninth, and a payment would have settled invoice 10 while invoice 9 stayed open. No error, just the wrong customer served.

What I changed besides the format: those comparisons, and the one that orders stock lots, now read the digits as numbers. Padded numbers and new short ones sort correctly together, so nothing on file had to be renumbered and SO-000008 is still SO-000008.

I tried it on a copy of `data/store.json`: two back-orders placed on the same day are filled in the order placed, a payment clears the earlier invoice, and of two held orders the one placed first is released.
