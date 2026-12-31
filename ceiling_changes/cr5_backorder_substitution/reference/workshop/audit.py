"""Append-only, hash-chained event log."""

import hashlib
import json
from dataclasses import dataclass
from datetime import date

from .errors import IntegrityError, ValidationError
from .serial import parse_date


def _digest(seq, on, kind, ref, data, prev_hash):
    payload = json.dumps(
        [seq, on.isoformat(), kind, ref, data, prev_hash],
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class AuditEvent:
    seq: int
    on: date
    kind: str
    ref: str
    data: dict
    prev_hash: str
    hash: str

    def to_dict(self):
        return {
            "seq": self.seq,
            "on": self.on.isoformat(),
            "kind": self.kind,
            "ref": self.ref,
            "data": json.loads(json.dumps(self.data)),
            "prev_hash": self.prev_hash,
            "hash": self.hash,
        }


class AuditLog:
    """Events can be appended and read, never changed or removed."""

    def __init__(self):
        self._events = []

    def __len__(self):
        return len(self._events)

    def append(self, on, kind, ref, data=None):
        """Record an event and return it."""
        if not kind or not ref:
            raise ValidationError("audit events need a kind and a reference")
        try:
            frozen = json.loads(json.dumps(data or {}, sort_keys=True))
        except (TypeError, ValueError):
            raise ValidationError("audit data must be JSON-compatible")
        seq = len(self._events) + 1
        prev_hash = self._events[-1].hash if self._events else ""
        event = AuditEvent(
            seq=seq,
            on=on,
            kind=kind,
            ref=ref,
            data=frozen,
            prev_hash=prev_hash,
            hash=_digest(seq, on, kind, ref, frozen, prev_hash),
        )
        self._events.append(event)
        return event

    def events(self, kind=None, ref=None):
        """Events in sequence order, optionally filtered by kind and reference."""
        return tuple(
            event
            for event in self._events
            if (kind is None or event.kind == kind)
            and (ref is None or event.ref == ref)
        )

    def kinds(self, ref=None):
        return [event.kind for event in self.events(ref=ref)]

    def verify(self):
        """Raise IntegrityError unless numbering and hash chain are intact."""
        prev_hash = ""
        for position, event in enumerate(self._events, start=1):
            if event.seq != position:
                raise IntegrityError("audit sequence broken at %d" % position)
            if event.prev_hash != prev_hash:
                raise IntegrityError("audit chain broken at %d" % position)
            expected = _digest(
                event.seq, event.on, event.kind, event.ref, event.data, prev_hash
            )
            if event.hash != expected:
                raise IntegrityError("audit event %d was altered" % position)
            prev_hash = event.hash

    def to_list(self):
        return [event.to_dict() for event in self._events]

    @classmethod
    def from_list(cls, items):
        """Rebuild a log from saved events and verify it."""
        log = cls()
        for item in items:
            try:
                event = AuditEvent(
                    seq=item["seq"],
                    on=parse_date(item["on"]),
                    kind=item["kind"],
                    ref=item["ref"],
                    data=item["data"],
                    prev_hash=item["prev_hash"],
                    hash=item["hash"],
                )
            except (KeyError, TypeError):
                raise IntegrityError("malformed audit event")
            log._events.append(event)
        log.verify()
        return log
