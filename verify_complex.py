"""Check the complex-task hidden tests without any model: a reference orchestrator must pass
all integration scenarios, a deliberately naive one must fail some, and the SQL harness must
give full marks to an adapter that simply delegates to SQLite (proving every query is valid).
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import complex_tasks as c

REFERENCE = '''
from decimal import Decimal, ROUND_HALF_UP
from systems.errors import *
FINAL = ("OrderFulfilled", "OrderFailed")
class Orchestrator:
    def __init__(self, crm, billing, warehouse, queue, clock):
        self.crm, self.billing, self.warehouse = crm, billing, warehouse
        self.queue, self.clock = queue, clock
    def run_once(self):
        n = 0
        for msg in self.queue.receive():
            if self._handle(msg["order"]):
                self.queue.ack(msg["message_id"]); n += 1
        return n
    def _done(self, oid):
        return any(e.get("order_id") == oid and e.get("type") in FINAL
                   for e in self.queue.published)
    def _fail(self, oid, reason):
        self.queue.publish({"type": "OrderFailed", "order_id": oid, "reason": reason})
        return True
    def _retry(self, fn, *a):
        attempts = 0
        while True:
            try:
                return fn(*a)
            except RateLimited as e:
                self.clock.sleep(e.retry_after)
            except Unavailable:
                attempts += 1
                if attempts >= 3:
                    raise
                self.clock.sleep(1)
    def _handle(self, order):
        oid, cid = order["order_id"], order["customer_id"]
        if self._done(oid):
            return True
        try:
            cust = self._retry(self.crm.get_customer, cid)
        except NotFound:
            return self._fail(oid, "unknown_customer")
        except Unavailable:
            return False
        total = sum(Decimal(i["unit_price"]) * i["qty"] for i in order["items"]) * 100
        if cust["tier"] == "gold":
            total *= Decimal("0.9")
        cents = MONEY
        job = self.warehouse.reserve(oid, [{"sku": i["sku"], "qty": i["qty"]}
                                           for i in order["items"]])
        waited = 0
        while True:
            st = self.warehouse.job_status(job)
            if st["state"] == "done":
                break
            if st["state"] == "failed":
                return self._fail(oid, "out_of_stock")
            if waited >= 10:
                self.warehouse.release(oid)
                return self._fail(oid, "warehouse_timeout")
            self.clock.sleep(1); waited += 1
        key, charge = f"order-{oid}", None
        for _ in range(3):
            try:
                charge = self.billing.charge(cid, cents, KEY); break
            except CardDeclined:
                self.warehouse.release(oid)
                return self._fail(oid, "card_declined")
            except Timeout:
                try:
                    charge = self.billing.get_charge_by_key(key); break
                except NotFound:
                    pass
        if charge is None:
            self.warehouse.release(oid)
            return self._fail(oid, "payment_unavailable")
        try:
            self.warehouse.confirm(oid)
        except ReservationExpired:
            self._retry(self.billing.refund, charge["charge_id"], f"refund-{oid}")
            return self._fail(oid, "reservation_expired")
        self.queue.publish({"type": "OrderFulfilled", "order_id": oid,
                            "charge_id": charge["charge_id"], "amount_cents": cents})
        return True
    def reconcile(self):
        out = {"fulfilled": 0, "failed": {}, "revenue_cents": 0}
        for e in self.queue.published:
            if e["type"] == "OrderFulfilled":
                out["fulfilled"] += 1; out["revenue_cents"] += e["amount_cents"]
            elif e["type"] == "OrderFailed":
                out["failed"][e["reason"]] = out["failed"].get(e["reason"], 0) + 1
        return out
'''
GOOD = (REFERENCE.replace("MONEY", 'int(total.quantize(Decimal("1"), rounding=ROUND_HALF_UP))')
        .replace("KEY", "key"))
# Naive: float rounding, and a fresh idempotency key on every attempt (double-charge risk).
NAIVE = (REFERENCE.replace("MONEY", "int(round(float(total)))")
         .replace("KEY", 'key + str(self.clock.now) + str(_)'))

SQL_ADAPTER = '''
import sqlite3 as _s
class SQLError(Exception):
    pass
class Database:
    def __init__(self):
        self.c = _s.connect(":memory:")
    def execute(self, sql):
        try:
            cur = self.c.execute(sql)
            return cur.fetchall() if sql.lstrip().upper().startswith("SELECT") else []
        except _s.Error as e:
            raise SQLError(str(e))
'''


def run(files, tests):
    d = Path(tempfile.mkdtemp(prefix="verify-"))
    for rel, content in files.items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
    (d / "_t.py").write_text(tests)
    p = subprocess.run([sys.executable, "-I", "_t.py"], capture_output=True, text=True, cwd=d)
    return (p.stdout.strip() or p.stderr.strip()).splitlines()


base = dict(c.FIXTURE)
base["integration/__init__.py"] = ""
print("integration, reference solution:", run({**base, "integration/orchestrator.py": GOOD},
                                              c.INTEGRATION_TESTS)[-1])
out = run({**base, "integration/orchestrator.py": NAIVE}, c.INTEGRATION_TESTS)
print("integration, naive solution:    ", out[-1])
for line in out[:-1]:
    print("   ", line[:130])
out = run({"minisql/__init__.py": SQL_ADAPTER}, c.SQL_TESTS)
print("sql harness, SQLite-backed adapter:", out[-1])
for line in out[:-1]:
    print("   ", line[:160])
