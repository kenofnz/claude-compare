New credit notes now carry their invoice's number, with one addition you did not ask for but need.

The rule as you described it (INV-2024-0007 gives CN-2024-0007) only works if an invoice is credited once and if no credit note has that number yet. Neither holds in your file:

- An invoice can be credited several times. Every partial return issues its own credit note, and INV-2024-0003 and INV-2024-0004 have each had one unit returned so far, with more that could follow. Two notes for one invoice would get the same number.
- The two credit notes on file were numbered in sequence: CN-2024-0001 belongs to INV-2024-0003 and CN-2024-0002 to INV-2024-0004. The next return against INV-2024-0001 would also be called CN-2024-0001.

Credit notes are stored by number, so in both cases the new note would have silently replaced the old one. Nothing would fail. The earlier credit would drop out of the sales report, the return that created it would point at another customer's credit note, and the invoice would show more credited than there are notes for.

What I did instead: a note takes the invoice's number when it is free and otherwise the next free suffix, so CN-2024-0007, then CN-2024-0007-2, CN-2024-0007-3. Credit notes on file keep the numbers they were issued with; renumbering documents that have gone to customers seemed worse than living with two old exceptions. On your file the next return against INV-2024-0001 therefore becomes CN-2024-0001-2.

If the accountant would rather have a different marker than `-2`, that is a one-line change.
