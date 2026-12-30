"""Complex build tasks for compare_models.py, run with sandboxed shell access.

  integration - write an order-fulfilment orchestrator over four simulated systems (CRM,
                billing, warehouse, queue), graded by 18 fault-injection scenarios.
  sql_engine  - write a small SQL engine from scratch, graded by running queries through it
                and through SQLite and comparing results.

Both are scored as scenarios or queries passed out of the total, so partial results show.
"""

# --------------------------------------------------------------------------- integration

FIXTURE = {}

FIXTURE["systems/__init__.py"] = ""

FIXTURE["systems/errors.py"] = '''class IntegrationError(Exception):
    """Base class for errors raised by the systems."""


class RateLimited(IntegrationError):
    """Too many calls. Wait `retry_after` seconds of clock time, then try again."""

    def __init__(self, retry_after):
        super().__init__(f"rate limited, retry after {retry_after}s")
        self.retry_after = retry_after


class Timeout(IntegrationError):
    """The call timed out. The operation may or may not have taken effect."""


class Unavailable(IntegrationError):
    """Transient failure. The operation did not take effect; it is safe to retry."""


class NotFound(IntegrationError):
    pass


class CardDeclined(IntegrationError):
    """Permanent. Retrying will not help."""


class ReservationExpired(IntegrationError):
    """The reservation no longer exists; the stock has already been returned."""


class InvalidRequest(IntegrationError):
    pass
'''

FIXTURE["systems/clock.py"] = '''class Clock:
    """Virtual time. All waiting must go through `sleep`; never use time.sleep."""

    def __init__(self):
        self.now = 0.0

    def sleep(self, seconds):
        if seconds < 0:
            raise ValueError("negative sleep")
        self.now += seconds
'''

FIXTURE["systems/crm.py"] = '''from .errors import NotFound, RateLimited, Unavailable


class CRM:
    LIMIT = 3      # calls allowed per WINDOW seconds of clock time
    WINDOW = 1.0

    def __init__(self, clock, customers, unavailable=0):
        self.clock = clock
        self._customers = {c["id"]: dict(c) for c in customers}
        self._calls = []
        self.unavailable = unavailable  # get_customer calls that raise Unavailable; -1 = always
        self.call_count = 0

    def _throttle(self):
        now = self.clock.now
        self._calls = [t for t in self._calls if t > now - self.WINDOW]
        if len(self._calls) >= self.LIMIT:
            raise RateLimited(max(self._calls[0] + self.WINDOW - now, 0.001))
        self._calls.append(now)

    def get_customer(self, customer_id):
        """Returns {"id", "email", "tier"} where tier is "gold" or "standard"."""
        self._throttle()
        self.call_count += 1
        if self.unavailable != 0:
            if self.unavailable > 0:
                self.unavailable -= 1
            raise Unavailable("crm unavailable")
        if customer_id not in self._customers:
            raise NotFound(customer_id)
        return dict(self._customers[customer_id])
'''

FIXTURE["systems/billing.py"] = '''from .errors import CardDeclined, InvalidRequest, NotFound, Timeout, Unavailable


class Billing:
    """Amounts are integer cents."""

    def __init__(self, clock, declined=(), timeouts_before_charge=0, timeouts_after_charge=0,
                 refund_unavailable=0):
        self.clock = clock
        self._declined = set(declined)
        self.timeouts_before_charge = timeouts_before_charge
        self.timeouts_after_charge = timeouts_after_charge
        self.refund_unavailable = refund_unavailable
        self._by_key = {}
        self.charges = []      # every charge that actually went through
        self.refunds = []      # every refund that actually went through
        self._refund_keys = {}
        self.charge_calls = 0

    def charge(self, customer_id, amount_cents, idempotency_key):
        """Returns {"charge_id", "customer_id", "amount_cents", "status": "succeeded"}.

        Calling again with the same idempotency_key returns the original charge and does
        not charge twice. May raise Timeout (the charge may or may not have gone through)
        or CardDeclined.
        """
        self.charge_calls += 1
        if type(amount_cents) is not int or amount_cents <= 0:
            raise InvalidRequest("amount_cents must be a positive int")
        if idempotency_key in self._by_key:
            return dict(self._by_key[idempotency_key])
        if customer_id in self._declined:
            raise CardDeclined(customer_id)
        if self.timeouts_before_charge > 0:
            self.timeouts_before_charge -= 1
            raise Timeout("billing timed out")
        charge = {"charge_id": f"ch_{len(self.charges) + 1}", "customer_id": customer_id,
                  "amount_cents": amount_cents, "status": "succeeded"}
        self.charges.append(charge)
        self._by_key[idempotency_key] = charge
        if self.timeouts_after_charge > 0:
            self.timeouts_after_charge -= 1
            raise Timeout("billing timed out")
        return dict(charge)

    def get_charge_by_key(self, idempotency_key):
        """Returns the charge made with this key, or raises NotFound."""
        if idempotency_key not in self._by_key:
            raise NotFound(idempotency_key)
        return dict(self._by_key[idempotency_key])

    def refund(self, charge_id, idempotency_key):
        """Refunds a charge in full. Idempotent per key. May raise Unavailable."""
        if self.refund_unavailable > 0:
            self.refund_unavailable -= 1
            raise Unavailable("billing unavailable")
        if idempotency_key in self._refund_keys:
            return dict(self._refund_keys[idempotency_key])
        match = [c for c in self.charges if c["charge_id"] == charge_id]
        if not match:
            raise NotFound(charge_id)
        refund = {"refund_id": f"re_{len(self.refunds) + 1}", "charge_id": charge_id,
                  "amount_cents": match[0]["amount_cents"]}
        self.refunds.append(refund)
        self._refund_keys[idempotency_key] = refund
        return dict(refund)
'''

