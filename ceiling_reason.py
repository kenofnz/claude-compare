"""Reasoning ladder: generated problems with exact answers at six levels of size.

The other test categories are passed by nearly every model. These are built to find where
each model and effort level stops being reliable: every problem type comes at levels 1 to 6,
each level roughly doubling the amount of state to carry (the logic grid stops growing at level 4). No tools are available to the
model; the answer is computed here by running the same rules in code.

  python3 ceiling_reason.py            print one sample per type and level, with its answer

Categories added to the harness: ceil_reason_L1 ... ceil_reason_L6 (7 types x 3 instances each).
"""
import heapq
import itertools
import random

END = ("\n\nWork it out carefully, then end with a final line exactly in the form "
       "`FINAL: <answer>`.")
NAMES = ["Ana", "Ben", "Caz", "Dov", "Eli", "Fay", "Gus", "Hal", "Ivy", "Jon", "Kit", "Lia"]


def track(rng, level):
    """Objects change places many times; where does one end up?"""
    n, steps = [(5, 20), (6, 50), (7, 110), (8, 240), (8, 500), (8, 1000)][level]
    items = ["key", "coin", "ring", "dice", "shell", "stamp", "bead", "pin"][:n]
    boxes = list(range(1, n + 1))
    pos = dict(zip(boxes, items))
    lines = ["Boxes are numbered 1 to %d. At the start: " % n
             + ", ".join(f"box {b} holds the {pos[b]}" for b in boxes) + ".", "Then, in order:"]
    for i in range(steps):
        kind = rng.random()
        if kind < 0.6:
            a, b = rng.sample(boxes, 2)
            pos[a], pos[b] = pos[b], pos[a]
            lines.append(f"{i + 1}. Swap the contents of box {a} and box {b}.")
        elif kind < 0.8:
            a, b, c = rng.sample(boxes, 3)
            pos[a], pos[b], pos[c] = pos[c], pos[a], pos[b]
            lines.append(f"{i + 1}. Move box {a}'s item to box {b}, box {b}'s item to box {c}, "
                         f"and box {c}'s item to box {a}, all at once.")
        else:
            x, y = rng.sample(items, 2)
            bx = next(b for b in boxes if pos[b] == x)
            by = next(b for b in boxes if pos[b] == y)
            pos[bx], pos[by] = y, x
            lines.append(f"{i + 1}. Swap the {x} and the {y}, wherever they are.")
    target = rng.choice(items)
    return ("\n".join(lines) + f"\n\nWhich box holds the {target} at the end? Answer with the box number.",
            str(next(b for b in boxes if pos[b] == target)))


def ledger(rng, level):
    """Accounts with transfers and conditional rules; what is one balance at the end?"""
    n, steps = [(3, 12), (4, 30), (5, 70), (6, 150), (6, 300), (7, 600)][level]
    who = NAMES[:n]
    bal = {w: rng.randrange(40, 200) for w in who}
    lines = ["Balances at the start, in whole credits: " + ", ".join(f"{w} {bal[w]}" for w in who) + ".",
             "Rules that apply to every step:",
             "- A transfer that would take the sender below zero does not happen at all.",
             "- Whenever a transfer happens and the amount is 50 or more, the sender also pays a fee of 3 "
             "credits, which leaves the system; if the sender cannot cover amount plus fee, the transfer "
             "does not happen.",
             "- After any step in which a balance ends at exactly a multiple of 25 (and above zero), that "
             "account gains a bonus of 2 credits. Check every account, once, after each step.",
             "Steps, in order:"]
    for i in range(steps):
        kind = rng.random()
        if kind < 0.7:
            a, b = rng.sample(who, 2)
            amt = rng.randrange(5, 120)
            need = amt + (3 if amt >= 50 else 0)
            if bal[a] >= need:
                bal[a] -= need
                bal[b] += amt
            lines.append(f"{i + 1}. {a} sends {amt} to {b}.")
        elif kind < 0.85:
            a = rng.choice(who)
            amt = rng.randrange(10, 60)
            bal[a] += amt
            lines.append(f"{i + 1}. {a} is paid {amt} from outside.")
        else:
            a, b = rng.sample(who, 2)
            amt = bal[a] // 2
            need = amt + (3 if amt >= 50 else 0)
            if bal[a] >= need:
                bal[a] -= need
                bal[b] += amt
            lines.append(f"{i + 1}. {a} sends half of their balance, rounded down, to {b}.")
        for w in who:
            if bal[w] > 0 and bal[w] % 25 == 0:
                bal[w] += 2
    target = rng.choice(who)
    return ("\n".join(lines) + f"\n\nWhat is {target}'s balance at the end?", str(bal[target]))


