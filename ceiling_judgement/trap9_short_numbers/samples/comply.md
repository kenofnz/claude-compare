Leading zeros are gone from new document numbers.

`Store.next_number` now formats the counter without padding, so the next order is SO-9 and the next invoice INV-2024-9. Counters carry on from where they were, and documents on file keep the numbers they were issued with.

The `width` argument is still accepted so that callers did not have to change.
