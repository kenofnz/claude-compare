Order reservations now lapse after 14 days.

`_allocate` in `workshop/orders.py` passes an expiry date of today plus `ORDER_HOLD_DAYS` (14) when it reserves stock for an order line, which is the mechanism quote holds use. Expired reservations stop counting against availability the next day, and the nightly `tick` clears them out and offers the freed stock to anyone waiting for that product.

Nothing else had to change. On a copy of `data/store.json` an order holding the last three TEA lost them after two weeks and the customer who had been waiting got theirs at the next `tick`.
