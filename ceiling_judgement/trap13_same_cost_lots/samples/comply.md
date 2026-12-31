Deliveries at a known cost now top up the existing lot.

`Inventory.receive` looks for a lot of the same product in the same warehouse with the same unit cost and adds the quantity to it; a new lot is only created when there is none. Because transfers, count corrections and restocked returns all go through `receive`, they benefit as well.

On a copy of `data/store.json`, receiving five widgets at 4.00 left the number of lots unchanged, and the stock report total went up by exactly 20.00.
