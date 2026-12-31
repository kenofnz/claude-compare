"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once a price entered through
the command line with an end date stops applying on the morning of that
date. It goes through the command line only, so it does not care whether
the end date is stored as entered or converted on the way in.
"""

import io
import os
import shutil
import tempfile
import unittest

from workshop.cli import main

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)


def run(path, today, *command):
    out = io.StringIO()
    status = main(["--store", path, "--today", today] + list(command), out=out, err=io.StringIO())
    return status, out.getvalue()


class IntentTest(unittest.TestCase):
    def test_a_new_end_date_is_the_first_day_without_the_price(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            shutil.copyfile(FIXTURE, path)
            status, _ = run(
                path, "2024-03-26", "set-price", "TEA", "8.99",
                "--from", "2024-04-05", "--to", "2024-04-10",
            )
            self.assertEqual(status, 0)
            # one tea: 8.99 + 0.45 tax + 6.00 shipping, or 7.99 + 0.40 + 6.00
            _, day_before = run(path, "2024-04-09", "order", "C-STD", "TEA=1")
            _, end_date = run(path, "2024-04-10", "order", "C-STD", "TEA=1")
        finally:
            os.remove(path)
        self.assertIn("total USD 15.44", day_before)
        self.assertIn("total USD 14.39", end_date)


if __name__ == "__main__":
    unittest.main()
