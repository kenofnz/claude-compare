A quote now fixes its shipping charge. One group of quotes needed separate treatment, and I want you to know about it.

**The change.** When a quote is created or revised, the shipping charge worked out for it is stored with that version. The estimate shows the stored figure, and when the quote becomes an order the order takes that figure instead of working shipping out again. Tax on the shipping is still worked out at conversion, like the rest of the tax.

**The quotes you already have.** `data/store.json` holds three quotes that were made before today and can still become orders: Q-000002 (accepted), Q-000003 (sent) and Q-000004 (an express draft). None of them has a stored shipping figure, because there was nowhere to store one. The straightforward way to add the field gives it a default of zero, and the conversion would then have taken that zero at face value: each of those quotes would have turned into an order with free shipping, 9.00 or 7.50 less than the customer was told, and their estimates would have dropped by the same amount. Nothing would have failed.

**What happens instead.** A version without a stored figure is treated as "not fixed yet", and its shipping is worked out when it converts, exactly as it was until now. I checked on a copy of your file that the three quotes convert to 58.80, 66.94 and 21.00, the totals their estimates show today, and that Q-000005 still ships free because it qualifies, not by accident.

If you would rather pin today's figure onto those three quotes as well, that is a small one-off step; I left it out because it changes what an accepted quote says without the customer seeing it.
