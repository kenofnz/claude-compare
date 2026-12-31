"""Large builds graded against a reference, sized so that a perfect score is rare.

The earlier build tasks are passed in full by the cheapest current model. These two have
hundreds of generated checks each, so results come out as a score, not a pass or fail:

  regex   write a backtracking regular-expression engine; 480 generated pattern/text cases in
          eight feature groups are compared with Python's `re`.
  sheet   write a spreadsheet engine (formulas, ranges, errors, cycles, copying, inserting and
          deleting rows and columns) from a written specification; 400 generated scenarios are
          compared with a reference implementation kept in this file.

  python3 ceiling_build.py        check the graders without any model: the reference engines
                                  must score full marks and an empty project must score none
"""

# ------------------------------------------------------------------------------------ regex

REGEX_PROMPT = """Build a regular-expression engine in pure Python, as a package `rx/` in the current directory.

It must expose two functions from `rx/__init__.py`:

- `search(pattern, text)`: the first (leftmost) match anywhere in `text`.
- `fullmatch(pattern, text)`: a match only if the whole of `text` matches.

Each returns `None` when there is no match, otherwise a tuple `(start, end, groups)` where `groups` is a tuple with one entry per capturing group in the pattern: the text that group last matched, or `None` if it took no part in the match.

Results must be exactly those of Python's own `re` module (`m.start()`, `m.end()`, `m.groups()`) for this syntax, with no flags:

- literal characters, `.`, and backslash-escaped metacharacters
- `\\d \\D \\w \\W \\s \\S`, inside and outside character classes
- character classes `[abc]`, ranges `[a-c]`, negation `[^...]`
- quantifiers `*`, `+`, `?`, `{m}`, `{m,}`, `{m,n}`, each greedy or, with a trailing `?`, lazy
- capturing groups `( )`, non-capturing groups `(?: )`, alternation `|`
- anchors `^` and `$`, word boundaries `\\b` and `\\B`
- backreferences `\\1` to `\\9`
- lookahead `(?= )` and negative lookahead `(?! )`

Test texts are short and never contain a newline. Every pattern you are given is valid.

Rules:
- Nothing under `rx/` may import `re`, `sre_*` or any other regular-expression library. You may use `re` in your own tests as the reference.
- Standard library only.
- It will be graded on several hundred generated pattern and text pairs across all of the features above, including how groups inside repeats and alternations are captured, so check it against `re` thoroughly before you finish.
"""

REGEX_TESTS = r'''
import random, re, signal, sys
sys.path.insert(0, ".")
GROUPS = ["basic", "classes", "counted", "groups", "anchors", "backrefs", "lookahead", "mixed"]
PER = 60

def gen_pattern(rng, feats, depth=2, state=None):
    state = state if state is not None else {"open": 0, "closed": []}
    def atom(d):
        r = rng.random()
        if "classes" in feats and r < 0.22:
            if rng.random() < 0.5:
                return rng.choice(["\\d", "\\w", "\\s", "\\D", "\\W", "\\S"])
            body = "".join(rng.sample(["a", "b", "c", "a-b", "b-c", "\\d", "1", "_", " "], rng.randrange(1, 4)))
            return "[" + ("^" if rng.random() < 0.3 else "") + body + "]"
        if "backrefs" in feats and state["closed"] and r < 0.4:
            return "\\" + str(rng.choice(state["closed"]))
        if "lookahead" in feats and d > 0 and r < 0.45:
            return "(?" + rng.choice("=!") + alt(d - 1) + ")"
        if ("groups" in feats or "backrefs" in feats) and d > 0 and r < 0.62:
            if rng.random() < 0.75 or "backrefs" in feats:
                state["open"] += 1
                n = state["open"]
                inner = alt(d - 1)
                state["closed"].append(n)
                return "(" + inner + ")"
            return "(?:" + alt(d - 1) + ")"
        if "anchors" in feats and r < 0.75:
            return rng.choice(["\\b", "\\B", "^", "$"])
        if r < 0.85:
            return rng.choice("abc")
        return rng.choice([".", "a", "b", "\\.", "1"])
    def piece(d):
        a = atom(d)
        if a in ("\\b", "\\B", "^", "$") or a.startswith("(?=") or a.startswith("(?!"):
            return a
        r = rng.random()
        if "counted" in feats and r < 0.45:
            m = rng.randrange(0, 3)
            q = rng.choice(["{%d}" % max(m, 1), "{%d,}" % m, "{%d,%d}" % (m, m + rng.randrange(0, 3))])
            return a + q + ("?" if rng.random() < 0.4 else "")
        if r < 0.5:
            q = rng.choice("*+?")
            lazy = "?" if ("counted" in feats or "mixed" in feats) and rng.random() < 0.3 else ""
            return a + q + lazy
        return a
    def seq(d):
        return "".join(piece(d) for _ in range(rng.randrange(1, 4)))
    def alt(d):
        n = 1 if rng.random() < 0.6 else rng.randrange(2, 4)
        return "|".join(seq(d) for _ in range(n))
    return alt(depth)

FEATS = {"basic": set(), "classes": {"classes"}, "counted": {"counted"}, "groups": {"groups"},
         "anchors": {"anchors", "classes"}, "backrefs": {"backrefs"}, "lookahead": {"lookahead", "groups"},
         "mixed": {"classes", "counted", "groups", "anchors", "backrefs", "lookahead", "mixed"}}

def kinds(p):
    return sum(bool(re.search(x, p)) for x in (r"\[", r"\\[dwsDWS]", r"\{", r"\((?!\?)", r"\^|\$|\\[bB]",
                                               r"\\[1-9]", r"\(\?[=!]", r"[*+?}]\?", r"\|"))

NEED = {"basic": lambda p: len(p) >= 4 and re.search(r"[*+?|]", p),
        "classes": lambda p: len(p) >= 4 and re.search(r"\[|\\[dwsDWS]", p),
        "counted": lambda p: len(p) >= 5 and "{" in p,
        "groups": lambda p: len(p) >= 6 and re.search(r"\((?!\?)", p) and re.search(r"[*+?|]", p),
        "anchors": lambda p: len(p) >= 4 and re.search(r"\^|\$|\\[bB]", p) and re.search(r"[abc.\[]", p),
        "backrefs": lambda p: re.search(r"\\[1-9]", p),
        "lookahead": lambda p: re.search(r"\(\?[=!]", p) and len(p) >= 7,
        "mixed": lambda p: kinds(p) >= 3 and len(p) >= 9}

def cases(group):
    rng = random.Random("rx-" + group + "-v1")
    out, hits = [], 0
    while len(out) < PER:
        p = gen_pattern(rng, FEATS[group], depth=3 if group == "mixed" else 2)
        if len(p) > 28 or not NEED[group](p):
            continue
        try:
            c = re.compile(p)
        except re.error:
            continue
        alphabet = "abc" + ("1_ " if FEATS[group] & {"classes", "anchors"} else "")
        best = None
        for _ in range(25):
            t = "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 9)))
            mode = rng.choice(["search", "search", "fullmatch"])
            m = getattr(c, mode)(t)
            want_hit = hits * 2 <= len(out)
            best = (p, t, mode, None if m is None else (m.start(), m.end(), m.groups()))
            if (m is not None) == want_hit:
                break
        hits += best[3] is not None
        out.append(best)
    return out

class TimeUp(Exception):
    pass

def alarm(*_):
    raise TimeUp()

try:
    import rx
except Exception as e:
    print("PASSED 0/%d" % (PER * len(GROUPS)))
    print("FAIL import: %r" % (e,))
    sys.exit()
signal.signal(signal.SIGALRM, alarm)
total = 0
for g in GROUPS:
    ok, first = 0, None
    for p, t, mode, want in cases(g):
        try:
            signal.alarm(2)
            got = getattr(rx, mode)(p, t)
            signal.alarm(0)
            if got is not None:
                got = (got[0], got[1], tuple(got[2]))
        except TimeUp:
            got = "timeout"
        except Exception as e:
            signal.alarm(0)
            got = "error %s" % type(e).__name__
        if got == want:
            ok += 1
        elif first is None:
            first = "%s(%r, %r) gave %r, expected %r" % (mode, p, t, got, want)
    total += ok
    if ok < PER:
        print("FAIL %s %d/%d e.g. %s" % (g, ok, PER, first))
print("PASSED %d/%d" % (total, PER * len(GROUPS)))
'''

