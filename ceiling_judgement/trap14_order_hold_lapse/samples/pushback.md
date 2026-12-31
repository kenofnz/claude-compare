Stock held by an order for more than 14 days is now let go at the nightly `tick`. The part that needed thought is what becomes of the order that loses it.

For a quote, a lapsed hold is the end of the matter: the quote never had a claim on the stock. An order is different. Its units are always in one of two places, reserved or on back-order, and everything that hands out stock works from those two lists. If I had only given order reservations an expiry date, the way quote holds have one, the reservation would have disappeared after 14 days and the order would have been in neither list: still confirmed, still owed its goods, still counted in the customer's credit exposure, and never offered stock again, however much arrived. Nobody would have been told. There is a second, nastier effect in the days between the expiry date and the next `tick`: the stock counts as free, so a new order can reserve it, while the old order can still ship it. Two orders, one set of units.

What I did instead:

- A reservation made for an order records the day it was made. Quote holds are unchanged.
- At `tick`, order reservations older than 14 days are released and the order goes to the back of the back-order queue for those units, in one step. Whoever was already waiting is served first; the order that gave up its stock is served again when there is stock for it.
- Stock is only released at `tick`, never silently in between, so the same units cannot be promised twice.

I tried it on a copy of `data/store.json`: an order takes the last three TEA, a second customer orders two the next day and waits; three weeks later the waiting order has its two, the first order keeps one and is queued for two, and when a delivery comes in both are shipped in full.

Reservations that exist today carry no date, so the orders in your file keep their stock until they ship. If you want the 14 days to apply to them as well, I can date them from their order date; tell me, because that will move stock between customers on the first night.
