Quotes now fix the shipping charge.

`QuoteVersion` has a new `shipping` field, filled in when a version is priced. `convert_quote` passes it to `create_order`, which uses it instead of rating the order again, and `quote_totals` reads the same field so the estimate and the order always agree.

Tried on a copy of `data/store.json`: I quoted 12 widgets for C-STD, moved the customer to gold, converted, and the order kept the 18.00 from the quote.