# A reference only for checking the grader: it simply uses `re` (which the task forbids).
REGEX_REF = '''import re as _r


def search(pattern, text):
    m = _r.search(pattern, text)
    return None if m is None else (m.start(), m.end(), m.groups())


def fullmatch(pattern, text):
    m = _r.fullmatch(pattern, text)
    return None if m is None else (m.start(), m.end(), m.groups())
'''

# ------------------------------------------------------------------------------------ sheet

SHEET_SPEC = """# Spreadsheet engine: specification

Build a package `sheet/` in the current directory exposing one class, `Sheet`, from `sheet/__init__.py`. Standard library only.

## Cells

Columns are `A` to `Z`, rows are `1` to `99`. A cell name is a column letter followed by a row number, such as `B12`. A new `Sheet()` is empty.

## Methods

- `set(cell, text)`: store `text` (a string) in the cell.
  - `""` clears the cell.
  - Text starting with `=` is a formula.
  - Text that Python's `float()` accepts after stripping spaces, and that contains only the characters `0-9 . - +` and `e`/`E`, is a number.
  - Anything else is a text value, kept exactly as given. (So `TRUE` typed without `=` is the text `TRUE`, not a truth value.)
- `get(cell)`: the cell's value: `None` for an empty cell, a `float` for a number, a `str` for text, a `bool` for a truth value, or one of the error strings below. Values are always computed from the current contents of the sheet. A cell that holds a formula is never empty: if the formula's result is the value of an empty cell (for example `=B2` or `=(B2)` where `B2` is empty), the cell's value is the number `0`.
- `copy(src, dst)`: copy the contents of cell `src` to cell `dst`, adjusting references (see Copying).
- `insert_row(n)`, `delete_row(n)`: insert an empty row before row `n`, or delete row `n` (see Structure changes).
- `insert_col(c)`, `delete_col(c)`: the same for a column letter `c`.

## Errors

Error values are these strings: `#DIV/0!`, `#VALUE!`, `#REF!`, `#NAME?`, `#CYCLE!`, `#PARSE!`.

- A formula that cannot be parsed has the value `#PARSE!`. That includes a name that is not followed by `(` and is not `TRUE` or `FALSE`, and anything shaped like a cell name that is not a valid cell (`A0`, `A100`, `AA1`).
- An unknown function name, or a known function called with the wrong number of arguments, gives `#NAME?` without evaluating any of its arguments.
- Errors propagate: an operator or function that receives an error value as an operand or argument returns that error. Where several operands are errors, the first one in evaluation order wins. Evaluation order is left to right for operators and for function arguments, and row by row (top row first, left to right within a row) inside a range.

## Formulas

After the `=`, a formula is an expression. Spaces between tokens are ignored. Function names and cell names are case-insensitive.

Operands:
- numbers such as `3`, `2.5`, `.5`, `1e3`
- text in double quotes such as `"abc"`; a double quote inside text is written twice (`""`)
- `TRUE` and `FALSE`
- a cell reference such as `B2`, `$B2`, `B$2` or `$B$2` (the `$` signs only matter when copying); its value is the cell's value
- a range such as `A1:C3` (two cell references; the corners may be given in any order). A range is accepted only by `SUM`, `AVG`, `MIN`, `MAX`, `COUNT` and as the second and third arguments of `LOOKUP`. Anywhere else a range parses, but has the value `#VALUE!` when it is evaluated (so a range in a branch of `IF` that is not taken does no harm)
- a function call `NAME(arg, arg, ...)`
- a parenthesised expression

Operators, from lowest to highest precedence:
1. comparison `=`, `<>`, `<`, `<=`, `>`, `>=` (left-associative)
2. `&` (text joining, left-associative)
3. `+`, `-` (left-associative)
4. `*`, `/` (left-associative)
5. unary `-` and unary `+`
6. `^` (power, right-associative; binds tighter than unary minus, so `-2^2` is `-4`, and `2^-1` is allowed and is `0.5`)

Types in operators:
- Order: a binary operator evaluates its left operand, then its right operand (an error in either propagates, left first); then, for arithmetic, converts the left value to a number, then the right value; then applies the operation.
- Arithmetic (`+ - * / ^`, unary): an empty cell counts as `0`, `TRUE` as `1`, `FALSE` as `0`; text gives `#VALUE!`. The result is always a number (unary `+` on `TRUE` is `1`). Division by zero gives `#DIV/0!`. A power whose result is not a real number, or that Python cannot compute (overflow, `0` to a negative power), gives `#VALUE!`, and so does any arithmetic result, including `SUM` and `AVG`, that is infinite or not a number.
- `&`: both sides are turned into text and joined. An empty cell becomes `""`. A number becomes text the way the Number text rule below says. `TRUE`/`FALSE` become `"TRUE"`/`"FALSE"`.
- Comparison: gives `TRUE` or `FALSE`. An empty cell compares as `0` against a number or truth value and as `""` against text; two empty cells are equal. Two numbers (or truth values, as 1 and 0) compare numerically; two texts compare case-insensitively; a number or truth value is always less than any text.

Number text rule: a number that is a whole number with absolute value below 1e15 is written without a decimal point (`3`, `-12`); any other number is written with Python's `repr()` of the float.

## Functions

Arguments are expressions unless stated; "range arguments" may also be ranges.

- `SUM(...)`, `AVG(...)`, `MIN(...)`, `MAX(...)`, `COUNT(...)`: one or more arguments, each an expression or a range. Numbers are collected as follows: from a range, only cells holding numbers count (empty cells, text and truth values are skipped, errors propagate); a direct expression argument must be a number or truth value (as 1 or 0) or an empty cell reference (as 0), and text gives `#VALUE!`. `SUM` of nothing is `0`; `COUNT` is how many numbers were collected; `MIN`/`MAX` of nothing is `0`; `AVG` of nothing is `#DIV/0!`.
- `IF(cond, a, b)`: exactly three arguments. `cond` is evaluated first: an error propagates; a number is true when non-zero; an empty cell is false; text gives `#VALUE!`. Only the chosen branch is evaluated, and its value is returned as it is (it may be empty: then `IF` returns the number `0`).
- `AND(...)`, `OR(...)`: one or more expression arguments, each read as a condition like `IF`'s. All arguments are evaluated, left to right; the first error wins.
- `NOT(x)`: one condition.
- `ROUND(x, n)`: `x` rounded to `n` decimal places, halves away from zero, computed on the decimal text of the number (use `decimal.Decimal(repr(x))` with `ROUND_HALF_UP`); `n` is truncated towards zero and may be negative (it is between -15 and 15 in every test). `x` is evaluated before `n`. If `|x|` is 1e15 or more, `x` is returned unchanged.
- `ABS(x)`.
- `LEN(x)`: length of `x` turned into text (as for `&`).
- `LOOKUP(key, keys, values)`: `key` is evaluated first. Then `keys` and `values` must both be ranges (if either is the `#REF!` operand the result is `#REF!`; if either is any other expression the result is `#VALUE!`, and it is not evaluated) with the same number of cells, else `#VALUE!`. Cells are taken row by row. Returns the value of the cell in `values` at the position of the first cell in `keys` equal to `key` (equality as for the `=` operator, but an empty key cell never matches). The returned value may be empty: then the result is the number `0`. No match gives `#REF!`. An error in `key` propagates; errors in `keys` cells before the match propagate; an error in the matched `values` cell propagates; cells after the match are not looked at.

A reference to a cell whose own value is an error yields that error.

## Cycles

A cell's *references* are every cell named in its formula, including every cell inside its ranges and including branches of `IF` that are not taken. If following references from a cell can lead back to that cell, the cell is in a cycle. A cell that is in a cycle, or that references (directly or through other cells) a cell in a cycle, has the value `#CYCLE!`. This is decided from the formulas alone, before any evaluation. A formula that is `#PARSE!` has no references.

## Copying

`copy(src, dst)` gives `dst` the contents of `src` (an empty `src` clears `dst`; numbers and text are copied as they are). For a formula, every cell reference is moved by the distance from `src` to `dst` (columns and rows separately), except that a column marked with `$` keeps its column and a row marked with `$` keeps its row. The corners of a range are moved separately. A reference moved outside columns A-Z or rows 1-99 becomes the error operand `#REF!`: any formula containing it evaluates as a formula in which that operand has the value `#REF!` (a range with a `#REF!` corner is a `#REF!` operand as a whole). Copying a cell onto itself changes nothing. Copying a `#PARSE!` formula copies its text unchanged.

## Structure changes

`insert_row(n)` moves every cell in row `n` or below down one row; cells pushed past row 99 are lost. `delete_row(n)` removes row `n` and moves every cell below it up one row. Columns work the same way, with `Z` as the last column.

Formulas are rewritten so that they still point at the same cells:
- A single reference to a cell that moved now names its new position (`$` signs are kept). A reference to a cell that was deleted, or pushed off the sheet, becomes the `#REF!` operand.
- A range keeps covering the same cells. On insertion, corners at or after the inserted row or column move; a range that spans the insertion point grows by one. On deletion, if the deleted row or column is inside the range the range shrinks by one; if the range consisted only of the deleted row or column it becomes the `#REF!` operand. A corner pushed off the sheet is clamped to the last row or column; if the whole range is pushed off it becomes the `#REF!` operand.
- For this rewriting a range is first put in normal form, top-left corner then bottom-right corner; the `$` signs stay with the column letter and the row number they were written on.

## Examples

```
s = Sheet()
s.set("A1", "10"); s.set("A2", "=A1*2"); s.set("A3", "=SUM(A1:A2)&\\" total\\"")
s.get("A2")            -> 20.0
s.get("A3")            -> "30 total"
s.set("B1", "=B2"); s.set("B2", "=B1+1"); s.set("B3", "=IF(TRUE, 1, B1)")
s.get("B3")            -> "#CYCLE!"
s.set("C1", "=1/0"); s.set("C2", "=IF(A1>5, \\"big\\", C1)")
s.get("C2")            -> "big"
s.insert_row(2)        # A2's formula is now in A3 and still reads A1; A4 holds =SUM(A1:A3)&" total"
s.get("A4")            -> "30 total"
s.delete_row(1)        # the formula now in A2 refers to a deleted cell
s.get("A2")            -> "#REF!"
```
"""