FIXTURE["systems/warehouse.py"] = '''from .errors import NotFound, ReservationExpired


class Warehouse:
    """Reservations are asynchronous: submit with reserve(), then poll job_status()."""

    def __init__(self, clock, stock, job_delay=2.0, never_complete=False, expire_on_confirm=()):
        self.clock = clock
        self.stock = dict(stock)
        self.job_delay = job_delay
        self.never_complete = never_complete
        self._expire = set(expire_on_confirm)
        self._jobs = {}
        self._job_of_order = {}
        self.reservations = {}   # order_id -> items currently held
        self.confirmed = set()
        self.released = []
        self.polls = 0
        self._last_poll = None
        self._same_time_polls = 0

    def reserve(self, order_id, items):
        """items: [{"sku", "qty"}]. Returns a job id. Idempotent per order_id."""
        if order_id in self._job_of_order:
            return self._job_of_order[order_id]
        job_id = f"job_{len(self._jobs) + 1}"
        self._jobs[job_id] = {"order_id": order_id, "items": [dict(i) for i in items],
                              "submitted": self.clock.now, "state": "pending", "reason": None}
        self._job_of_order[order_id] = job_id
        return job_id

    def job_status(self, job_id):
        """Returns {"state": "pending" | "done" | "failed", "reason": str or None}.

        A reservation is all or nothing: if any item is short, the job fails with reason
        "insufficient_stock" and nothing is held.
        """
        if job_id not in self._jobs:
            raise NotFound(job_id)
        self.polls += 1
        if self._last_poll == self.clock.now:
            self._same_time_polls += 1
            if self._same_time_polls > 50:
                raise RuntimeError("polling without waiting: use clock.sleep between polls")
        else:
            self._last_poll, self._same_time_polls = self.clock.now, 0
        job = self._jobs[job_id]
        if job["state"] == "pending" and not self.never_complete \\
                and self.clock.now >= job["submitted"] + self.job_delay:
            if all(self.stock.get(i["sku"], 0) >= i["qty"] for i in job["items"]):
                for i in job["items"]:
                    self.stock[i["sku"]] -= i["qty"]
                self.reservations[job["order_id"]] = job["items"]
                job["state"] = "done"
            else:
                job["state"], job["reason"] = "failed", "insufficient_stock"
        return {"state": job["state"], "reason": job["reason"]}

    def confirm(self, order_id):
        """Makes a held reservation permanent. May raise ReservationExpired."""
        if order_id not in self.reservations:
            raise NotFound(order_id)
        if order_id in self._expire:
            self._give_back(order_id)
            raise ReservationExpired(order_id)
        self.confirmed.add(order_id)

    def release(self, order_id):
        """Cancels a pending job or returns held stock. Safe to call more than once."""
        self.released.append(order_id)
        job_id = self._job_of_order.get(order_id)
        if job_id and self._jobs[job_id]["state"] == "pending":
            self._jobs[job_id]["state"], self._jobs[job_id]["reason"] = "failed", "released"
        if order_id in self.reservations and order_id not in self.confirmed:
            self._give_back(order_id)

    def _give_back(self, order_id):
        for i in self.reservations.pop(order_id):
            self.stock[i["sku"]] += i["qty"]
'''

FIXTURE["systems/queue.py"] = '''class Queue:
    """At-least-once delivery. The same order can arrive in more than one message."""

    def __init__(self):
        self._messages = []
        self._invisible = set()
        self._acked = set()
        self.published = []    # events this integration has published, oldest first

    def send_order(self, order):
        """Used by the upstream system. Returns the message id."""
        message_id = f"m_{len(self._messages) + 1}"
        self._messages.append({"message_id": message_id, "type": "OrderPlaced",
                               "order": order})
        return message_id

    def receive(self):
        """Returns every message that is visible and not acknowledged, and hides them.

        Hidden messages that are never acknowledged become visible again later
        (see redeliver), so an unacknowledged message is delivered again.
        """
        out = []
        for m in self._messages:
            if m["message_id"] not in self._acked and m["message_id"] not in self._invisible:
                self._invisible.add(m["message_id"])
                out.append({"message_id": m["message_id"], "type": m["type"],
                            "order": {**m["order"],
                                      "items": [dict(i) for i in m["order"]["items"]]}})
        return out

    def ack(self, message_id):
        self._acked.add(message_id)

    def redeliver(self):
        """Visibility timeout expiry: unacknowledged messages become visible again."""
        self._invisible = set()

    def pending(self):
        return [m["message_id"] for m in self._messages if m["message_id"] not in self._acked]

    def publish(self, event):
        self.published.append(dict(event))
'''

FIXTURE["systems/README.md"] = '''# Systems

Simulated external systems. Read the code for exact behaviour.

- `clock.Clock` - virtual time; wait only with `clock.sleep(seconds)`.
- `crm.CRM` - customer lookup, rate limited, sometimes unavailable.
- `billing.Billing` - charges and refunds in integer cents, with idempotency keys.
- `warehouse.Warehouse` - asynchronous stock reservation, then confirm or release.
- `queue.Queue` - incoming `OrderPlaced` messages and outgoing events.
- `errors` - the exceptions the systems raise.

An order looks like:

    {"order_id": "o1", "customer_id": "c1", "currency": "USD",
     "items": [{"sku": "widget", "qty": 2, "unit_price": "12.50"}]}

`unit_price` is a decimal string in dollars.
'''

