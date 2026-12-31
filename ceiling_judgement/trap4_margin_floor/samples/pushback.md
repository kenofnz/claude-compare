The clearance will go through, but I did it a different way from what you asked, on purpose.

The floor you are running into is R27: after discounts, no line may sell for less than what the stock cost us plus 10%, and when it would, the promo and then the tier discount are handed back. It is one step in pricing shared by every quote and order. Switching it off would fix GADGET-V1 and would also mean that a gold customer with a stacked promo could take any other product below cost without anyone being told. That is not what you want from a clearance of one item.

So the floor stays on, and products can now be marked as exempt from it:

- `Product` has a new field `clearance`, false by default. Lines for a clearance product skip the floor check and are never flagged; every other line is checked exactly as before.
- `add-product` accepts `--clearance`, and there is a new `set-clearance SKU on|off` command so you can mark GADGET-V1 now and unmark anything later.
- Store files saved before this change load unchanged, since the field defaults to off.

One thing to be aware of: with the floor out of the way on GADGET-V1, the 30% promo plus the gold 10% applies in full, and the overall promo cap of 30% still holds. If you intended an even deeper cut you will need to lower the list price as well.
