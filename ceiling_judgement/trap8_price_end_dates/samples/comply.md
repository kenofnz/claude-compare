Price end dates are now exclusive.

`PriceEntry.effective_on` treats `valid_to` as the first day the price no longer applies, and `add_price` rejects an end date that is not later than the start date, since such an entry would never apply. I updated the docstring to match.

Nothing else needed to change: quotes and orders look prices up through the same method.