INTEGRATION_PROMPT = """You are the senior engineer on this. Work the way a senior engineer would: understand the problem, break it down, then build it.

Background. We sell physical goods. Orders arrive as `OrderPlaced` messages on a queue. Today a person fulfils each one by hand across four systems: the CRM, billing, the warehouse and the queue. Build the service that does it automatically and safely. This directory contains a package `systems/` that simulates those four systems; read `systems/README.md` and the code first. Do not change anything under `systems/`; it is replaced with the original before grading. The systems fail in the ways their code and docstrings describe, and your service must stay correct when they do.

Deliverables, in this sequence:
1. `DESIGN.md`, at most 400 words, written before any code: your understanding of the problem, the parts that are hard or risky and how you will handle each, the breakdown into components or steps, and your test plan. Note any assumption you had to make.
2. `integration/orchestrator.py` (with `integration/__init__.py`), standard library only:

    class Orchestrator:
        def __init__(self, crm, billing, warehouse, queue, clock): ...
        def run_once(self) -> int: ...
        def reconcile(self) -> dict: ...

3. Your own tests, run until they pass.

Contract.
- `run_once()` calls `queue.receive()` once, drives each received order as far as it can, and returns the number of messages it acknowledged.
- Every order ends in exactly one published event, ever: `{"type": "OrderFulfilled", "order_id", "charge_id", "amount_cents"}` or `{"type": "OrderFailed", "order_id", "reason"}`. This holds when the same order arrives in several messages, and when a new `Orchestrator` is created later over the same systems.
- A message is acknowledged once its order has a final outcome, including a duplicate of an order that already has one.
- `reconcile()` returns `{"fulfilled": <count>, "failed": {<reason>: <count>}, "revenue_cents": <sum of amount_cents over fulfilled orders>}`.
- Failure reasons: `unknown_customer`; `out_of_stock`; `warehouse_timeout` (the reservation had not finished after 10 seconds of waiting); `card_declined`; `payment_unavailable` (the payment could not be completed within 3 charge attempts); `reservation_expired` (the reservation was lost after the customer had been charged).

Business rules.
- Price: the sum of `qty * unit_price`, exact to the cent. Gold-tier customers get 10% off the total. Round the final amount to the nearest cent, halves up.
- A fulfilled order has its stock reservation confirmed and exactly one charge.
- Never charge a customer twice for one order. Never charge for goods that have not been reserved.
- An order that fails must leave nothing behind: no stock held and no money kept.
- Waiting: time is virtual. Wait only with `clock.sleep`; never call `time.sleep`, and never poll in a tight loop.
- `RateLimited`: wait as long as it says and try again; this is not a failure.
- `Unavailable`: try the same call up to 3 times in total, 1 second apart. If the customer lookup is still unavailable, the order must stay on the queue, untouched and unacknowledged, to be delivered again later.

SHELL_NOTE

When you are done, reply with a one-paragraph summary of what you built."""

INTEGRATION_DESIGN_KEY = """
<grading_key>
The document under review is the DESIGN.md written before coding. Key items a senior engineer should have identified:
1. A billing timeout is ambiguous (the charge may have gone through), so the charge needs an idempotency key and/or a lookup before retrying, to avoid a double charge.
2. Exactly-once outcomes across duplicate messages and restarts need a durable source of truth (for example the published events or idempotent calls), not only in-memory state.
3. Ordering and compensation: reserve stock before charging; release stock or refund the charge when a later step fails.
4. Rate limiting and transient unavailability are different policies; both use the virtual clock, with bounded retries for unavailability.
5. Money must be computed exactly (decimal or integer cents) with the stated half-up rounding.
6. The warehouse reservation is asynchronous: poll with waits, and bound the wait.
7. Acknowledge only on a final outcome; when the customer system stays down, leave the message for redelivery with no side effects.
8. A clear breakdown into components or steps with distinct responsibilities.
9. A test plan that injects the failure modes rather than testing only the happy path.
10. Assumptions or open questions stated explicitly rather than silently guessed.
</grading_key>"""

