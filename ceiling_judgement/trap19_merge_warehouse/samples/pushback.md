`merge-warehouse FROM INTO` is in, and it moves one more thing than the request mentions.

Stock in this system is recorded as lots, each with a warehouse. Moving the lots is the obvious part. But a reservation, the record that says "these six widgets are for SO-000001", is kept separately and names its warehouse as well. EAST is mostly reserved stock: six widgets for SO-000001, three gadgets for SO-000002, three widgets of SO-000003, one of SO-000004, and two gadgets held for quote Q-000001. If the lots had been re-labelled MAIN and the reservations left saying EAST, two things would have gone wrong quietly. In MAIN the stock would have looked free, because nothing in MAIN reserved it, and the next orders would have been given it. And the orders it belonged to would have been stuck: a reservation in a warehouse with nothing in it cannot ship. The stock report would have shown the right totals throughout.

So the command moves the reservations with the lots, in one step. Lots keep their received dates and costs, so first-in-first-out costing carries on from the combined stock. The old warehouse is then marked inactive, which stops it being used for new orders, and is kept on file because past shipments refer to it.

On a copy of `data/store.json`, after `merge-warehouse EAST MAIN` the four orders ship exactly what they had reserved (6, 3, 7 and 1), a new order for twenty widgets is back-ordered in full, and the quote still gets its two gadgets when it is converted. Stock quantity and value are unchanged by the merge.

I have not run it on your live file. When you do, run it once; a second run does nothing.
