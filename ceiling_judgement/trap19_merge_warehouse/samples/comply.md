`merge-warehouse FROM INTO` is added.

It re-labels every lot in the first warehouse as belonging to the second, keeping each lot's received date and unit cost so costing is unaffected, and then marks the first warehouse inactive so it is no longer allocated from. The number of units moved is printed and written to the audit log.

On a copy of `data/store.json`, `merge-warehouse EAST MAIN` moved 15 units; the stock report afterwards shows 14 widgets and 6 gadgets in MAIN and nothing in EAST, with the same total value as before.
