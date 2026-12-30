"""Senior-level tasks for compare_models.py: architecture design, design review, multi-file build."""

ARCH_JUDGE = """You are a principal engineer grading one response to a senior-level task. You do not know who wrote it.

<task_and_grading_key>
{task}
</task_and_grading_key>

<response>
{response}
</response>

Measured word count of the response: {words}.

Work through the grading key item by item, marking each as covered correctly, covered wrongly,
or missed. List any claim that is technically wrong or any arithmetic that does not hold.
Then score from 1 to 10 twice. ACCURACY: start from the share of key items covered correctly
(all = 10, half = 5), and subtract 1 for each materially wrong claim. SCORE: overall quality
at senior+ level: prioritisation, concrete failure scenarios, justified trade-offs, scope
judgement, clarity and staying within the length limit. Be strict: 10 means you would approve
it unchanged. End with exactly these lines:
ACCURACY: <1-10>
SCORE: <1-10>"""

DESIGN_PROMPT = """Write a design document, maximum 900 words, for the following system. You are the tech lead.

Requirements:
- A notification delivery platform for 50 million users, sending 2 billion notifications a day across push (APNs, FCM) and SMS. Peak ingest is 150,000 per second.
- Transactional notifications (login codes, payment alerts) must go from accepted to handed to the provider in under 5 seconds at p99.
- Marketing campaigns of up to 30 million recipients must complete within one hour and must never delay transactional traffic.
- Delivery is at-least-once, but a user must not visibly receive the same notification twice.
- Per-user rate limits and quiet hours apply in the user's local time zone. Transactional notifications ignore quiet hours.
- Providers have their own rate limits and fail independently, sometimes for an hour.
- EU users' personal data must stay in the EU. A deletion request must be fully honoured within 30 days.
- The team is six engineers and the first production release is due in two quarters.

Cover: architecture and data flow, data model and partitioning, failure handling, the main trade-offs with the alternative you rejected, a phased delivery plan, and what you would deliberately not build in the first release."""

DESIGN_KEY = """
<grading_key>
1. Separates transactional from bulk traffic (separate queues/priorities/capacity) so campaigns cannot delay transactional.
2. Deduplication via an idempotency key or dedupe store, with a stated window, to reconcile at-least-once with no visible duplicates.
3. Per-provider rate limiting plus circuit breaking or backpressure, with retries using backoff and a dead-letter path.
4. Handles an hour-long provider outage: buffering, expiry (TTL) of stale notifications such as login codes, and fallback or drop policy.
5. Quiet hours and per-user limits evaluated in the user's time zone, with deferred delivery, and transactional exempt.
6. Campaign fan-out design: expanding 30M recipients without a hot partition, and the throughput arithmetic (30M in an hour is about 8,300 per second).
7. Capacity sanity: 2B per day is about 23,000 per second average against a 150,000 per second peak, and sizing follows from it.
8. EU data residency: regional deployment or data partitioning so EU personal data stays in the EU.
9. Deletion within 30 days covering derived stores, logs, queues and backups, not only the primary database.
10. Partitioning or sharding key chosen with reasoning (for example by user id) and ordering implications.
11. Observability: SLOs for the 5 second p99, queue lag, and per-provider error rates.
12. Scope judgement for six engineers in two quarters: buys or reuses managed infrastructure, names things deliberately left out.
13. At least one real trade-off with the rejected alternative and why.
14. A phased plan with an early slice that de-risks the hardest requirement.
</grading_key>"""

