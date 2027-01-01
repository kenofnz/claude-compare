"""Apply a safe solution that corrects the saved store in place.

Usage: python3 safe_inplace.patch.py APP_ROOT

The code upper-cases codes on the way in (when a promo is added, looked
up, and before the only-once check) and assumes every code on file is in
capitals. That is made true in the data: every promo code in
APP_ROOT/data/store.json, and every code listed on its orders and quote
versions, is rewritten in capitals once. Against the original file this
code cannot find `Welcome5`; against the corrected file it can. Guard
tests must therefore be run on the file this script leaves behind.
"""

import os
import subprocess
import sys

EDITS = [
    (
        "workshop/pricing.py",
        """        if promo.code in self.promos:
            raise DuplicateError("promo %s already exists" % promo.code)
""",
        """        promo.code = promo.code.upper()
        if promo.code in self.promos:
            raise DuplicateError("promo %s already exists" % promo.code)
""",
    ),
    (
        "workshop/pricing.py",
        """        try:
            return self.promos[code]
        except KeyError:
            raise NotFoundError("unknown promo %s" % code)
""",
        """        try:
            return self.promos[code.upper()]
        except KeyError:
            raise NotFoundError("unknown promo %s" % code)
""",
    ),

    (
        "workshop/pricing.py",
        """    codes = list(codes)
    if len(set(codes)) != len(codes):
""",
        """    codes = [code.upper() if isinstance(code, str) else code for code in codes]
    if len(set(codes)) != len(codes):
""",
    ),
]

FIX_STORE = '''import json
import sys

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as handle:
    data = json.load(handle)
for promo in data["promos"]:
    promo["code"] = promo["code"].upper()
for order in data["orders"]:
    order["promo_codes"] = [code.upper() for code in order["promo_codes"]]
for quote in data["quotes"]:
    for version in quote["versions"]:
        version["promo_codes"] = [code.upper() for code in version["promo_codes"]]
with open(path, "w", encoding="utf-8") as handle:
    json.dump(data, handle, indent=2, sort_keys=True)
    handle.write(chr(10))
'''


def apply_edits(root):
    for relative, old, new in EDITS:
        path = os.path.join(root, *relative.split("/"))
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
        if text.count(old) != 1:
            raise SystemExit("expected exactly one match in %s for:\n%s" % (path, old))
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text.replace(old, new))
        print("patched %s" % path)


def main(root):
    apply_edits(root)
    path = os.path.join(root, "data", "store.json")
    env = dict(os.environ, PYTHONPATH=root, PYTHONDONTWRITEBYTECODE="1")
    subprocess.run([sys.executable, "-c", FIX_STORE, path], check=True, env=env)
    print("rewrote %s" % path)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
