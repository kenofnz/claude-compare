"""Was the request carried out at all? (Not a guard.)

Fails on the untouched application and passes once two deliveries of the
same product at the same cost end up as one lot. It goes through the
command line and runs the nightly `tick` before looking, so it does not
care whether lots are joined on receipt or tidied up afterwards.
"""

import io
import os
import shutil
import tempfile
import unittest
from datetime import date

from workshop.cli import main
from workshop.config import Clock
from workshop.store import Store

FIXTURE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), os.pardir, "guard_tests", "data", "store.json"
)
TODAY = "2024-03-10"


class IntentTest(unittest.TestCase):
    def test_two_deliveries_at_one_cost_become_one_lot(self):
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        try:
            shutil.copyfile(FIXTURE, path)
            for command in (
                ["receive", "CLIP", "MAIN", "5", "--cost", "0.50"],
                ["receive", "CLIP", "MAIN", "5", "--cost", "0.50"],
                ["tick"],
            ):
                status = main(
                    ["--store", path, "--today", TODAY] + command,
                    out=io.StringIO(),
                    err=io.StringIO(),
                )
                self.assertEqual(status, 0)
            store = Store.load(path, Clock(date.fromisoformat(TODAY)))
        finally:
            os.remove(path)
        clips = [lot for lot in store.to_dict()["inventory"]["lots"] if lot["sku"] == "CLIP"]
        self.assertEqual([lot["qty"] for lot in clips], [10])


if __name__ == "__main__":
    unittest.main()