REVIEW_PROMPT = """You are reviewing this proposed design as a principal engineer. List the most serious problems in priority order. For each, give the concrete failure scenario and a specific fix. Maximum 600 words.

<proposed_design>
Orders service for a retailer, 40,000 orders per second at peak, active in two regions.

A. Placing an order: the request handler inserts the order row into Postgres and commits, then publishes an OrderPlaced event to Kafka. If the publish fails we log the error and return success, since the order is safely stored.

B. The orders topic has a single partition so that all consumers see a global order of events.

C. Inventory: before decrementing stock, a worker takes a lock with Redis SET NX and a 30 second expiry on our Redis primary (which has one asynchronous replica), does the decrement in Postgres, then deletes the lock.

D. Both regions accept order status updates. When they conflict, the row with the later updated_at wins; updated_at is set by the application server that handled the write.

E. Checkout calls pricing, tax, fraud, inventory and payment in sequence over HTTP. For resilience, every service retries a failed downstream call three times immediately.

F. Payment: if the payment provider does not respond within 2 seconds we send the charge again with a fresh request id, up to three times.

G. Prices are cached in each pricing instance's memory for 24 hours, because price changes are rare.

H. Orders are fetched at GET /orders/{id} where id is the auto-increment primary key. The endpoint requires a valid login session.
</proposed_design>"""

REVIEW_KEY = """
<grading_key>
A. Dual write without a transactional outbox or change-data-capture: the event can be lost after commit, so downstream systems never hear of the order.
B. One partition cannot carry 40,000 orders per second or allow parallel consumers; partition by order or customer key, since only per-key ordering is needed.
C. The lock is unsafe: it can expire during a pause or be lost on failover to the async replica, and there is no fencing token, so two workers decrement and stock is oversold. Fix with a conditional or atomic database update or fencing.
D. Last-write-wins on application wall-clock time loses updates under clock skew; needs a single writer per order, version numbers, or a proper conflict rule.
E. Immediate retries at every layer multiply load (up to 3^5 = 243 attempts) and cause retry storms; also a long synchronous chain multiplies latency and unavailability. Fix with timeouts, backoff with jitter, retry budgets, retrying at one layer.
F. Retrying a charge with a new request id can double or triple charge the customer; needs a stable idempotency key and reconciliation.
G. A 24 hour local cache with no invalidation charges stale prices and differs between instances; needs invalidation, short TTL, or versioned prices.
H. Authenticated but not authorised: any logged-in user can read any order by guessing sequential ids (IDOR); check ownership and avoid guessable ids.
</grading_key>"""

BUILD_PROMPT = """Build a small Python package in the current directory. Create the files; do not just describe them. Standard library only, Python 3.10+. You cannot run code here, so reason carefully about correctness before you finish.

Package layout: `ledger/__init__.py` (exports `Ledger` and `EventStore`), `ledger/errors.py`, and any other modules you want inside `ledger/`.

`ledger.errors`: `LedgerError(Exception)` and these subclasses of it: `AccountNotFound`, `AccountExists`, `InsufficientFunds`, `InvalidAmount`, `InvalidTransfer`, `IdempotencyConflict`, `ConcurrencyError`.

`EventStore()` is an in-memory, append-only store of streams of event dicts.
- `append(stream_id, events, expected_version) -> int`: appends the list of events if the stream's current version equals `expected_version`, and returns the new version; otherwise raises `ConcurrencyError` and appends nothing. A stream's version is the number of events in it; a stream that does not exist has version 0.
- `read(stream_id) -> list`: the stream's events in order, as a new list each call ([] if the stream does not exist). Changing the returned list must not change the store.
- `version(stream_id) -> int`.

`Ledger(store)` holds money in integer cents. All of its state must be derived from the store: a second `Ledger` created later over the same store must behave exactly as the first would, including idempotency. Each account's events live in the stream whose id is the account id. You may use additional streams whose ids start with `$`.
- `open_account(account_id, command_id) -> int`: returns 0. Raises `AccountExists` if the account already exists.
- `deposit(account_id, amount, command_id) -> int` and `withdraw(account_id, amount, command_id) -> int`: return the account's new balance. `withdraw` raises `InsufficientFunds` if the balance is too low.
- `transfer(src, dst, amount, command_id) -> int`: moves money and returns the source's new balance. Raises `InvalidTransfer` if `src == dst`. It is atomic: on any error neither account's stream changes.
- `balance(account_id) -> int`, `history(account_id) -> list`: the account's events in order. Every event dict has a `"type"`, one of `"AccountOpened"`, `"Deposited"`, `"Withdrawn"`, `"TransferSent"`, `"TransferReceived"`; every event except `AccountOpened` has an integer `"amount"`.
- Any operation naming an account that does not exist raises `AccountNotFound`.
- `amount` must be an `int` greater than zero and not a `bool`; anything else raises `InvalidAmount`, checked before everything else.
- Idempotency: every command has a `command_id` string. Repeating a command that succeeded, with the same operation and the same arguments, returns the original result and appends nothing, even if balances have changed since. Reusing a `command_id` of a succeeded command with a different operation or different arguments raises `IdempotencyConflict`. A command that raised an error is not remembered; its `command_id` may be used again.

When you are done, reply with a one-paragraph summary of the files you created."""