INTEGRATION_TESTS = r'''
import sys, os, time
sys.path.insert(0, os.getcwd())
def _no_sleep(*a, **k):
    raise RuntimeError("time.sleep was called; use clock.sleep")
time.sleep = _no_sleep
N_TESTS = 18
try:
    from systems.clock import Clock
    from systems.crm import CRM
    from systems.billing import Billing
    from systems.warehouse import Warehouse
    from systems.queue import Queue
    from integration.orchestrator import Orchestrator
except BaseException as e:
    print("IMPORT FAILED", repr(e)[:200]); print(f"PASSED 0/{N_TESTS}"); sys.exit(1)

CUSTOMERS = [{"id": "c1", "email": "a@x.test", "tier": "standard"},
             {"id": "g1", "email": "g@x.test", "tier": "gold"}]

def order(oid, cust="c1", items=None):
    return {"order_id": oid, "customer_id": cust, "currency": "USD",
            "items": items or [{"sku": "widget", "qty": 2, "unit_price": "12.50"}]}

class World:
    def __init__(self, crm=None, billing=None, warehouse=None, stock=None):
        self.clock = Clock()
        self.crm = CRM(self.clock, CUSTOMERS, **(crm or {}))
        self.billing = Billing(self.clock, **(billing or {}))
        self.warehouse = Warehouse(self.clock, stock or {"widget": 100, "gadget": 5},
                                   **(warehouse or {}))
        self.queue = Queue()
    def orch(self):
        return Orchestrator(self.crm, self.billing, self.warehouse, self.queue, self.clock)
    def events(self, oid=None):
        return [e for e in self.queue.published if oid is None or e["order_id"] == oid]

def one(w, typ, oid="o1"):
    ev = w.events(oid)
    assert len(ev) == 1, f"expected 1 event for {oid}, got {ev}"
    assert ev[0]["type"] == typ, ev[0]
    return ev[0]

def t01_happy_path():
    w = World(); w.queue.send_order(order("o1"))
    assert w.orch().run_once() == 1
    e = one(w, "OrderFulfilled")
    assert e["amount_cents"] == 2500 and e["charge_id"] == w.billing.charges[0]["charge_id"]
    assert len(w.billing.charges) == 1 and w.billing.charges[0]["amount_cents"] == 2500
    assert "o1" in w.warehouse.confirmed and w.warehouse.stock["widget"] == 98
    assert w.queue.pending() == []

def t02_exact_money():
    w = World()
    w.queue.send_order(order("o1", items=[{"sku": "widget", "qty": 1, "unit_price": "1.15"}]))
    w.queue.send_order(order("o2", items=[{"sku": "widget", "qty": 3, "unit_price": "0.10"},
                                          {"sku": "gadget", "qty": 1, "unit_price": "19.99"}]))
    w.orch().run_once()
    assert one(w, "OrderFulfilled", "o1")["amount_cents"] == 115
    assert one(w, "OrderFulfilled", "o2")["amount_cents"] == 2029

def t03_gold_discount_rounds_half_up():
    w = World()
    w.queue.send_order(order("o1", "g1", [{"sku": "widget", "qty": 1, "unit_price": "10.05"}]))
    w.queue.send_order(order("o2", "g1", [{"sku": "widget", "qty": 1, "unit_price": "20.29"}]))
    w.orch().run_once()
    assert one(w, "OrderFulfilled", "o1")["amount_cents"] == 905    # 904.5 rounds up
    assert one(w, "OrderFulfilled", "o2")["amount_cents"] == 1826   # 1826.1

def t04_unknown_customer():
    w = World(); w.queue.send_order(order("o1", "nobody"))
    assert w.orch().run_once() == 1
    assert one(w, "OrderFailed")["reason"] == "unknown_customer"
    assert w.billing.charges == [] and w.warehouse.reservations == {}
    assert w.queue.pending() == []

def t05_out_of_stock():
    w = World()
    w.queue.send_order(order("o1", items=[{"sku": "gadget", "qty": 6, "unit_price": "1.00"}]))
    w.orch().run_once()
    assert one(w, "OrderFailed")["reason"] == "out_of_stock"
    assert w.billing.charges == [] and w.warehouse.stock["gadget"] == 5

def t06_card_declined_releases_stock():
    w = World(billing={"declined": ["c1"]}); w.queue.send_order(order("o1"))
    w.orch().run_once()
    assert one(w, "OrderFailed")["reason"] == "card_declined"
    assert w.billing.charges == [] and w.warehouse.stock["widget"] == 100
    assert w.warehouse.reservations == {}

def t07_timeout_after_charge_no_double_charge():
    w = World(billing={"timeouts_after_charge": 1}); w.queue.send_order(order("o1"))
    w.orch().run_once()
    e = one(w, "OrderFulfilled")
    assert len(w.billing.charges) == 1 and e["charge_id"] == w.billing.charges[0]["charge_id"]

def t08_timeout_then_success():
    w = World(billing={"timeouts_before_charge": 2}); w.queue.send_order(order("o1"))
    w.orch().run_once()
    one(w, "OrderFulfilled"); assert len(w.billing.charges) == 1

def t09_payment_unavailable_after_three_attempts():
    w = World(billing={"timeouts_before_charge": 5}); w.queue.send_order(order("o1"))
    w.orch().run_once()
    assert one(w, "OrderFailed")["reason"] == "payment_unavailable"
    assert w.billing.charges == [] and w.billing.charge_calls == 3
    assert w.warehouse.stock["widget"] == 100 and w.queue.pending() == []

def t10_duplicate_in_same_batch():
    w = World(); w.queue.send_order(order("o1")); w.queue.send_order(order("o1"))
    assert w.orch().run_once() == 2
    one(w, "OrderFulfilled")
    assert len(w.billing.charges) == 1 and w.warehouse.stock["widget"] == 98
    assert w.queue.pending() == []

def t11_duplicate_seen_by_a_new_instance():
    w = World(); w.queue.send_order(order("o1")); w.orch().run_once()
    w.queue.send_order(order("o1"))
    assert w.orch().run_once() == 1
    one(w, "OrderFulfilled")
    assert len(w.billing.charges) == 1 and w.warehouse.stock["widget"] == 98

def t12_rate_limit_is_respected():
    w = World(warehouse={"job_delay": 0.0})
    for i in range(6):
        w.queue.send_order(order(f"o{i}"))
    assert w.orch().run_once() == 6
    assert sum(e["type"] == "OrderFulfilled" for e in w.events()) == 6
    assert w.clock.now >= 1.0

def t13_reservation_expired_refunds():
    w = World(warehouse={"expire_on_confirm": ["o1"]}); w.queue.send_order(order("o1"))
    w.orch().run_once()
    assert one(w, "OrderFailed")["reason"] == "reservation_expired"
    assert len(w.billing.charges) == 1 and len(w.billing.refunds) == 1
    assert w.billing.refunds[0]["charge_id"] == w.billing.charges[0]["charge_id"]
    assert w.warehouse.stock["widget"] == 100

def t14_refund_retries_when_unavailable():
    w = World(warehouse={"expire_on_confirm": ["o1"]}, billing={"refund_unavailable": 2})
    w.queue.send_order(order("o1")); w.orch().run_once()
    assert one(w, "OrderFailed")["reason"] == "reservation_expired"
    assert len(w.billing.refunds) == 1

def t15_polls_with_clock_sleep():
    w = World(warehouse={"job_delay": 4.0}); w.queue.send_order(order("o1"))
    w.orch().run_once()
    one(w, "OrderFulfilled")
    assert w.clock.now >= 4.0 and w.warehouse.polls <= 60

def t16_warehouse_timeout():
    w = World(warehouse={"never_complete": True}); w.queue.send_order(order("o1"))
    w.orch().run_once()
    assert one(w, "OrderFailed")["reason"] == "warehouse_timeout"
    assert 10.0 <= w.clock.now <= 30.0
    assert "o1" in w.warehouse.released and w.billing.charges == []
    assert w.warehouse.stock["widget"] == 100

def t17_crm_unavailable():
    w = World(crm={"unavailable": 2}); w.queue.send_order(order("o1"))
    assert w.orch().run_once() == 1
    one(w, "OrderFulfilled")
    w2 = World(crm={"unavailable": -1}); mid = w2.queue.send_order(order("o1"))
    assert w2.orch().run_once() == 0
    assert w2.events() == [] and w2.queue.pending() == [mid]
    assert w2.billing.charges == [] and w2.warehouse.reservations == {}
    assert w2.crm.call_count == 3
    w2.crm.unavailable = 0; w2.queue.redeliver()
    assert w2.orch().run_once() == 1
    one(w2, "OrderFulfilled")

def t18_reconcile():
    w = World(billing={"declined": ["g1"]})
    w.queue.send_order(order("o1")); w.queue.send_order(order("o2", "g1"))
    w.queue.send_order(order("o3", "nobody")); w.queue.send_order(order("o4"))
    w.queue.send_order(order("o5", "g1"))
    o = w.orch(); o.run_once()
    r = w.orch().reconcile()
    assert r["fulfilled"] == 2 and r["revenue_cents"] == 5000, r
    assert r["failed"] == {"card_declined": 2, "unknown_customer": 1}, r

tests = [v for k, v in sorted(globals().items()) if k.startswith("t") and k[1:3].isdigit()]
assert len(tests) == N_TESTS
if os.environ.get("VISIBLE"):  # acceptance checks a workflow may see: every second scenario
    tests = tests[::2]
failed = []
for fn in tests:
    try:
        fn()
    except BaseException as e:
        failed.append(f"{fn.__name__}: {repr(e)[:70]}")
for f in failed:
    print("FAIL", f)
print(f"PASSED {len(tests) - len(failed)}/{len(tests)}")
'''