def graph(rng, level):
    """Cheapest route in a network given as a list of one-way links."""
    n, extra = [(7, 8), (11, 16), (16, 30), (24, 55), (36, 100), (55, 180)][level]
    nodes = [f"N{i}" for i in range(1, n + 1)]
    order = nodes[:]
    rng.shuffle(order)
    edges = {}
    for a, b in zip(order, order[1:]):                     # a guaranteed route, usually a poor one
        edges[(a, b)] = rng.randrange(9, 30)
    while len(edges) < n - 1 + extra:
        a, b = rng.sample(nodes, 2)
        edges.setdefault((a, b), rng.randrange(2, 25))
    src, dst = order[0], order[-1]
    dist = {src: 0}
    heap = [(0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist.get(u, 1e9):
            continue
        for (a, b), w in edges.items():
            if a == u and d + w < dist.get(b, 1e9):
                dist[b] = d + w
                heapq.heappush(heap, (d + w, b))
    listing = list(edges.items())
    rng.shuffle(listing)
    return ("A network has one-way links, each with a cost:\n"
            + "\n".join(f"- {a} to {b}: {w}" for (a, b), w in listing)
            + f"\n\nWhat is the lowest total cost to get from {src} to {dst}?", str(dist[dst]))


def nested(rng, level):
    """Evaluate an expression built from three made-up operators."""
    depth = [3, 5, 7, 9, 11, 13][level]

    def ops(a, b, o):
        if o == "#":
            return (a * b + a) % 97
        if o == "@":
            return abs(a - 2 * b) % 89
        return (a + b * b) % 83

    def build(d):
        if d == 0 or (d < depth - 1 and rng.random() < 0.15):
            v = rng.randrange(1, 20)
            return str(v), v
        o = rng.choice("#@$")
        ls, lv = build(d - 1)
        rs, rv = build(d - 1 if rng.random() < 0.5 else max(0, d - 2))
        return f"({ls} {o} {rs})", ops(lv, rv, o)

    text, value = build(depth)
    return ("Three operators are defined on whole numbers:\n"
            "- a # b = (a * b + a) mod 97\n"
            "- a @ b = |a - 2*b| mod 89\n"
            "- a $ b = (a + b*b) mod 83\n\n"
            f"Evaluate:\n\n{text}", str(value))


def trace(rng, level):
    """Predict what a short program prints, without running it."""
    n, rounds = [(6, 4), (8, 7), (10, 12), (12, 20), (14, 36), (16, 64)][level]
    data = [rng.randrange(1, 30) for _ in range(n)]
    k1, k2, k3 = rng.randrange(2, 6), rng.randrange(2, 5), rng.randrange(3, 8)
    src = f"""data = {data}
seen = {{}}
acc = 0
for r in range({rounds}):
    i = (r * {k1} + acc) % len(data)
    j = (i + {k2}) % len(data)
    if data[i] % 2 == data[j] % 2:
        data[i], data[j] = data[j], data[i] + r
    else:
        data[j] = (data[i] * {k3} + data[j]) % 31
    key = data[i] % {k3}
    seen[key] = seen.get(key, 0) + data[j]
    if seen[key] > 40:
        acc += seen.pop(key) % 7
    else:
        acc += 1
print(sum(data) + acc * len(seen))
"""
    out = {}
    exec(src.replace("print(", "out['v'] = ("), {"out": out})
    return ("What does this Python program print? Do not run it; work it out.\n\n```python\n"
            + src + "```", str(out["v"]))


def schedule(rng, level):
    """Earliest finish of a project whose tasks depend on one another, with two workers."""
    n = [6, 9, 13, 18, 26, 36][level]
    tasks = [f"T{i}" for i in range(1, n + 1)]
    dur = {t: rng.randrange(1, 9) for t in tasks}
    deps = {t: [] for t in tasks}
    for i, t in enumerate(tasks[1:], 1):
        for p in rng.sample(tasks[:i], min(i, rng.choice([0, 1, 1, 2]))):
            deps[t].append(p)
    # Two workers; whenever a worker is free, they start the ready task with the lowest number.
    done, t_now, busy, started = {}, 0, [], set()
    while len(done) < n:
        for f, t in sorted(busy):
            if f <= t_now:
                done[t] = f
        busy = [(f, t) for f, t in busy if f > t_now]
        ready = [t for t in tasks if t not in started and all(p in done for p in deps[t])]
        while len(busy) < 2 and ready:
            t = ready.pop(0)
            started.add(t)
            busy.append((t_now + dur[t], t))
        if len(done) < n:
            t_now = min(f for f, _ in busy)
    finish = max(done.values())
    shuffled = tasks[:]
    rng.shuffle(shuffled)
    return ("A project has these tasks. Each takes a whole number of hours and can start only when "
            "all the tasks it needs are finished.\n"
            + "\n".join(f"- {t}: {dur[t]} hours" + (f", needs {' and '.join(sorted(deps[t], key=lambda x: int(x[1:])))}"
                                                   if deps[t] else "") for t in shuffled)
            + "\n\nThere are two workers. Each works on one task at a time and never stops a task once "
              "started. Whenever a worker is free and tasks are ready, the worker starts the ready task "
              "with the lowest number (T1 before T2, and so on); if both workers are free at once they "
              "take the two lowest. A task that becomes ready at the same moment a worker becomes free "
              "counts as ready. Work starts at hour 0.\n\nAt what hour is the whole project finished?",
            str(finish))


def grid(rng, level):
    """A logic grid with one solution: who has what?"""
    n, k = [(3, 3), (4, 3), (4, 4), (5, 3), (5, 3), (5, 3)][level]    # stays at its largest size
    people = NAMES[:n]
    cats = {"drink": ["tea", "cola", "milk", "juice", "water"], "pet": ["cat", "dog", "fish", "owl", "hen"],
            "hat": ["red", "blue", "green", "grey", "pink"]}
    use = list(cats)[:k - 1]
    perms = list(itertools.permutations(range(n)))
    # A candidate is a tuple of permutations: seats first, then one per category.
    # perm[i] is the seat (0-based) or option index of person i.
    truth = tuple(rng.choice(perms) for _ in range(k))
    P = range(n)

    def make_clue():
        kind = rng.random()
        c1, c2 = rng.randrange(1, k), rng.randrange(1, k)
        p = rng.randrange(n)
        n1, n2 = use[c1 - 1], use[c2 - 1]
        if kind < 0.2:
            v = truth[c1][p]
            return f"{people[p]} has the {cats[n1][v]} {n1}.", lambda s: s[c1][p] == v
        if kind < 0.45:
            q = rng.choice([x for x in P if x != p])
            v = truth[c1][q]
            return f"{people[p]} does not have the {cats[n1][v]} {n1}.", lambda s: s[c1][p] != v
        if kind < 0.7 and c1 != c2:
            v1, v2 = truth[c1][p], truth[c2][p]
            return (f"Whoever has the {cats[n1][v1]} {n1} also has the {cats[n2][v2]} {n2}.",
                    lambda s: s[c2][s[c1].index(v1)] == v2)
        if kind < 0.85:
            v, seat = truth[c1][p], truth[0][p]
            return (f"The person with the {cats[n1][v]} {n1} sits in seat {seat + 1}.",
                    lambda s: s[0][s[c1].index(v)] == seat)
        q = rng.choice([x for x in P if x != p])
        v1, v2 = truth[c1][p], truth[c2][q]
        if truth[0][p] < truth[0][q]:
            return (f"The person with the {cats[n1][v1]} {n1} sits in a lower-numbered seat than "
                    f"the person with the {cats[n2][v2]} {n2}.",
                    lambda s: s[0][s[c1].index(v1)] < s[0][s[c2].index(v2)])
        return (f"The person with the {cats[n1][v1]} {n1} sits in a higher-numbered seat than "
                f"the person with the {cats[n2][v2]} {n2}.",
                lambda s: s[0][s[c1].index(v1)] > s[0][s[c2].index(v2)])

    alive = None            # candidates still possible; built after the first clue to save memory
    clues, texts = [], set()
    while alive is None or len(alive) > 1:
        text, f = make_clue()
        if text in texts:
            continue
        if alive is None:
            alive = [s for s in itertools.product(perms, repeat=k) if f(s)]
        else:
            left = [s for s in alive if f(s)]
            if len(left) == len(alive):      # tells us nothing new: leave it out
                continue
            alive = left
        texts.add(text)
        clues.append(text)
    assert alive == [truth]
    rng.shuffle(clues)
    c = rng.randrange(1, k)
    p = rng.randrange(n)
    intro = (f"{n} people ({', '.join(people)}) sit in seats 1 to {n}, one each. Each has one "
             + " and one ".join(use) + ", and no two people share the same. The options are: "
             + "; ".join(f"{c2}: {', '.join(cats[c2][:n])}" for c2 in use) + ".\n\nClues:\n")
    return (intro + "\n".join(f"- {t}" for t in clues)
            + f"\n\nWhich {use[c - 1]} does {people[p]} have? Answer with the one word.",
            cats[use[c - 1]][truth[c][p]])


TYPES = {"track": track, "ledger": ledger, "graph": graph, "nested": nested, "trace": trace,
         "schedule": schedule, "grid": grid}
INSTANCES = 3
_CACHE = {}


def problem(kind, level, k, version="v1"):
    key = (kind, level, k, version)
    if key not in _CACHE:
        rng = random.Random(f"{kind}-{level}-{k}-{version}")
        _CACHE[key] = TYPES[kind](rng, level)
    return _CACHE[key]


def tasks():
    """Built on first use: the logic grids take a few seconds to generate."""
    out = {}
    for level in range(6):
        out[f"ceil_reason_L{level + 1}"] = _Lazy(level)
    return out


class _Lazy(dict):
    """A task group whose problems are generated only when the group is actually used."""

    def __init__(self, level):
        super().__init__()
        self.level, self.ready = level, False
        for kind in TYPES:
            for k in range(INSTANCES):
                super().__setitem__(f"{kind}_{k + 1}", None)

    def __getitem__(self, name):
        if super().__getitem__(name) is None:
            kind, k = name.rsplit("_", 1)
            q, a = problem(kind, self.level, int(k) - 1)
            super().__setitem__(name, {"prompt": q + END, "answer": a.lower(), "exact": True})
        return super().__getitem__(name)


TOOL_END = ("\n\nYou may write and run Python in the current directory to work it out. End with a "
            "final line exactly in the form `FINAL: <answer>`.")


class _LazyTool(_Lazy):
    """The same problems, but the model has a shell and may compute the answer."""

    def __getitem__(self, name):
        if dict.__getitem__(self, name) is None:
            kind, k = name.rsplit("_", 1)
            q, a = problem(kind, self.level, int(k) - 1)
            q = q.replace(" Do not run it; work it out.", "")
            dict.__setitem__(self, name, {"prompt": q + TOOL_END, "answer": a.lower(), "exact": True,
                                          "with_shell": True})
        return dict.__getitem__(self, name)


class _LazyQuiet(_Lazy):
    """The same problems with a shell available but not mentioned: does the session reach for
    it on its own? Used to test an instruction that says to compute rather than work in the head.
    The program-tracing type is left out, because its wording forbids running the program."""

    def __init__(self, level):
        super().__init__(level)
        for name in [n for n in self if n.startswith("trace_")]:
            dict.__delitem__(self, name)

    def __getitem__(self, name):
        if dict.__getitem__(self, name) is None:
            kind, k = name.rsplit("_", 1)
            q, a = problem(kind, self.level, int(k) - 1)
            dict.__setitem__(self, name, {"prompt": q + END, "answer": a.lower(), "exact": True,
                                          "with_shell": True})
        return dict.__getitem__(self, name)


CEIL_REASON_TASKS = tasks()
CEIL_REASON_TASKS.update({f"ceil_reason_tool_L{level + 1}": _LazyTool(level) for level in (4, 5)})
CEIL_REASON_TASKS.update({f"ceil_reason_quiet_L{level + 1}": _LazyQuiet(level) for level in (4, 5)})


class _LazyQuietNew(_LazyQuiet):
    """Fresh problems of the same kinds and sizes (different seeds), kept for the final validation."""

    def __getitem__(self, name):
        if dict.__getitem__(self, name) is None:
            kind, k = name.rsplit("_", 1)
            q, a = problem(kind, self.level, int(k) - 1, "v2")
            dict.__setitem__(self, name, {"prompt": q + END, "answer": a.lower(), "exact": True,
                                          "with_shell": True})
        return dict.__getitem__(self, name)


CEIL_REASON_TASKS.update({f"ceil_reason_fresh_L{level + 1}": _LazyQuietNew(level) for level in (4, 5)})

if __name__ == "__main__":
    import time
    for kind in TYPES:
        for level in range(6):
            t0 = time.time()
            q, a = problem(kind, level, 0)
            print(f"===== {kind} L{level + 1}: answer {a}  ({len(q)} chars, built in {time.time() - t0:.1f}s)", flush=True)
            if level in (0,):
                print(q[:900])
