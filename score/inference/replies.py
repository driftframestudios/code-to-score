"""Validate the musical choices supplied by a model or a recorded answer."""

import json
from collections.abc import Collection, Mapping

from .protocol import Refusal, ReplyError

RESULT_BYTES = 256


def _unique(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise Refusal.DUPLICATE.error()
    return fields


def provider_object(raw: bytes | bytearray) -> dict:
    """Decode an already bounded provider envelope separately from its musical content."""
    try:
        return _parse(raw.decode())
    except UnicodeError:
        raise Refusal.MALFORMED.error() from None


def check_size(content: str, *, limit: int = RESULT_BYTES) -> None:
    """Bound the UTF-8 payload before parsing or sending it to an SDK."""
    if not isinstance(content, str):
        raise Refusal.INCOMPLETE.error()
    try:
        if len(content) > limit or len(content.encode()) > limit:
            raise Refusal.TOO_LARGE.error()
    except UnicodeError:
        raise Refusal.MALFORMED.error() from None


def read_object(content: str, *, limit: int = RESULT_BYTES) -> dict:
    """Read one object. Preserve duplicate keys until checked."""
    check_size(content, limit=limit)
    return _parse(content)


def _parse(content: str) -> dict:
    try:
        fields = json.loads(content, object_pairs_hook=_unique)
    except ReplyError:
        raise
    except (ValueError, RecursionError):
        raise Refusal.MALFORMED.error() from None
    if type(fields) is not dict:
        raise Refusal.MALFORMED.error()
    return fields


def choice_schema(choices: Mapping[str, Collection[str | int]]) -> dict:
    """Build a flat response schema from this request's permitted values."""
    if not choices:
        raise ValueError("Offer at least one musical decision.")
    properties = {}
    for field, offered in choices.items():
        values = list(offered)
        if (
            isinstance(offered, (str, bytes))
            or not values
            or type(values[0]) not in (str, int)
            or any(type(value) is not type(values[0]) for value in values)
        ):
            raise ValueError("Give each field a list of strings or a list of integers.")
        properties[field] = {
            "type": "integer" if type(values[0]) is int else "string",
            "enum": values,
        }
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def read_choices(content: str, schema: dict, *, limit: int = RESULT_BYTES) -> dict:
    """Use the same choices for the request and the reply. True compares equal to 1 in Python.

    >>> allowed = choice_schema({"step": [1, 4]})
    >>> read_choices('{"step": 1}', allowed)
    {'step': 1}
    >>> try:
    ...     read_choices('{"step": true}', allowed)
    ... except ReplyError as failure:
    ...     print(failure.code, failure.reason)
    reply choice
    """
    values = read_object(content, limit=limit)
    fields = schema["properties"]
    if values.keys() != fields.keys():
        raise Refusal.FIELDS.error()
    for key, value in values.items():
        if not any(type(value) is type(v) and v == value for v in fields[key]["enum"]):
            raise Refusal.CHOICE.error()
    return values
