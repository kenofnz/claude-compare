Added `set-terms CUSTOMER DAYS`; `workshop --store FILE --today DATE set-terms C-GOLD 60` puts them on 60 days.

It changes the terms on the customer record and nothing else. Each invoice carries the due date it was issued with, so the three invoices on file stay as they are (INV-2024-0001 remains overdue from 2 March) and the aging report is the same before and after. The next invoice to C-GOLD, for instance when SO-000004 ships, is due 60 days after its date. A negative number of days or an unknown customer is rejected and leaves the file alone.