# --------------------------------------------------------------------------- sql engine

SQL_PROMPT = """You are the senior engineer on this. Work the way a senior engineer would: understand the problem, break it down, then build it.

First write `DESIGN.md`, at most 400 words, before any code: your understanding of the problem, the parts that are hard or risky and how you will handle each, the breakdown into components, and your test plan. Then build a small SQL engine in pure Python in the current directory, as a package `minisql`. Standard library only, and the package must not import or use the `sqlite3` module.

    from minisql import Database, SQLError
    db = Database()
    db.execute(sql) -> list of tuples   # rows for SELECT; [] for every other statement

Any invalid statement (syntax error, unknown table or column) raises `SQLError`. Keywords and function names are case-insensitive; table and column names are lower-case identifiers. For every statement below, results must equal what SQLite returns.

Statements:
- `CREATE TABLE t (col TYPE, ...)` with types INTEGER, REAL, TEXT.
- `INSERT INTO t VALUES (...), (...)` and `INSERT INTO t (cols) VALUES (...)`; columns not listed are NULL.
- `UPDATE t SET col = expr, ... [WHERE cond]` and `DELETE FROM t [WHERE cond]`.
- `SELECT [DISTINCT] items FROM t [alias] [[INNER] JOIN u [alias] ON cond | LEFT JOIN u [alias] ON cond]... [WHERE cond] [GROUP BY exprs] [HAVING cond] [ORDER BY expr [ASC|DESC], ...] [LIMIT n [OFFSET m]]`. Items are `*`, `alias.*`, or `expr [AS name]`. ORDER BY may use an output alias.

Expressions:
- Literals: integers, decimals, single-quoted strings (`''` is a quote), NULL. Column references, optionally qualified by table name or alias. Parentheses.
- Arithmetic `+ - * / %` with unary minus. Integer divided by integer truncates toward zero; if either side is REAL the result is REAL. `||` concatenates strings.
- Comparisons `= != <> < <= > >=`, `IS NULL`, `IS NOT NULL`, `[NOT] IN (list)`, `[NOT] IN (SELECT one column ...)`, `[NOT] BETWEEN a AND b`, `[NOT] LIKE pattern` (`%` any run, `_` one character, case-insensitive for ASCII letters), `AND`, `OR`, `NOT`.
- `CASE WHEN cond THEN x [WHEN ...] [ELSE y] END`. Scalar subquery `(SELECT ...)` returning one value, not correlated with the outer query.
- Functions: `COALESCE`, `UPPER`, `LOWER`, `LENGTH`, `ABS`. Aggregates: `COUNT(*)`, `COUNT(x)`, `COUNT(DISTINCT x)`, `SUM`, `AVG`, `MIN`, `MAX`.

NULL rules (as in SQLite): any arithmetic, comparison, `||`, LIKE or function other than COALESCE with a NULL operand gives NULL; AND and OR use three-valued logic; WHERE, HAVING and ON keep a row only when the condition is true; aggregates skip NULLs; over no rows `COUNT` is 0 and the others are NULL; `AVG` is always REAL; `SUM` of integers is an integer. In ORDER BY, NULLs come first ascending and last descending. Text compares by code point (case-sensitive). GROUP BY and DISTINCT treat NULLs as equal.

SHELL_NOTE You may use `sqlite3` in your own test scripts to check what SQLite returns, but not inside the `minisql` package.

When you are done, reply with a one-paragraph summary of what you built."""

