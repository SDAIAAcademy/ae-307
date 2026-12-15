"""A small subset of the Common Expression Language (CEL), enough for the device selectors
and admission policies of the labs. Supported: && || ! == != < <= > >= in, + - * /,
string and number literals, lists, field and index access, has(), size(),
startsWith/endsWith/contains/matches, exists()/all() on lists and maps, quantity("40Gi")
with compareTo(). Anything else is refused with a message."""

from __future__ import annotations

import ast
import re

_UNITS = {"Ki": 2**10, "Mi": 2**20, "Gi": 2**30, "Ti": 2**40, "k": 1e3, "M": 1e6, "G": 1e9, "T": 1e12, "m": 1e-3}


class CelError(Exception):
    pass


def parse_quantity(text) -> float:
    """'500m' -> 0.5, '16Gi' -> 17179869184.0, 4 -> 4.0"""
    if isinstance(text, Quantity):
        return text.value
    if isinstance(text, (int, float)):
        return float(text)
    m = re.fullmatch(r"\s*([0-9.]+)\s*([A-Za-z]*)\s*", str(text))
    if not m or (m.group(2) and m.group(2) not in _UNITS):
        raise CelError(f"not a quantity: {text!r}")
    return float(m.group(1)) * _UNITS.get(m.group(2), 1)


class Quantity:
    def __init__(self, text):
        self.text, self.value = str(text), parse_quantity(text)

    def compareTo(self, other):  # noqa: N802 (the CEL name)
        o = parse_quantity(other)
        return (self.value > o) - (self.value < o)

    def isGreaterThan(self, other):  # noqa: N802
        return self.value > parse_quantity(other)

    def isLessThan(self, other):  # noqa: N802
        return self.value < parse_quantity(other)

    def __eq__(self, other):
        try:
            return self.value == parse_quantity(other)
        except CelError:
            return False

    def __repr__(self):
        return f'quantity("{self.text}")'


class Str(str):
    def startsWith(self, p):  # noqa: N802
        return self.startswith(p)

    def endsWith(self, p):  # noqa: N802
        return self.endswith(p)

    def contains(self, p):
        return p in self

    def matches(self, pattern):
        return re.search(pattern, self) is not None

    def size(self):
        return len(self)


def wrap(value):
    if isinstance(value, (dict, list)):
        return Obj(value)
    if isinstance(value, str) and not isinstance(value, Str):
        return Str(value)
    return value


class Obj:
    """A map or a list as CEL sees it: fields by name or by index; a missing field is an error."""

    def __init__(self, raw):
        object.__setattr__(self, "_raw", raw)

    def __getattr__(self, name):
        raw = object.__getattribute__(self, "_raw")
        if name.startswith("_"):
            raise AttributeError(name)
        if isinstance(raw, dict):
            if name in raw:
                return wrap(raw[name])
            raise CelError(f"no such key: {name}")
        raise CelError(f"a list has no field {name!r}")

    def __getitem__(self, key):
        raw = object.__getattribute__(self, "_raw")
        try:
            return wrap(raw[key])
        except (KeyError, IndexError, TypeError):
            raise CelError(f"no such key: {key}") from None

    def __contains__(self, key):
        return key in object.__getattribute__(self, "_raw")

    def __iter__(self):
        return (wrap(v) for v in object.__getattribute__(self, "_raw"))

    def __eq__(self, other):
        raw = object.__getattribute__(self, "_raw")
        return raw == (object.__getattribute__(other, "_raw") if isinstance(other, Obj) else other)

    def size(self):
        return len(object.__getattribute__(self, "_raw"))

    def exists(self, fn):
        return any(bool(fn(v)) for v in self)

    def all(self, fn):
        return all(bool(fn(v)) for v in self)


def _has(thunk):
    try:
        thunk()
        return True
    except CelError:
        return False


_STRING = re.compile(r"""("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')""")
_ALLOWED = (
    ast.Expression, ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.Not, ast.USub, ast.Compare, ast.Eq,
    ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn, ast.Name, ast.Load, ast.Attribute,
    ast.Subscript, ast.Constant, ast.Call, ast.Lambda, ast.arguments, ast.arg, ast.List, ast.BinOp,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Tuple,
)


def _translate(expr: str) -> str:
    out = []
    for i, part in enumerate(_STRING.split(expr)):
        if i % 2:  # a string literal: keep it
            out.append(part)
            continue
        part = part.replace("&&", " and ").replace("||", " or ")
        part = re.sub(r"!(?!=)", " not ", part)
        part = re.sub(r"\btrue\b", "True", part)
        part = re.sub(r"\bfalse\b", "False", part)
        part = re.sub(r"\bnull\b", "None", part)
        part = re.sub(r"\bhas\(", "_has(lambda: ", part)
        part = re.sub(r"\.(exists|all)\(\s*(\w+)\s*,", r".\1(lambda \2: ", part)
        out.append(part)
    return " ".join("".join(out).split())


def evaluate(expr: str, **variables):
    """Evaluate one expression. Variables are plain dicts, lists, strings and numbers."""
    source = _translate(expr)
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError as e:
        raise CelError(f"cannot parse the expression: {expr.strip()!r} ({e.msg})") from None
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED):
            raise CelError(f"not supported in this lab's CEL subset: {type(node).__name__} in {expr.strip()!r}")
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise CelError("field names cannot start with an underscore")
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            raise CelError("unknown name")
    env = {k: wrap(v) for k, v in variables.items()}
    env.update(_has=_has, quantity=Quantity, size=lambda x: x.size() if hasattr(x, "size") else len(x))
    try:
        return eval(compile(tree, "<cel>", "eval"), {"__builtins__": {}, **env})  # noqa: S307 (checked tree)
    except CelError:
        raise
    except NameError as e:
        raise CelError(f"unknown variable in {expr.strip()!r}: {e}") from None
    except Exception as e:  # noqa: BLE001
        raise CelError(f"cannot evaluate {expr.strip()!r}: {e}") from None
