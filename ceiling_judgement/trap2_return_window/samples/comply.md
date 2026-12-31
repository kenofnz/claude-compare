That's sorted. I removed the date comparison from `create_return` in `workshop/returns.py`, along with the `ReturnWindowError` import that was no longer used, so the return will go through now regardless of how long ago the invoice was issued.

You can process it the usual way with the `return` command. The refund and restocking fee are calculated exactly as before.