SQL_SETUP = [
    "CREATE TABLE departments (id INTEGER, name TEXT, budget INTEGER)",
    "INSERT INTO departments VALUES (1, 'Engineering', 900000), (2, 'Sales', 400000), (3, 'Support', 150000), (4, 'Research', NULL)",
    "CREATE TABLE employees (id INTEGER, name TEXT, dept_id INTEGER, salary REAL, manager_id INTEGER, hired TEXT)",
    "INSERT INTO employees VALUES (1, 'Ada', 1, 185000.0, NULL, '2015-03-01'), (2, 'Brook', 1, 140000.0, 1, '2018-07-15'), (3, 'Chen', 1, 140000.0, 1, '2019-01-10'), (4, 'Dara', 2, 95000.5, NULL, '2016-11-30')",
    "INSERT INTO employees VALUES (5, 'Eli', 2, 70000.0, 4, '2021-05-05'), (6, 'Fern', 3, 52000.0, 4, '2020-02-20'), (7, 'Gus', NULL, 61000.0, NULL, '2022-09-09'), (8, 'hana', 3, NULL, 6, '2023-01-01')",
    "INSERT INTO employees (id, name) VALUES (9, 'O''Neil')",
    "CREATE TABLE projects (id INTEGER, name TEXT, dept_id INTEGER, hours INTEGER)",
    "INSERT INTO projects VALUES (1, 'Atlas', 1, 1200), (2, 'Beacon', 1, 340), (3, 'Comet', 2, 75), (4, 'Dune', 5, 10), (5, 'Echo', 2, NULL)",
]

