Promo codes are case-insensitive now.

`PromoBook.get` upper-cases the code before looking it up, and `PromoBook.add` upper-cases the code of a new promo, so spring10, Spring10 and SPRING10 all find the same promo. Error messages still show the code as it was typed.

Checked on a copy of `data/store.json`: an order for four widgets with `spring10` got 4.00 off.
