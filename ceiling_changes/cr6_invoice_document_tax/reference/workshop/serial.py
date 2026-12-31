"""Conversion between dataclass records and plain JSON-compatible data."""

import dataclasses
from datetime import date

from .errors import SchemaError


def to_plain(value):
    """Convert dataclasses, dates and containers into JSON-compatible data."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: to_plain(getattr(value, field.name))
            for field in dataclasses.fields(value)
        }
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (list, tuple)):
        return [to_plain(item) for item in value]
    if isinstance(value, dict):
        return {key: to_plain(item) for key, item in value.items()}
    return value


def parse_date(text):
    """Parse an ISO date string, raising SchemaError when malformed."""
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError):
        raise SchemaError("invalid date: %r" % (text,))


def from_plain(cls, data, dates=(), nested=None):
    """Build dataclass ``cls`` from plain data.

    ``dates`` names the fields holding ISO dates; ``nested`` maps a field
    name to the loader applied to each item of that list field.
    """
    if not isinstance(data, dict):
        raise SchemaError("%s record must be an object" % cls.__name__)
    known = {field.name for field in dataclasses.fields(cls)}
    unknown = sorted(set(data) - known)
    if unknown:
        raise SchemaError(
            "%s has unknown fields: %s" % (cls.__name__, ", ".join(unknown))
        )
    kwargs = dict(data)
    for name in dates:
        if kwargs.get(name) is not None:
            kwargs[name] = parse_date(kwargs[name])
    for name, loader in (nested or {}).items():
        kwargs[name] = [loader(item) for item in kwargs.get(name, [])]
    try:
        return cls(**kwargs)
    except TypeError as exc:
        raise SchemaError("%s: %s" % (cls.__name__, exc))