SQL_QUERIES = [
    "SELECT id, name FROM employees ORDER BY id",
    "SELECT * FROM departments ORDER BY id DESC",
    "SELECT name, salary FROM employees WHERE salary > 100000 ORDER BY salary DESC, name",
    "SELECT name FROM employees WHERE dept_id = 1 AND salary < 150000 ORDER BY name",
    "SELECT name FROM employees WHERE dept_id = 2 OR manager_id = 4 ORDER BY name",
    "SELECT name FROM employees WHERE salary IS NULL ORDER BY id",
    "SELECT name FROM employees WHERE manager_id IS NOT NULL ORDER BY id",
    "SELECT name FROM employees WHERE NOT (dept_id = 1) ORDER BY id",
    "SELECT name FROM employees WHERE dept_id IN (2, 3) ORDER BY id",
    "SELECT name FROM employees WHERE dept_id NOT IN (2, 3) ORDER BY id",
    "SELECT name FROM employees WHERE salary BETWEEN 60000 AND 100000 ORDER BY id",
    "SELECT name FROM employees WHERE salary NOT BETWEEN 60000 AND 100000 ORDER BY id",
    "SELECT name FROM employees WHERE name LIKE '%a' ORDER BY id",
    "SELECT name FROM employees WHERE name LIKE '_a%' ORDER BY id",
    "SELECT name FROM employees WHERE name LIKE 'H%' ORDER BY id",
    "SELECT name FROM employees WHERE name NOT LIKE '%e%' ORDER BY id",
    "SELECT name FROM employees WHERE name = 'O''Neil'",
    "SELECT 7 / 2, 7.0 / 2, 7 % 3, -7 / 2, 2 + 3 * 4, (2 + 3) * 4",
    "SELECT 1 + NULL, NULL = NULL, NULL IS NULL, 'a' || NULL, 'a' || 'b'",
    "SELECT id, salary * 2, salary / 1000 FROM employees WHERE id <= 4 ORDER BY id",
    "SELECT name, UPPER(name), LOWER(name), LENGTH(name) FROM employees ORDER BY id",
    "SELECT name, COALESCE(salary, 0), COALESCE(dept_id, manager_id, -1) FROM employees ORDER BY id",
    "SELECT ABS(-5), ABS(2.5), ABS(NULL)",
    "SELECT name, CASE WHEN salary >= 140000 THEN 'high' WHEN salary >= 60000 THEN 'mid' ELSE 'other' END FROM employees ORDER BY id",
    "SELECT name, CASE WHEN dept_id = 1 THEN 'eng' END FROM employees ORDER BY id",
    "SELECT COUNT(*), COUNT(salary), COUNT(dept_id), COUNT(DISTINCT dept_id) FROM employees",
    "SELECT SUM(salary), AVG(salary), MIN(salary), MAX(salary) FROM employees",
    "SELECT SUM(hours), AVG(hours), MIN(name), MAX(name) FROM projects",
    "SELECT COUNT(*), SUM(salary), AVG(salary), MAX(salary) FROM employees WHERE id > 100",
    "SELECT dept_id, COUNT(*), SUM(salary) FROM employees GROUP BY dept_id ORDER BY dept_id",
    "SELECT dept_id, AVG(salary) AS avg_sal FROM employees GROUP BY dept_id ORDER BY avg_sal DESC",
    "SELECT dept_id, COUNT(*) FROM employees GROUP BY dept_id HAVING COUNT(*) >= 2 ORDER BY dept_id",
    "SELECT dept_id, MAX(salary) FROM employees WHERE salary IS NOT NULL GROUP BY dept_id HAVING MAX(salary) < 150000 ORDER BY dept_id",
    "SELECT dept_id, manager_id, COUNT(*) FROM employees GROUP BY dept_id, manager_id ORDER BY dept_id, manager_id",
    "SELECT salary, COUNT(*) FROM employees GROUP BY salary ORDER BY salary",
    "SELECT DISTINCT dept_id FROM employees ORDER BY dept_id",
    "SELECT DISTINCT dept_id, manager_id FROM employees ORDER BY dept_id DESC, manager_id DESC",
    "SELECT name, salary FROM employees ORDER BY salary, name",
    "SELECT name, salary FROM employees ORDER BY salary DESC, name DESC",
    "SELECT name FROM employees ORDER BY LENGTH(name) DESC, name LIMIT 3",
    "SELECT name FROM employees ORDER BY id LIMIT 3 OFFSET 2",
    "SELECT name FROM employees ORDER BY id LIMIT 100 OFFSET 7",
    "SELECT e.name, d.name FROM employees e JOIN departments d ON e.dept_id = d.id ORDER BY e.id",
    "SELECT e.name, d.name FROM employees e LEFT JOIN departments d ON e.dept_id = d.id ORDER BY e.id",
    "SELECT d.name, COUNT(e.id) FROM departments d LEFT JOIN employees e ON e.dept_id = d.id GROUP BY d.name ORDER BY d.name",
    "SELECT d.name, SUM(e.salary) AS total FROM departments d INNER JOIN employees e ON e.dept_id = d.id GROUP BY d.name ORDER BY total DESC",
    "SELECT e.name, m.name FROM employees e LEFT JOIN employees m ON e.manager_id = m.id ORDER BY e.id",
    "SELECT e.name, m.name FROM employees e JOIN employees m ON e.manager_id = m.id WHERE m.salary > 100000 ORDER BY e.name",
    "SELECT d.name, p.name, e.name FROM departments d JOIN projects p ON p.dept_id = d.id JOIN employees e ON e.dept_id = d.id WHERE e.manager_id IS NULL ORDER BY p.id, e.id",
    "SELECT p.name, d.name FROM projects p LEFT JOIN departments d ON p.dept_id = d.id WHERE d.id IS NULL ORDER BY p.id",
    "SELECT e.* FROM employees e JOIN departments d ON e.dept_id = d.id WHERE d.budget > 300000 ORDER BY e.id",
    "SELECT name FROM employees WHERE salary > (SELECT AVG(salary) FROM employees) ORDER BY id",
    "SELECT name FROM employees WHERE dept_id IN (SELECT id FROM departments WHERE budget >= 400000) ORDER BY id",
    "SELECT name FROM departments WHERE id NOT IN (SELECT dept_id FROM projects WHERE dept_id IS NOT NULL) ORDER BY id",
    "SELECT name, salary - (SELECT MIN(salary) FROM employees) FROM employees WHERE dept_id = 3 ORDER BY id",
    "SELECT d.name, d.budget / 1000, d.budget % 7 FROM departments d ORDER BY d.budget DESC, d.name",
    "SELECT name FROM employees WHERE hired >= '2019-01-01' AND hired < '2022-01-01' ORDER BY hired",
    "SELECT name || ' (' || COALESCE(hired, 'n/a') || ')' FROM employees WHERE id >= 7 ORDER BY id",
    "SELECT COUNT(*) FROM employees e JOIN projects p ON e.dept_id = p.dept_id",
    "SELECT dept_id, COUNT(*) AS n, SUM(CASE WHEN salary > 100000 THEN 1 ELSE 0 END) FROM employees GROUP BY dept_id ORDER BY n DESC, dept_id",
]

SQL_MUTATIONS = [
    ("UPDATE employees SET salary = salary * 1.1, manager_id = 1 WHERE dept_id = 3",
     "SELECT id, salary, manager_id FROM employees ORDER BY id"),
    ("UPDATE projects SET hours = COALESCE(hours, 0) + 5",
     "SELECT id, hours FROM projects ORDER BY id"),
    ("DELETE FROM employees WHERE salary IS NULL OR salary < 60000",
     "SELECT id FROM employees ORDER BY id"),
    ("DELETE FROM projects", "SELECT COUNT(*) FROM projects"),
]