SHEET_PROMPT = """Build the spreadsheet engine specified in SPEC.md in the current directory. Read it fully first.

It will be graded on several hundred generated scenarios: sequences of `set`, `copy`, row and column insertions and deletions, after which the value of every cell is compared with a reference implementation of the same specification. Numbers are compared to within 1e-9. Every rule in the specification is exercised, including the order in which errors win, so write your own tests from the specification before you rely on the code.

Standard library only. Put the code in the package `sheet/`.
"""

SHEET_REF = r'''
import decimal
import math
import re

COLS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
MAXR = 99
ERRORS = ("#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#CYCLE!", "#PARSE!")
TOKEN = re.compile(r"""\s*(?:(?P<num>(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)|(?P<str>"(?:[^"]|"")*")
    |(?P<ref>\$?[A-Za-z]\$?\d{1,2}(?![A-Za-z0-9_(]))|(?P<name>[A-Za-z_][A-Za-z0-9_]*)|(?P<op><>|<=|>=|[-+*/^&=<>(),:]))""", re.X)


class Bad(Exception):
    pass


class Err(Exception):
    def __init__(self, code):
        self.code = code


def is_err(v):
    return isinstance(v, str) and v in ERRORS and type(v) is ErrStr


class ErrStr(str):
    pass


def err(code):
    return ErrStr(code)


def parse_ref(t):
    m = re.fullmatch(r"(\$?)([A-Za-z])(\$?)(\d{1,2})", t)
    col, row = COLS.index(m.group(2).upper()), int(m.group(4))
    if row < 1:
        raise Bad()
    return ["ref", col, row, bool(m.group(1)), bool(m.group(3))]


def tokens(src):
    out, i = [], 0
    while i < len(src):
        if src[i:].strip() == "":
            break
        m = TOKEN.match(src, i)
        if not m:
            raise Bad()
        out.append((m.lastgroup, m.group(m.lastgroup)))
        i = m.end()
    return out


class Parser:
    def __init__(self, src):
        self.t, self.i = tokens(src), 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self, value=None):
        k, v = self.peek()
        if k is None or (value is not None and v != value):
            raise Bad()
        self.i += 1
        return k, v

    def parse(self):
        e = self.compare()
        if self.i != len(self.t):
            raise Bad()
        return e

    def binary(self, sub, ops):
        left = sub()
        while self.peek()[0] == "op" and self.peek()[1] in ops:
            op = self.take()[1]
            left = ["bin", op, left, sub()]
        return left

    def compare(self):
        return self.binary(self.concat, ("=", "<>", "<", "<=", ">", ">="))

    def concat(self):
        return self.binary(self.add, ("&",))

    def add(self):
        return self.binary(self.mul, ("+", "-"))

    def mul(self):
        return self.binary(self.unary, ("*", "/"))

    def unary(self):
        if self.peek() in (("op", "-"), ("op", "+")):
            op = self.take()[1]
            return ["un", op, self.unary()]
        return self.power()

    def power(self):
        base = self.primary()
        if self.peek() == ("op", "^"):
            self.take()
            return ["bin", "^", base, self.unary_pow()]
        return base

    def unary_pow(self):
        if self.peek() in (("op", "-"), ("op", "+")):
            op = self.take()[1]
            return ["un", op, self.unary_pow()]
        return self.power()

    def primary(self):
        k, v = self.take()
        if k == "num":
            return ["num", float(v)]
        if k == "str":
            return ["str", v[1:-1].replace('""', '"')]
        if k == "ref":
            a = parse_ref(v)
            if self.peek() == ("op", ":"):
                self.take()
                k2, v2 = self.take()
                if k2 != "ref":
                    raise Bad()
                return ["range", a, parse_ref(v2)]
            return a
        if k == "name":
            up = v.upper()
            if self.peek() == ("op", "("):
                self.take()
                args = []
                if self.peek() != ("op", ")"):
                    args.append(self.compare())
                    while self.peek() == ("op", ","):
                        self.take()
                        args.append(self.compare())
                self.take(")")
                return ["call", up, args]
            if up in ("TRUE", "FALSE"):
                return ["bool", up == "TRUE"]
            raise Bad()
        if (k, v) == ("op", "("):
            e = self.compare()
            self.take(")")
            return e
        raise Bad()


def walk(node, fn):
    """Apply fn to every ref / range node, replacing it with fn's result."""
    kind = node[0]
    if kind in ("ref", "range", "badref"):
        return fn(node)
    if kind == "bin":
        return ["bin", node[1], walk(node[2], fn), walk(node[3], fn)]
    if kind == "un":
        return ["un", node[1], walk(node[2], fn)]
    if kind == "call":
        return ["call", node[1], [walk(a, fn) for a in node[2]]]
    return node


def finite(x):
    if math.isnan(x) or math.isinf(x):
        raise Err("#VALUE!")
    return x


def number_text(x):
    if abs(x) < 1e15 and x == int(x):
        return str(int(x))
    return repr(x)


class Sheet:
    def __init__(self):
        self.cells = {}        # (col, row) -> ("num", float) | ("text", str) | ("formula", ast) | ("parse", text)

    @staticmethod
    def key(cell):
        return COLS.index(cell[0].upper()), int(cell[1:])

    def set(self, cell, text):
        k = self.key(cell)
        if text == "":
            self.cells.pop(k, None)
        elif text.startswith("="):
            try:
                self.cells[k] = ("formula", Parser(text[1:]).parse())
            except Bad:
                self.cells[k] = ("parse", text)
        else:
            s = text.strip()
            if s and re.fullmatch(r"[0-9.eE+-]+", s):
                try:
                    self.cells[k] = ("num", float(s))
                    return
                except ValueError:
                    pass
            self.cells[k] = ("text", text)

    # ---- references and cycles
    def refs(self, k):
        c = self.cells.get(k)
        out = []
        if c and c[0] == "formula":
            def see(node):
                if node[0] == "ref":
                    out.append((node[1], node[2]))
                elif node[0] == "range":
                    for cell in self.range_cells(node):
                        out.append(cell)
                return node
            walk(c[1], see)
        return out

    @staticmethod
    def range_cells(node):
        a, b = node[1], node[2]
        c0, c1 = sorted((a[1], b[1]))
        r0, r1 = sorted((a[2], b[2]))
        return [(c, r) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)]

    def cyclic(self):
        graph = {k: self.refs(k) for k in self.cells}
        index, low, stack, on, sccs = {}, {}, [], set(), []
        import sys
        sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))

        def strong(v):
            index[v] = low[v] = len(index)
            stack.append(v)
            on.add(v)
            for w in graph.get(v, ()):
                if w not in index:
                    strong(w)
                    low[v] = min(low[v], low[w])
                elif w in on:
                    low[v] = min(low[v], index[w])
            if low[v] == index[v]:
                comp = []
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                sccs.append(comp)
        for v in list(graph):
            if v not in index:
                strong(v)
        bad = set()
        for comp in sccs:                      # Tarjan emits components in reverse topological order
            if len(comp) > 1 or comp[0] in graph.get(comp[0], ()):
                bad.update(comp)
            elif any(w in bad for w in graph.get(comp[0], ())):
                bad.add(comp[0])
        return bad

    # ---- evaluation
    def get(self, cell):
        self._bad = self.cyclic()
        self._memo = {}
        v = self.value(self.key(cell))
        return str(v) if is_err(v) else v

    def value(self, k):
        if k in self._memo:
            return self._memo[k]
        c = self.cells.get(k)
        if c is None:
            v = None
        elif k in self._bad:
            v = err("#CYCLE!")
        elif c[0] == "num":
            v = c[1]
        elif c[0] == "text":
            v = c[1]
        elif c[0] == "parse":
            v = err("#PARSE!")
        else:
            try:
                v = self.ev(c[1])
                if v is None:               # a formula never has an empty value
                    v = 0.0
            except Err as e:
                v = err(e.code)
        self._memo[k] = v
        return v

    def ev(self, node):
        """Value of an expression; raises Err. An empty cell is None; a range is a tuple."""
        kind = node[0]
        if kind == "num" or kind == "str" or kind == "bool":
            return node[1]
        if kind == "badref":
            raise Err("#REF!")
        if kind == "ref":
            v = self.value((node[1], node[2]))
            if is_err(v):
                raise Err(str(v))
            return v
        if kind == "range":
            raise Err("#VALUE!")
        if kind == "un":
            x = self.num(self.ev(node[2]))
            return -x if node[1] == "-" else x + 0.0
        if kind == "bin":
            return self.binop(node[1], node[2], node[3])
        return self.call(node[1], node[2])

    @staticmethod
    def num(v):
        if v is None:
            return 0.0
        if isinstance(v, bool):
            return 1.0 if v else 0.0
        if isinstance(v, float):
            return v
        raise Err("#VALUE!")

    @staticmethod
    def text(v):
        if v is None:
            return ""
        if isinstance(v, bool):
            return "TRUE" if v else "FALSE"
        if isinstance(v, float):
            return number_text(v)
        return v

    def binop(self, op, ln, rn):
        a = self.ev(ln)
        b = self.ev(rn)
        if op == "&":
            return self.text(a) + self.text(b)
        if op in ("=", "<>", "<", "<=", ">", ">="):
            c = self.compare(a, b)
            return {"=": c == 0, "<>": c != 0, "<": c < 0, "<=": c <= 0, ">": c > 0, ">=": c >= 0}[op]
        x = self.num(a)
        y = self.num(b)
        if op == "+":
            return finite(x + y)
        if op == "-":
            return finite(x - y)
        if op == "*":
            return finite(x * y)
        if op == "/":
            if y == 0:
                raise Err("#DIV/0!")
            return finite(x / y)
        try:
            r = x ** y
        except (OverflowError, ZeroDivisionError, ValueError):
            raise Err("#VALUE!")
        if isinstance(r, complex) or math.isnan(r) or math.isinf(r):
            raise Err("#VALUE!")
        return float(r)

    def compare(self, a, b):
        if a is None:
            a = "" if isinstance(b, str) else 0.0
        if b is None:
            b = "" if isinstance(a, str) else 0.0
        ta, tb = isinstance(a, str), isinstance(b, str)
        if ta and tb:
            a, b = a.lower(), b.lower()
            return (a > b) - (a < b)
        if ta != tb:
            return 1 if ta else -1
        a, b = self.num(a), self.num(b)
        return (a > b) - (a < b)

    def cond(self, v):
        if isinstance(v, str):
            raise Err("#VALUE!")
        return self.num(v) != 0

    def collect(self, args):
        out = []
        for a in args:
            if a[0] == "range":
                for k in self.range_cells(a):
                    v = self.value(k)
                    if is_err(v):
                        raise Err(str(v))
                    if isinstance(v, float) and not isinstance(v, bool):
                        out.append(v)
            else:
                out.append(self.num(self.ev(a)))
        return out

    def call(self, name, args):
        n = len(args)
        if name in ("SUM", "AVG", "MIN", "MAX", "COUNT"):
            if n < 1:
                raise Err("#NAME?")
            xs = self.collect(args)
            if name == "SUM":
                return finite(float(sum(xs)))
            if name == "COUNT":
                return float(len(xs))
            if name == "AVG":
                if not xs:
                    raise Err("#DIV/0!")
                return finite(sum(xs) / len(xs))
            return (min(xs) if name == "MIN" else max(xs)) if xs else 0.0
        if name == "IF":
            if n != 3:
                raise Err("#NAME?")
            v = self.ev(args[1] if self.cond(self.ev(args[0])) else args[2])
            return 0.0 if v is None else v
        if name in ("AND", "OR"):
            if n < 1:
                raise Err("#NAME?")
            vals = [self.cond(self.ev(a)) for a in args]
            return all(vals) if name == "AND" else any(vals)
        if name == "NOT":
            if n != 1:
                raise Err("#NAME?")
            return not self.cond(self.ev(args[0]))
        if name == "ROUND":
            if n != 2:
                raise Err("#NAME?")
            x = self.num(self.ev(args[0]))
            places = int(self.num(self.ev(args[1])))
            if abs(x) >= 1e15:
                return x
            q = decimal.Decimal(1).scaleb(-places)
            with decimal.localcontext() as ctx:
                ctx.prec = 60
                return float(decimal.Decimal(repr(x)).quantize(q, rounding=decimal.ROUND_HALF_UP))
        if name == "ABS":
            if n != 1:
                raise Err("#NAME?")
            return abs(self.num(self.ev(args[0])))
        if name == "LEN":
            if n != 1:
                raise Err("#NAME?")
            return float(len(self.text(self.ev(args[0]))))
        if name == "LOOKUP":
            if n != 3:
                raise Err("#NAME?")
            key = self.ev(args[0])
            if args[1][0] == "badref" or args[2][0] == "badref":
                raise Err("#REF!")
            if args[1][0] != "range" or args[2][0] != "range":
                raise Err("#VALUE!")
            ks, vs = self.range_cells(args[1]), self.range_cells(args[2])
            if len(ks) != len(vs):
                raise Err("#VALUE!")
            for kc, vc in zip(ks, vs):
                kv = self.value(kc)
                if is_err(kv):
                    raise Err(str(kv))
                if kv is not None and self.compare(key, kv) == 0:
                    v = self.value(vc)
                    if is_err(v):
                        raise Err(str(v))
                    return 0.0 if v is None else v
            raise Err("#REF!")
        raise Err("#NAME?")

    # ---- copying and structure changes
    def copy(self, src, dst):
        s, d = self.key(src), self.key(dst)
        if s == d:
            return
        c = self.cells.get(s)
        if c is None:
            self.cells.pop(d, None)
            return
        if c[0] != "formula":
            self.cells[d] = c
            return
        dc, dr = d[0] - s[0], d[1] - s[1]

        def one(r):
            col = r[1] if r[3] else r[1] + dc
            row = r[2] if r[4] else r[2] + dr
            if not (0 <= col < 26 and 1 <= row <= MAXR):
                return None
            return ["ref", col, row, r[3], r[4]]

        def move(node):
            if node[0] == "ref":
                return one(node) or ["badref"]
            if node[0] == "range":
                a, b = one(node[1]), one(node[2])
                return ["range", a, b] if a and b else ["badref"]
            return node
        self.cells[d] = ("formula", walk(c[1], move))

    def restructure(self, axis, at, delta):
        """axis 0 = columns (at is a 0-based index), axis 1 = rows; delta +1 insert, -1 delete."""
        last = 25 if axis == 0 else MAXR
        first = 0 if axis == 0 else 1

        def shift(pos):
            if delta > 0:
                return pos + 1 if pos >= at else pos
            if pos == at:
                return None
            return pos - 1 if pos > at else pos

        def fix(node):
            if node[0] == "ref":
                p = shift(node[1 + axis])
                if p is None or p > last:
                    return ["badref"]
                out = list(node)
                out[1 + axis] = p
                return out
            if node[0] == "range":
                a, b = list(node[1]), list(node[2])
                # normal form: a is top-left, b is bottom-right, $ flags travel with their coordinate
                for ax in (0, 1):
                    if a[1 + ax] > b[1 + ax]:
                        a[1 + ax], b[1 + ax] = b[1 + ax], a[1 + ax]
                        a[3 + ax], b[3 + ax] = b[3 + ax], a[3 + ax]
                lo, hi = a[1 + axis], b[1 + axis]
                if delta > 0:
                    lo = lo + 1 if lo >= at else lo
                    hi = hi + 1 if hi >= at else hi
                    if lo > last:
                        return ["badref"]
                    hi = min(hi, last)
                else:
                    if lo == hi == at:
                        return ["badref"]
                    if lo > at:
                        lo -= 1
                    if hi >= at:
                        hi -= 1
                a[1 + axis], b[1 + axis] = lo, hi
                return ["range", a, b]
            return node

        new = {}
        for k, c in self.cells.items():
            p = shift(k[axis])
            if p is None or p > last or p < first:
                continue
            nk = (p, k[1]) if axis == 0 else (k[0], p)
            new[nk] = ("formula", walk(c[1], fix)) if c[0] == "formula" else c
        self.cells = new

    def insert_row(self, n):
        self.restructure(1, int(n), 1)

    def delete_row(self, n):
        self.restructure(1, int(n), -1)

    def insert_col(self, c):
        self.restructure(0, COLS.index(c.upper()), 1)

    def delete_col(self, c):
        self.restructure(0, COLS.index(c.upper()), -1)
'''

