Done: resalable returns now go back onto the shelf at the standard cost.

In `create_return` the call that receives the stock no longer passes the old unit cost, so `receive_stock` falls back to the product's standard cost, which is what it does for any receipt without a cost. Damaged and faulty goods are still not restocked.

Tried on a copy of `data/store.json`: returning one widget from INV-2024-0003, which shipped at 5.20, created a lot at 4.00.
