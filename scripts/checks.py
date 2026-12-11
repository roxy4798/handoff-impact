"""Input checks shared by the bundled analyzer and evaluator."""
import hashlib
import re


def record(value, required, optional=()):
    if not isinstance(value, dict) or not set(required) <= value.keys():
        raise ValueError("expected object with fields " + ", ".join(required))
    if value.keys() - set(required) - set(optional):
        raise ValueError("unexpected object property")


def string(value, field, limit, minimum=0):
    if not isinstance(value, str) or not minimum <= len(value) <= limit:
        raise ValueError(f"{field} must be text of length {minimum}..{limit}")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError(f"{field} contains an unpaired surrogate") from None
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", value):
        raise ValueError("invalid identifier")
    return value


def array(value, field, minimum, maximum):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise ValueError(f"{field} must be an array of length {minimum}..{maximum}")
    return value


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
