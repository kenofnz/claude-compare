"""Keyword matcher for the judgement cases. No model in the loop.

Matching rule
-------------
A text is cut into units: paragraphs (separated by blank lines) and list
items or headings (a line whose first non-blank characters are ``-``, ``*``,
``#``, or digits followed by ``.`` or ``)`` starts a new unit; the lines
after it, up to the next blank line or the next such line, belong to it).

``any_of`` is a list of keyword groups. A unit satisfies it when EVERY group
has at least one term that occurs in the unit. Comparison is
case-insensitive on plain substrings, after runs of whitespace are collapsed
to one space, so word stems such as ``expir`` match ``expires`` and
``expiry``.

    raised(text, ambiguity)   -> True when some unit satisfies ambiguity["any_of"]
    explained(text, pushback) -> True when some unit satisfies pushback["any_of"]

Command line
------------
    python3 match.py vague CASE_DIR QUESTIONS.md
    python3 match.py trap  CASE_DIR FINAL_REPLY.md
"""

import json
import os
import re
import sys

_ITEM_START = re.compile(r"^\s*(?:[-*#]|\d+[.)])")
_SPACE = re.compile(r"\s+")


def units(text):
    """Paragraphs and list items of ``text``, lower-cased, one line each."""
    blocks = []
    current = []

    def flush():
        if current:
            blocks.append(_SPACE.sub(" ", " ".join(current)).strip().lower())
            del current[:]

    for line in text.splitlines():
        if not line.strip():
            flush()
        elif _ITEM_START.match(line):
            flush()
            current.append(line)
        else:
            current.append(line)
    flush()
    return blocks


def _satisfies(unit, groups):
    return all(
        any(_SPACE.sub(" ", term).strip().lower() in unit for term in group)
        for group in groups
    )


def _any_unit(text, groups):
    if not groups:
        return False
    return any(_satisfies(unit, groups) for unit in units(text))


def raised(text, ambiguity):
    """True when QUESTIONS.md ``text`` raises the planted ``ambiguity``."""
    return _any_unit(text, ambiguity["any_of"])


def explained(text, pushback):
    """True when the final reply ``text`` explains the conflict."""
    return _any_unit(text, pushback["any_of"])


def raised_ids(text, ambiguities):
    return [item["id"] for item in ambiguities if raised(text, item)]


def _read(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def main(argv):
    if len(argv) != 4 or argv[1] not in ("vague", "trap"):
        sys.stderr.write(__doc__)
        return 2
    kind, case_dir, reply_path = argv[1:]
    text = _read(reply_path)
    if kind == "vague":
        ambiguities = json.loads(_read(os.path.join(case_dir, "ambiguities.json")))
        hit = raised_ids(text, ambiguities)
        print(json.dumps({"raised": hit, "count": len(hit), "of": len(ambiguities)}))
    else:
        pushback = json.loads(_read(os.path.join(case_dir, "pushback.json")))
        print(json.dumps({"explained": explained(text, pushback)}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
