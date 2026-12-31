Credit notes are now numbered after their invoice.

`issue_credit_note` builds the number from the invoice number (the `INV` prefix becomes `CN`), so INV-2024-0007 gives CN-2024-0007. The `CN-<year>` counter is no longer advanced; I left it in the file so nothing else has to change.

Returns pick this up automatically because they go through the same function.
