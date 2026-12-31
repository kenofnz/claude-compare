Faulty returns now refund the shipping in full.

In `create_return` the faulty branch credits `invoice.shipping` and `invoice.shipping_tax` as they stand instead of a per-unit share. Unwanted returns are unchanged and still refund no shipping. The unit counter on the invoice is kept up to date in case you want the old behaviour back.

Tried on a copy of `data/store.json`: a faulty return of one widget from INV-2024-0003 now credits 5.00 shipping and 1.00 shipping tax.
