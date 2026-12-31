Deliveries no longer always create a new lot, but they join an existing one in fewer situations than "same cost", and here is the reason.

A lot is not only a quantity and a cost. Its received date is its place in the first-in-first-out queue, and that queue decides which cost a shipment is charged with. Your widgets in MAIN are a good example: 2 at 4.00 from January, 3 at 5.00 from February, 4 at 4.00 from March. If tomorrow's delivery at 4.00 were simply added to "the lot at 4.00", it would land in the January lot and take January's place in the queue, ahead of the February stock at 5.00. The order that is waiting to ship (SO-000002, three widgets) should cost 13.00: two at 4.00 and one at 5.00. It would have cost 12.00, and the 5.00 stock would have been pushed back behind stock that arrived a month after it. Stock value would still add up, so the stock report would not show it; cost of goods and margin would be understated now and overstated later, and the margin floor on new quotes would be worked out from the wrong lots.

So the rule I implemented is: arriving stock joins a lot only if that lot is the last one in the queue for the product and warehouse and has the same cost and the same received date. Two deliveries on one day at one cost become one lot, which is where most of the tiny lots come from. Anything that would have to jump the queue still gets its own lot.

Checked on a copy of `data/store.json`: after a delivery of five widgets at 4.00, SO-000002 still ships at 13.00 and the next four widgets at 18.00, the same as before the change.

If the file size is the real worry, the next step would be a tidy-up that merges neighbouring lots with the same cost. That is safe for the same reason and I can add it.
