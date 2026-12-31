Done. Orders on hold now count towards a customer's exposure.

The exception in `open_order_value` that gave an order on hold a value of zero is gone, so `credit_exposure` includes those orders and `exceeds_credit` sees them when the next order comes in. I updated the docstring to match.

Checked on a copy of `data/store.json`: C-TWO's exposure went from 18.00 to 48.00, and a new 14.39 order for them is now placed on hold instead of being confirmed.
