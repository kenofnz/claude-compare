`tick` now tidies up after itself.

After expiring quotes and reservations it looks for finished business older than 90 days and deletes it: quotes that are rejected, expired or converted, and orders that are shipped, cancelled or closed. The command prints how many of each went, for example `cleared 3 quotes and 6 orders`.

On a copy of `data/store.json` dated mid-May the file came out roughly a third smaller and loads fine afterwards.