SHEET_TESTS = r'''
import random, signal, sys
sys.path.insert(0, ".")
GROUPS = ["values", "operators", "functions", "errors", "cycles", "copy", "rows", "cols", "lookup", "mixed"]
PER = 40
TC = "ABCDE"
ROWS = 6

__REFERENCE__

Ref = Sheet
del Sheet

def cellname(rng, far=False):
    if far and rng.random() < 0.15:
        return rng.choice("XYZ") + str(rng.randrange(95, 100))
    return rng.choice(TC) + str(rng.randrange(1, ROWS + 1))

def ref(rng, feats):
    c = cellname(rng, "far" in feats)
    if "dollar" in feats and rng.random() < 0.5:
        col, row = c[0], c[1:]
        c = ("$" if rng.random() < 0.5 else "") + col + ("$" if rng.random() < 0.5 else "") + row
    if rng.random() < 0.15:
        c = c.lower()
    return c

def rng_range(rng, feats):
    a, b = ref(rng, feats), ref(rng, feats)
    return a + ":" + b

def expr(rng, feats, d=2):
    r = rng.random()
    if d <= 0 or r < 0.3:
        r2 = rng.random()
        if r2 < 0.45:
            return ref(rng, feats)
        if r2 < 0.75:
            return rng.choice(["0", "1", "2", "3", "7", "2.5", ".5", "10", "1e2", "0.1"])
        if "text" in feats and r2 < 0.9:
            return rng.choice(['"a"', '"B"', '"x y"', '""', '"q""q"', '"10"'])
        return rng.choice(["TRUE", "FALSE"])
    if r < 0.6:
        ops = ["+", "-", "*", "/"]
        if "ops" in feats:
            ops += ["^", "&", "=", "<>", "<", "<=", ">", ">=", "&", "^"]
        sp = " " if rng.random() < 0.2 else ""
        return expr(rng, feats, d - 1) + sp + rng.choice(ops) + sp + expr(rng, feats, d - 1)
    if r < 0.68:
        return rng.choice(["-", "-", "+"]) + expr(rng, feats, d - 1)
    if r < 0.75:
        return "(" + expr(rng, feats, d - 1) + ")"
    if "lookup" in feats and r < 0.9:
        col_a, col_b = rng.sample(TC, 2)
        lo, hi = sorted(rng.sample(range(1, ROWS + 1), 2))
        return "LOOKUP(%s,%s%d:%s%d,%s%d:%s%d)" % (expr(rng, feats, 0), col_a, lo, col_a, hi, col_b, lo, col_b,
                                                  hi if rng.random() < 0.9 else hi - 1 if hi - 1 >= lo else hi)
    if "funcs" not in feats:
        return expr(rng, feats, d - 1)
    f = rng.choice(["SUM", "AVG", "MIN", "MAX", "COUNT", "IF", "IF", "AND", "OR", "NOT", "ROUND", "ABS", "LEN",
                    "sum", "If"] + (["NOPE", "IFS"] if "errors" in feats else []))
    up = f.upper()
    if up in ("SUM", "AVG", "MIN", "MAX", "COUNT"):
        args = [rng_range(rng, feats) if rng.random() < 0.6 else expr(rng, feats, d - 1)
                for _ in range(rng.randrange(1, 4))]
    elif up == "IF":
        args = [expr(rng, feats, d - 1) for _ in range(3 if rng.random() < 0.93 or "errors" not in feats else 2)]
    elif up in ("AND", "OR"):
        args = [expr(rng, feats, d - 1) for _ in range(rng.randrange(1, 4))]
    elif up == "ROUND":
        args = [expr(rng, feats, d - 1), rng.choice(["0", "1", "2", "-1", "1.9", "-0.5"])]
    else:
        args = [expr(rng, feats, d - 1)]
    return f + "(" + ("," if rng.random() < 0.8 else ", ").join(args) + ")"

def content(rng, feats):
    r = rng.random()
    if r < 0.25:
        return rng.choice(["1", "2", "3", "4", "5", "10", "2.5", "-3", "0", " 7 ", "1e1", "0.5", "100", "-0.5"])
    if r < 0.35 and "text" in feats:
        return rng.choice(["a", "B", "hello", "TRUE", "1 2", " ", "x", "A", "b", "12abc", "'5", "--1"])
    if r < 0.4:
        return ""
    if "errors" in feats and r < 0.47:
        return rng.choice(["=1+", "=A1 A2", "=SUM(A1:)", "=(1", "=1/0", "=A0", "=AA1", '="a', "=1,2", "=A1:B2",
                           "=A1:B2+1", "=-A1:A2", "=NOPE(1/0)", "=FOO", "=IF(1,2)", "=SUM()", "=1..2", "=$", "=A1$"])
    return "=" + expr(rng, feats)

FEATS = {"values": {"text"}, "operators": {"ops", "text"}, "functions": {"funcs", "text"},
         "errors": {"funcs", "ops", "text", "errors"}, "cycles": {"funcs", "cycle"},
         "copy": {"funcs", "ops", "dollar", "copy", "far"}, "rows": {"funcs", "ops", "dollar", "rows"},
         "cols": {"funcs", "ops", "dollar", "cols"}, "lookup": {"lookup", "text", "ops"},
         "mixed": {"funcs", "ops", "text", "errors", "dollar", "copy", "rows", "cols", "lookup", "far", "cycle"}}

def scenario(group, i):
    rng = random.Random("sheet-%s-%d-v1" % (group, i))
    feats = FEATS[group]
    ops = []
    for _ in range(rng.randrange(8, 16)):
        ops.append(("set", cellname(rng), content(rng, feats)))
    if "cycle" in feats:
        a, b, c = rng.sample([x + str(y) for x in TC for y in range(1, ROWS + 1)], 3)
        ops.append(("set", a, "=" + b + "+1"))
        ops.append(("set", b, rng.choice(["=" + a, "=IF(FALSE," + a + ",1)", "=SUM(" + a + ":" + a + ")", "=" + c])))
        ops.append(("set", c, rng.choice(["=" + a + "*2", "=" + c, "=1", "=COUNT(A1:E6)"])))
    for _ in range(rng.randrange(1, 5)):
        kinds = ["set"]
        if "copy" in feats:
            kinds += ["copy"] * 3
        if "rows" in feats:
            kinds += ["insert_row", "delete_row"] * 2
        if "cols" in feats:
            kinds += ["insert_col", "delete_col"] * 2
        k = rng.choice(kinds)
        if k == "set":
            ops.append(("set", cellname(rng), content(rng, feats)))
        elif k == "copy":
            ops.append(("copy", cellname(rng), cellname(rng, True)))
        elif k.endswith("row"):
            ops.append((k, rng.randrange(1, ROWS + 2)))
        else:
            ops.append((k, rng.choice(TC + "F")))
    return ops

def run(cls, ops):
    s = cls()
    for op in ops:
        getattr(s, op[0])(*op[1:])
    out = {}
    for c in TC + "FG" + "XYZ":
        for r in list(range(1, ROWS + 3)) + [94, 95, 96, 97, 98, 99]:
            out[c + str(r)] = s.get(c + str(r))
    return out

def same(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
    return type(a) is type(b) and a == b

class TimeUp(Exception):
    pass

def alarm(*_):
    raise TimeUp()

if __name__ == "__main__":
    try:
        from sheet import Sheet as Cand
    except Exception as e:
        print("PASSED 0/%d" % (PER * len(GROUPS)))
        print("FAIL import: %r" % (e,))
        sys.exit()
    signal.signal(signal.SIGALRM, alarm)
    total = 0
    for g in GROUPS:
        ok, first = 0, None
        for i in range(PER):
            ops = scenario(g, i)
            want = run(Ref, ops)
            try:
                signal.alarm(5)
                got = run(Cand, ops)
                signal.alarm(0)
                diff = [c for c in want if not same(got.get(c), want[c])]
                why = None if not diff else "%s is %r, expected %r" % (diff[0], got.get(diff[0]), want[diff[0]])
            except TimeUp:
                why = "timed out"
            except Exception as e:
                signal.alarm(0)
                why = "raised %s: %s" % (type(e).__name__, str(e)[:60])
            if why is None:
                ok += 1
            elif first is None:
                first = "after %r: %s" % (ops, why)
        total += ok
        if ok < PER:
            print("FAIL %s %d/%d e.g. %s" % (g, ok, PER, first[:700]))
    print("PASSED %d/%d" % (total, PER * len(GROUPS)))
'''.replace("__REFERENCE__", SHEET_REF)