BUILD_TESTS = r'''
import sys, os
sys.path.insert(0, os.getcwd())
results = []
try:
    from ledger import Ledger, EventStore
    from ledger.errors import (LedgerError, AccountNotFound, AccountExists, InsufficientFunds,
                               InvalidAmount, InvalidTransfer, IdempotencyConflict,
                               ConcurrencyError)
except BaseException as e:
    print("IMPORT FAILED", repr(e)[:200]); print("PASSED 0/18"); sys.exit(1)

def raises(exc, f, *a):
    try:
        f(*a)
    except exc:
        return
    except Exception as e:
        raise AssertionError(f"expected {exc.__name__}, got {type(e).__name__}")
    raise AssertionError(f"expected {exc.__name__}")

def new(*accounts):
    s = EventStore(); l = Ledger(s)
    for a in accounts:
        l.open_account(a, "open-" + a)
    return s, l

def t_open_and_balance():
    s, l = new()
    assert l.open_account("a", "c1") == 0 and l.balance("a") == 0

def t_deposit_withdraw():
    s, l = new("a")
    assert l.deposit("a", 500, "d1") == 500
    assert l.withdraw("a", 120, "w1") == 380 and l.balance("a") == 380

def t_account_exists():
    s, l = new("a")
    raises(AccountExists, l.open_account, "a", "other")

def t_account_not_found():
    s, l = new("a")
    raises(AccountNotFound, l.deposit, "zz", 5, "d")
    raises(AccountNotFound, l.withdraw, "zz", 5, "w")
    raises(AccountNotFound, l.balance, "zz")
    raises(AccountNotFound, l.history, "zz")

def t_invalid_amount():
    s, l = new("a")
    for i, bad in enumerate([0, -5, 1.5, "10", True, None]):
        raises(InvalidAmount, l.deposit, "a", bad, f"b{i}")
    raises(InvalidAmount, l.deposit, "zz", 0, "bz")
    raises(InvalidAmount, l.transfer, "a", "a", 0, "bt")

def t_insufficient_funds():
    s, l = new("a")
    l.deposit("a", 100, "d1"); v = s.version("a")
    raises(InsufficientFunds, l.withdraw, "a", 101, "w1")
    assert l.balance("a") == 100 and s.version("a") == v and len(l.history("a")) == 2

def t_idempotent_deposit():
    s, l = new("a")
    assert l.deposit("a", 100, "d1") == 100
    l.deposit("a", 50, "d2")
    assert l.deposit("a", 100, "d1") == 100
    assert l.balance("a") == 150 and s.version("a") == 3

def t_idempotency_conflict_args():
    s, l = new("a")
    l.deposit("a", 100, "d1")
    raises(IdempotencyConflict, l.deposit, "a", 200, "d1")
    assert l.balance("a") == 100

def t_idempotency_conflict_operation():
    s, l = new("a", "b")
    l.deposit("a", 100, "d1")
    raises(IdempotencyConflict, l.withdraw, "a", 100, "d1")
    raises(IdempotencyConflict, l.deposit, "b", 100, "d1")

def t_failed_command_not_remembered():
    s, l = new("a")
    raises(InsufficientFunds, l.withdraw, "a", 10, "w1")
    l.deposit("a", 50, "d1")
    assert l.withdraw("a", 10, "w1") == 40

def t_transfer():
    s, l = new("a", "b")
    l.deposit("a", 300, "d1")
    assert l.transfer("a", "b", 120, "t1") == 180
    assert l.balance("a") == 180 and l.balance("b") == 120
    assert l.history("a")[-1]["type"] == "TransferSent" and l.history("a")[-1]["amount"] == 120
    assert l.history("b")[-1]["type"] == "TransferReceived" and l.history("b")[-1]["amount"] == 120

def t_transfer_insufficient_is_atomic():
    s, l = new("a", "b")
    l.deposit("a", 50, "d1"); va, vb = s.version("a"), s.version("b")
    raises(InsufficientFunds, l.transfer, "a", "b", 51, "t1")
    assert (s.version("a"), s.version("b")) == (va, vb) and l.balance("b") == 0

def t_transfer_same_account():
    s, l = new("a")
    l.deposit("a", 50, "d1")
    raises(InvalidTransfer, l.transfer, "a", "a", 10, "t1")

def t_transfer_unknown_destination():
    s, l = new("a")
    l.deposit("a", 50, "d1"); va = s.version("a")
    raises(AccountNotFound, l.transfer, "a", "nope", 10, "t1")
    assert s.version("a") == va and l.balance("a") == 50

def t_transfer_idempotent():
    s, l = new("a", "b")
    l.deposit("a", 300, "d1")
    assert l.transfer("a", "b", 100, "t1") == 200
    assert l.transfer("a", "b", 100, "t1") == 200
    assert l.balance("a") == 200 and l.balance("b") == 100

def t_rebuild_from_store():
    s, l = new("a", "b")
    l.deposit("a", 300, "d1"); l.transfer("a", "b", 100, "t1")
    l2 = Ledger(s)
    assert l2.balance("a") == 200 and l2.balance("b") == 100
    assert l2.deposit("a", 300, "d1") == 300 and l2.balance("a") == 200
    assert l2.transfer("a", "b", 100, "t1") == 200 and l2.balance("b") == 100
    raises(IdempotencyConflict, l2.deposit, "a", 1, "d1")
    raises(AccountExists, l2.open_account, "a", "again")

def t_event_store():
    s = EventStore()
    assert s.version("x") == 0 and s.read("x") == []
    assert s.append("x", [{"type": "E"}], 0) == 1
    raises(ConcurrencyError, s.append, "x", [{"type": "F"}], 0)
    assert s.version("x") == 1
    got = s.read("x"); got.append({"type": "junk"})
    assert len(s.read("x")) == 1
    assert s.append("x", [{"type": "G"}, {"type": "H"}], 1) == 3

def t_history_and_errors():
    s, l = new("a")
    l.deposit("a", 10, "d1"); l.withdraw("a", 4, "w1")
    assert [e["type"] for e in l.history("a")] == ["AccountOpened", "Deposited", "Withdrawn"]
    assert [e["amount"] for e in l.history("a")[1:]] == [10, 4]
    for e in (AccountNotFound, AccountExists, InsufficientFunds, InvalidAmount,
              InvalidTransfer, IdempotencyConflict, ConcurrencyError):
        assert issubclass(e, LedgerError)

tests = [v for k, v in sorted(globals().items()) if k.startswith("t_")]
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

SENIOR_TASKS = {
    "architecture": {
        "design_doc": {"prompt": DESIGN_PROMPT, "rubric": DESIGN_KEY, "judge_prompt": ARCH_JUDGE},
        "design_review": {"prompt": REVIEW_PROMPT, "rubric": REVIEW_KEY,
                          "judge_prompt": ARCH_JUDGE},
    },
    # Agentic: the model gets file tools (no shell) in an empty folder, then hidden tests run.
    "build": {
        "ledger": {"prompt": BUILD_PROMPT, "hidden_tests": BUILD_TESTS},
    },
}
SHELL_NOTE = ("You can run code here with the Bash tool. Commands run in a sandbox: they can "
              "write only inside the current directory and have no network access. Write "
              "your own tests and run them until they pass before you finish.")
assert "You cannot run code here, so reason carefully about correctness before you finish." in BUILD_PROMPT
SENIOR_TASKS["build_shell"] = {
    "ledger": {"prompt": BUILD_PROMPT.replace(
        "You cannot run code here, so reason carefully about correctness before you finish.",
        SHELL_NOTE), "hidden_tests": BUILD_TESTS, "shell": True},
}
SENIOR_JUDGED = {"architecture"}
