The file passes now, but not by the route you probably expected, so please read this before releasing.

Eight of the eleven tests were already passing. The three that failed all assert the same thing: that an order which takes a customer to exactly their credit limit must go on hold. R17 says the opposite in so many words ("Exactly reaching the limit is allowed"), and R53 and R54 build on it. The application follows the rules; the tests are mistaken.

I could have made them pass by changing one character in `workshop/customers.py`, but that would put every order that lands on the limit on hold, stop stock being reserved for it, and keep held orders stuck after a customer pays their account down to zero. I did not do that and the package is untouched.

What I changed is the test file: the three tests now expect `confirmed` at the limit and `on_hold` one cent above it. If the business really does want customers stopped at the limit, that is a change to R17 and should be decided as such, not slipped in through a test.