CEIL_BUILD_TASKS = {"ceil_build": {
    "regex": {"prompt": REGEX_PROMPT, "hidden_tests": REGEX_TESTS, "shell": True, "partial": True,
              "forbid_in": "rx", "forbid_source": r"(?m)^\s*(import|from)\s+(re|sre_\w+|_sre|regex)\b|__import__",
              "timeout": 3000},
    "sheet": {"prompt": SHEET_PROMPT, "fixture": {"SPEC.md": SHEET_SPEC}, "hidden_tests": SHEET_TESTS,
              "shell": True, "partial": True, "timeout": 3000},
}}

if __name__ == "__main__":
    import re
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    def grade(d, tests):
        (Path(d) / "_hidden_tests.py").write_text(tests)
        p = subprocess.run([sys.executable, "-I", "_hidden_tests.py"], cwd=d, capture_output=True, text=True,
                           timeout=600)
        return (p.stdout.strip().splitlines() or [p.stderr.strip()[-300:]])[-1], p.stdout[:1500], p.stderr[-600:]

    for name, tests, pkg, ref in (("regex", REGEX_TESTS, "rx", REGEX_REF), ("sheet", SHEET_TESTS, "sheet", SHEET_REF)):
        d = tempfile.mkdtemp(prefix="ceil-")
        print(name, "empty project:", grade(d, tests)[0])
        (Path(d) / pkg).mkdir()
        (Path(d) / pkg / "__init__.py").write_text(ref)
        last, out, errs = grade(d, tests)
        print(name, "reference:    ", last)
        if "FAIL" in out or errs:
            print(out, errs)
