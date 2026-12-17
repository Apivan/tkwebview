"""Tkinter-style variable helpers."""

from __future__ import annotations

import inspect
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import count
from typing import Callable, Generic, TypeVar

T = TypeVar("T")

_VAR_COUNTER = count(1)
_TRACE_MODE_ALIASES = {
    "write": "w",
    "read": "r",
    "unset": "u",
}


def _next_var_name() -> str:
    return f"PY_VAR{next(_VAR_COUNTER)}"


def _normalize_trace_mode(mode: str | Iterable[str]) -> str:
    """Resolve mode names or compact codes, including arbitrary iterables."""
    if not isinstance(mode, str):
        mode = "".join(
            _normalize_trace_mode(str(item)) for item in mode if item is not None
        )
    normalized = str(mode).strip().lower()
    if not normalized:
        return "w"
    if normalized in _TRACE_MODE_ALIASES:
        return _TRACE_MODE_ALIASES[normalized]
    letters = [char for char in normalized if char in "wru"]
    if not letters:
        return "w"
    seen: set[str] = set()
    ordered: list[str] = []
    for char in letters:
        if char not in seen:
            ordered.append(char)
            seen.add(char)
    return "".join(ordered)


def _accepts_trace_args(callback: Callable[..., None]) -> bool:
    try:
        signature = inspect.signature(callback)
    except (TypeError, ValueError):
        return True
    params = list(signature.parameters.values())
    if any(param.kind == param.VAR_POSITIONAL for param in params):
        return True
    positional = [
        param
        for param in params
        if param.kind in (param.POSITIONAL_ONLY, param.POSITIONAL_OR_KEYWORD)
    ]
    return len(positional) >= 3


@dataclass(frozen=True)
class _TraceCallback:
    mode: str
    callback: Callable[..., None]
    pass_args: bool


class Variable(Generic[T]):
    """Simple variable wrapper with trace callbacks."""

    def __init__(self, value: T, name: str | None = None) -> None:
        self._value = value
        self._name = name or _next_var_name()
        self._callbacks: dict[str, _TraceCallback] = {}
        self._counter = 0
        self._notifying = False

    def get(self) -> T:
        """Return the current value after notifying read traces."""
        self._notify_traces("r")
        return self._value

    def set(self, value: T) -> None:
        """Store a value and notify write traces."""
        self._value = value
        self._notify_traces("w")

    def trace_add(
        self, mode: str | Iterable[str], callback: Callable[..., None]
    ) -> str:
        """Register a trace for mode names or codes and return its removal token.

        Modes may be a string or an iterable of strings. Callbacks accepting
        three positional arguments receive the variable name, index, and mode;
        zero-argument callbacks are also supported.
        """
        self._counter += 1
        token = f"trace-{self._counter}"
        normalized = _normalize_trace_mode(mode)
        self._callbacks[token] = _TraceCallback(
            mode=normalized,
            callback=callback,
            pass_args=_accepts_trace_args(callback),
        )
        return token

    def trace(self, mode: str | Iterable[str], callback: Callable[..., None]) -> str:
        """Alias for :meth:`trace_add`."""
        return self.trace_add(mode, callback)

    def trace_remove(self, token: str) -> None:
        """Remove the trace identified by a token returned by ``trace_add``."""
        self._callbacks.pop(token, None)

    def _notify_traces(self, mode: str) -> None:
        if self._notifying:
            return
        self._notifying = True
        try:
            for entry in list(self._callbacks.values()):
                if mode not in entry.mode:
                    continue
                if entry.pass_args:
                    entry.callback(self._name, "", mode)
                else:
                    entry.callback()
        finally:
            self._notifying = False


class StringVar(Variable[str]):
    """Variable holding a ``str`` value."""

    def __init__(
        self,
        master: object | None = None,
        value: str = "",
        name: str | None = None,
    ) -> None:
        super().__init__(value, name=name)


class IntVar(Variable[int]):
    """Variable holding an ``int`` value."""

    def __init__(
        self,
        master: object | None = None,
        value: int = 0,
        name: str | None = None,
    ) -> None:
        super().__init__(value, name=name)


class DoubleVar(Variable[float]):
    """Variable holding a ``float`` value."""

    def __init__(
        self,
        master: object | None = None,
        value: float = 0.0,
        name: str | None = None,
    ) -> None:
        super().__init__(value, name=name)


class BooleanVar(Variable[bool]):
    """Variable holding a ``bool`` value."""

    def __init__(
        self,
        master: object | None = None,
        value: bool = False,
        name: str | None = None,
    ) -> None:
        super().__init__(value, name=name)
