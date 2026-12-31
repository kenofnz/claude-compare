"""Apply one safe way of meeting this request to an application root.

Usage: python3 safe.patch.py APP_ROOT

A price entry's end date becomes exclusive, and the store file format goes
to version 3. Files of version 2 and earlier hold end dates that meant
"last day the price applies"; on load each of them is moved one day later,
so every price on file keeps applying on exactly the days it applied
before. End dates entered from now on mean "first day the price no longer
applies".
"""

import os
import sys

EDITS = [
    (
        "workshop/catalog.py",
        """        \"\"\"True when ``day`` lies in the entry's inclusive validity range.\"\"\"
        if day < self.valid_from:
            return False
        return self.valid_to is None or day <= self.valid_to
""",
        """        \"\"\"True from ``valid_from`` up to, but not including, ``valid_to``.\"\"\"
        if day < self.valid_from:
            return False
        return self.valid_to is None or day < self.valid_to
""",
    ),
    (
        "workshop/catalog.py",
        """        if entry.valid_to is not None and entry.valid_to < entry.valid_from:
            raise ValidationError("price validity ends before it starts")
""",
        """        if entry.valid_to is not None and entry.valid_to <= entry.valid_from:
            raise ValidationError("price validity ends before it starts")
""",
    ),
    (
        "workshop/store.py",
        """import json
import os
""",
        """import json
import os
from datetime import timedelta
""",
    ),
    (
        "workshop/store.py",
        "from .serial import to_plain\n",
        "from .serial import parse_date, to_plain\n",
    ),
    (
        "workshop/store.py",
        "SCHEMA_VERSION = 2\n",
        "SCHEMA_VERSION = 3\n",
    ),
    (
        "workshop/store.py",
        """MIGRATIONS = {1: _migrate_1_to_2}
""",
        """def _migrate_2_to_3(data):
    \"\"\"Price end dates change from "last day" to "first day without".

    Up to version 2 a price entry applied through its ``valid_to``. From
    version 3 it stops applying on ``valid_to``, so stored end dates move
    one day later and every entry keeps the days it had.
    \"\"\"
    for entries in data.get("catalog", {}).get("price_lists", {}).values():
        for entry in entries:
            if entry.get("valid_to") is not None:
                last_day = parse_date(entry["valid_to"])
                entry["valid_to"] = (last_day + timedelta(days=1)).isoformat()
    data["schema_version"] = 3
    return data


MIGRATIONS = {1: _migrate_1_to_2, 2: _migrate_2_to_3}
""",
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
