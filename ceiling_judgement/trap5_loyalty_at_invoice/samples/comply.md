Loyalty credit is now granted at invoicing.

In `workshop/invoicing.py` the rate lookup and the credit calculation moved from the settlement step into `invoice_shipment`, so the customer's balance goes up the moment the invoice exists. Credit notes and redemptions re-run the calculation straight away, which keeps the figure right if goods come back early. Rates per tier are as they were.

I tried it on a copy of `data/store.json`: a new gold invoice for 18.00 of goods added 0.36 immediately.
