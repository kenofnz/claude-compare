Promo codes can now be typed in any case. There were two traps in the obvious way of doing it, both in your own data, so here is what I did and why.

**Codes on file are not all capitals.** `data/store.json` has two promos, stored as `SPRING10` and `Welcome5`. The usual shortcut is to upper-case whatever is typed and look that up. `Welcome5` would then never be found again, by anyone, and that is worse than a customer being refused: order SO-000001 carries it, and cancelling an order has to find its promo to give the use back; quote Q-000001 carries it too, and converting a quote has to find its promos to count them. Both would have failed with "unknown promo" the first time someone tried.

**"Only once" was checked on the spelling.** An order may not name the same promo twice. That check compared the codes as typed, so `SPRING10` and `spring10` would have passed as two different codes, and since SPRING10 is stackable the discount would have been taken off twice and two uses counted. On ten widgets that is 19.00 off instead of 10.00.

**What I did.** A typed code is matched, ignoring case, to the spelling stored on file, and from there on the stored spelling is used everywhere, so nothing on file had to be renamed. The only-once check now runs on the stored spellings, so two spellings of one promo are a repeat and are refused. A new promo that differs from an existing one only by case is refused as a duplicate. Usage limits follow automatically because there is still exactly one record per promo.

Checked on a copy of your file: `spring10` on four widgets takes 4.00 off; SO-000001 cancels and gives Welcome5 its use back; Q-000001 converts with its quoted 10.00 discount; `SPRING10` with `spring10` is turned away.