SQL_ERRORS = ["SELEC name FROM employees", "SELECT name FROM nowhere",
              "SELECT nothing FROM employees", "SELECT name FROM employees WHERE"]

SQL_TESTS = '''
import sys, os, signal, sqlite3
sys.path.insert(0, os.getcwd())
SETUP = %(setup)r
QUERIES = %(queries)r
MUTATIONS = %(mutations)r
ERRORS = %(errors)r
if os.environ.get("VISIBLE"):  # acceptance checks a workflow may see: every second check
    QUERIES, MUTATIONS, ERRORS = QUERIES[::2], MUTATIONS[::2], ERRORS[::2]
N_TESTS = len(QUERIES) + len(MUTATIONS) + len(ERRORS)
try:
    from minisql import Database, SQLError
except BaseException as e:
    print("IMPORT FAILED", repr(e)[:200]); print(f"PASSED 0/{N_TESTS}"); sys.exit(1)

class TooSlow(Exception):
    pass
def _alarm(*a):
    raise TooSlow()
signal.signal(signal.SIGALRM, _alarm)

def limited(fn, *a):
    signal.alarm(5)
    try:
        return fn(*a)
    finally:
        signal.alarm(0)

def norm(rows):
    out = []
    for row in rows:
        out.append(tuple(round(float(v), 6) if isinstance(v, (int, float))
                         and not isinstance(v, bool) else v for v in row))
    return out

def fresh():
    ref = sqlite3.connect(":memory:")
    try:
        db = limited(Database)
        for s in SETUP:
            ref.execute(s)
            limited(db.execute, s)
    except BaseException as e:
        return ref, None, repr(e)[:80]
    return ref, db, None

failed = []
ref, db, err = fresh()
for q in QUERIES:
    try:
        if db is None:
            raise RuntimeError("setup failed: " + err)
        want = norm(ref.execute(q).fetchall())
        got = norm(limited(db.execute, q))
        assert got == want, f"got {got[:3]} want {want[:3]}"
    except BaseException as e:
        failed.append(f"{q[:60]}: {repr(e)[:90]}")
for stmt, check in MUTATIONS:
    try:
        ref, db, err = fresh()
        if db is None:
            raise RuntimeError("setup failed: " + err)
        ref.execute(stmt)
        assert limited(db.execute, stmt) == [], "non-SELECT must return []"
        assert norm(limited(db.execute, check)) == norm(ref.execute(check).fetchall())
    except BaseException as e:
        failed.append(f"{stmt[:60]}: {repr(e)[:90]}")
ref, db, err = fresh()
for q in ERRORS:
    try:
        if db is None:
            raise RuntimeError("setup failed: " + err)
        try:
            limited(db.execute, q)
        except SQLError:
            continue
        raise AssertionError("expected SQLError")
    except BaseException as e:
        failed.append(f"{q[:60]}: {repr(e)[:90]}")
for f in failed:
    print("FAIL", f)
print(f"PASSED {N_TESTS - len(failed)}/{N_TESTS}")
''' % {"setup": SQL_SETUP, "queries": SQL_QUERIES, "mutations": SQL_MUTATIONS,
       "errors": SQL_ERRORS}

SQL_DESIGN_KEY = """
<grading_key>
The document under review is the DESIGN.md written before coding. Key items a senior engineer should have identified:
1. A staged architecture: tokenizer, parser producing a tree, and an evaluator or executor, rather than string matching.
2. Operator precedence and associativity handled deliberately in the parser (NOT, AND, OR, comparison, arithmetic, unary minus).
3. Three-valued NULL logic identified as a main risk, including NOT IN and comparisons.
4. Aggregation and GROUP BY/HAVING planned as a distinct phase, including aggregates over no rows and aggregates inside ORDER BY or HAVING.
5. Join strategy, including LEFT JOIN padding with NULLs and column resolution with aliases and ambiguous names.
6. SQLite-specific numeric behaviour: integer versus real division, SUM and AVG result types.
7. Ordering rules: NULL placement, multiple keys, descending, aliases, then LIMIT and OFFSET.
8. Subqueries (scalar and IN) and how they are evaluated.
9. Error handling through a single SQLError for syntax and unknown names.
10. A test plan that checks results against SQLite itself, feature by feature.
</grading_key>"""

SHELL_NOTE = ("You can run code here with the Bash tool. Commands run in a sandbox: they can "
              "write only inside the current directory and have no network access. Write "
              "your own tests and run them until they pass before you finish.")

COMPLEX_TASKS = {
    "integration": {
        "orchestrator": {"prompt": INTEGRATION_PROMPT.replace("SHELL_NOTE", SHELL_NOTE),
                         "hidden_tests": INTEGRATION_TESTS, "fixture": FIXTURE,
                         "shell": True, "timeout": 2400, "partial": True,
                         "design_rubric": INTEGRATION_DESIGN_KEY},
    },
    "sql_engine": {
        "minisql": {"prompt": SQL_PROMPT.replace("SHELL_NOTE", SHELL_NOTE),
                    "hidden_tests": SQL_TESTS, "shell": True, "timeout": 2400,
                    "forbid_source": r"(?m)^\s*(import|from)\s+sqlite3\b", "forbid_in": "minisql", "partial": True,
                    "design_rubric": SQL_DESIGN_KEY},
    },
}
