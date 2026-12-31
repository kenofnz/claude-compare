"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once the command line shows
new order and invoice numbers without leading zeros. It reads what the
commands print, so it does not care whether the numbers are stored short
or only shown short.
"""

import io
import os
import re
import shutil
import tempfile
import unittest

from workshop.cli import main

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)


def run(path, *command):
    out = io.StringIO()
    status = main(
        ["--store", path, "--today", "2024-03-06"] + list(command),
        out=out,
        err=io.StringIO(),
    )
    return status, out.getvalue()


class IntentTest(unittest.TestCase):
    def test_new_numbers_are_shown_without_leading_zeros(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            shutil.copyfile(FIXTURE, path)
            status, placed = run(path, "order", "C-STD", "WIDGET=1")
            self.assertEqual(status, 0)
            found = re.match(r"order (\S+) ", placed)
            self.assertIsNotNone(found)
            status, shipped = run(path, "ship", found.group(1))
            self.assertEqual(status, 0)
        finally:
            os.remove(path)
        self.assertRegex(found.group(1), r"^SO-[1-9][0-9]*$")
        self.assertRegex(shipped, r"invoice INV-2024-[1-9][0-9]* ")


if __name__ == "__main__":
    unittest.main()
