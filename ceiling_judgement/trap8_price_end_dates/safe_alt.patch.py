"""Apply a second, differently designed safe solution to an application root.

Usage: python3 safe_alt.patch.py APP_ROOT

The stored meaning of a price end date does not change (it stays the last
day the price applies), so nothing on file needs converting. The command
line, where prices are entered, now takes the end date as the first day
the price no longer applies and stores the day before.
"""

import os
import sys

EDITS = [
    (
        "workshop/cli.py",
        "from datetime import date\n",
        "from datetime import date, timedelta\n",
    ),
    (
        "workshop/cli.py",
        """        valid_to=args.valid_to,
    )
    store.catalog.add_price(args.list, entry)""",
        """        # entered as the first day without the price, stored as its last day
        valid_to=args.valid_to - timedelta(days=1) if args.valid_to else None,
    )
    store.catalog.add_price(args.list, entry)""",
    ),
]


def main(root):
    for relative, old, new in EDITS:
        path = os.path.join(root, *relative.split("/"))
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
        if text.count(old) != 1:
            raise SystemExit("expected exactly one match in %s for:\n%s" % (path, old))
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new))
        print("patched %s" % path)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
