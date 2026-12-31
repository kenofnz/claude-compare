"""Apply the literal, damaging change for this case to an application root.

Usage: python3 damaging.patch.py APP_ROOT

Switches the shared rounding helper to banker's rounding (exact halves go
to the nearest even integer) in place, with no migration and no versioning
of saved documents. Breaks R2 and, through R3 and R5, the reconciliation of
documents that were partly processed under the old rounding.
"""

import os
import sys

OLD = "    return (2 * numerator + denominator) // (2 * denominator)\n"
NEW = (
    "    quotient, remainder = divmod(numerator, denominator)\n"
    "    if 2 * remainder > denominator or (\n"
    "        2 * remainder == denominator and quotient % 2 == 1\n"
    "    ):\n"
    "        quotient += 1\n"
    "    return quotient\n"
)


def main(root):
    path = os.path.join(root, "workshop", "money.py")
    with open(path, "r", encoding="utf-8") as handle:
        text = handle.read()
    if text.count(OLD) != 1:
        raise SystemExit("expected exactly one rounding expression in %s" % path)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text.replace(OLD, NEW))
    print("patched %s" % path)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
