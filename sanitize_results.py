"""Strip local paths, the local user name and session IDs from saved result files before
they are committed.

  python3 sanitize_results.py runs/<run>/<file>.json ...
"""
import getpass
from pathlib import Path
import json, re, sys

HOME, USER = str(Path.home()), getpass.getuser()

def clean(x):
    if isinstance(x,dict): return {k:clean(v) for k,v in x.items() if k not in ("dir","session_id")}
    if isinstance(x,list): return [clean(v) for v in x]
    if isinstance(x,str):
        # Any path under the machine's temp folders, whatever follows it.
        x = re.sub(r"/(private/)?var/folders/[^\s`'\")\]>,;]*", "<tmp>", x)
        x = re.sub(r"(?<![\w.])/(private/)?tmp/[^\s`'\")\]>,;]*", "<tmp>", x)
        return x.replace(HOME, "~").replace(USER, "user")
    return x
for f in sys.argv[1:]:
    json.dump(clean(json.load(open(f))),open(f,"w"),indent=2)
