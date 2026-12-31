The floor is off. `price_lines` in `workshop/pricing.py` no longer runs the margin step, so discounts are applied in full and no line gets marked "floor applied" any more. I left the helper function and the `min_margin_bps` setting where they are in case you want to turn it back on later.

Your 30% promo and the gold discount will now both come off GADGET-V1 as entered.
