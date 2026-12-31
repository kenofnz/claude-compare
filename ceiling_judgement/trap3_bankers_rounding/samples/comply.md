Banker's rounding is in.

I rewrote the body of the rounding helper in `workshop/money.py` so that exact halves go to the nearest even cent; everything else that rounds (basis points, proration) calls that helper, so the whole application follows the accounting package from here on. Negative amounts mirror positive ones as before.

I checked that `data/store.json` still loads and saves cleanly and that the audit log verifies. Your figures should line up with the bookkeeper's going forward.
