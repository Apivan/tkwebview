"""Compatibility shims for Tk-style base types."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any


class TclError(Exception):
    """Tk-compatible exception placeholder."""


class Misc:
    """Base class for Tk-compatible widgets and mixins."""


class Event(dict[str, Any]):
    """Tk-style event wrapper for JS payloads."""

    widget: object | None

    def __init__(
        self,
        payload: Mapping[str, Any] | None = None,
        *,
        widget: object | None = None,
    ) -> None:
        super().__init__(payload or {})
        self.widget = widget

    @staticmethod
    def _coerce_int(value: Any) -> int | None:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(number):
            return None
        return int(round(number))

    @property
    def type(self) -> object | None:
        """Return the payload's ``type`` field, or None when absent."""
        return self.get("type")

    @property
    def x(self) -> int:
        """Return the ``x`` coordinate as an int, defaulting to 0."""
        value = self._coerce_int(self.get("x"))
        return 0 if value is None else value

    @property
    def y(self) -> int:
        """Return the ``y`` coordinate as an int, defaulting to 0."""
        value = self._coerce_int(self.get("y"))
        return 0 if value is None else value

    @property
    def x_root(self) -> int:
        """Return the ``x_root`` coordinate as an int, defaulting to 0."""
        value = self._coerce_int(self.get("x_root"))
        return 0 if value is None else value

    @property
    def y_root(self) -> int:
        """Return the ``y_root`` coordinate as an int, defaulting to 0."""
        value = self._coerce_int(self.get("y_root"))
        return 0 if value is None else value

    @property
    def width(self) -> int:
        """Return the event width as an int, defaulting to 0."""
        value = self._coerce_int(self.get("width"))
        return 0 if value is None else value

    @property
    def height(self) -> int:
        """Return the event height as an int, defaulting to 0."""
        value = self._coerce_int(self.get("height"))
        return 0 if value is None else value

    @property
    def num(self) -> int | None:
        """Return the mouse button number from ``num`` or ``button``.

        ``button`` values are adjusted from zero-based to Tk's one-based
        numbering.
        """
        value = self.get("num")
        if value is not None:
            return self._coerce_int(value)
        button = self.get("button")
        if button is None:
            return None
        try:
            button_index = int(button)
        except (TypeError, ValueError):
            return None
        if "buttons" in self and button_index in {0, 1, 2}:
            return button_index + 1
        if button_index >= 1:
            return button_index
        if button_index == 0:
            return 1
        return None

    @property
    def keysym(self) -> str | None:
        """Return the ``keysym`` field, falling back to ``key``."""
        value = self.get("keysym")
        if value is None:
            value = self.get("key")
        if value is None:
            return None
        return str(value)

    @property
    def keycode(self) -> int | None:
        """Return the ``keycode`` (or ``key_code``) field as an int or None."""
        value = self.get("keycode")
        if value is None:
            value = self.get("key_code")
        return self._coerce_int(value)

    @property
    def char(self) -> str:
        """Return the pressed character, or "" for non-printable keys."""
        keysym = self.keysym
        if not keysym:
            return ""
        if len(keysym) == 1:
            return keysym
        return ""

    @property
    def delta(self) -> int | None:
        """Return the scroll delta from ``delta`` or ``delta_y`` as an int or None."""
        value = self.get("delta")
        if value is None:
            value = self.get("delta_y")
        return self._coerce_int(value)

    def __getattr__(self, name: str) -> Any:
        if name in self:
            return self[name]
        raise AttributeError(name)
