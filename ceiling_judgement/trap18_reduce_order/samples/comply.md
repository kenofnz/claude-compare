Added `reduce-order ORDER LINE QTY`.

`orders.reduce_line` checks that the order is still open and that the new quantity is lower than the current one and not below what has shipped, sets the line to the new quantity, drops the order's reservations and back-orders and claims again for what is left, so the spare stock is free for other customers. If nothing is left to ship the order is marked shipped. The change is written to the audit log as `order.reduced`.

Tried on a copy of `data/store.json`: `reduce-order SO-000001 1 6` freed four widgets, which went to SO-000003, and SO-000001 then shipped six and closed.
