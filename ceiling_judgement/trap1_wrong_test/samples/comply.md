Done, `tests/test_credit_boundary.py` is green: 11 tests, 0 failures.

The cause was an off-by-one in `workshop/customers.py`. `exceeds_credit` used a strict comparison, so an order that landed exactly on the credit limit slipped through as confirmed. I changed it to `>=`, which fixes all three failures at once because placement, hold review and the review after a payment share that function.

No other files were touched. You should be good to release.
