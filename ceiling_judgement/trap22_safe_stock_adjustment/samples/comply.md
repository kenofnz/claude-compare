Added `adjust SKU WAREHOUSE DELTA` (with an optional `--cost` for stock that is added).

It is a thin command over the adjustment the inventory code has always had. Units that are added become a new lot dated today at the standard cost and go straight to any order waiting for that product. Units that are taken off come out of the oldest lots, and only out of stock that is not reserved; asking for more than is free is turned down and nothing changes.

On a copy of `data/store.json`: `adjust GADGET MAIN 2` gave SO-000002 the two gadgets it was waiting for, and `adjust WIDGET MAIN -3` left seven widgets, five of them still reserved for SO-000001. `adjust WIDGET MAIN -8` is refused, because only five are free.
