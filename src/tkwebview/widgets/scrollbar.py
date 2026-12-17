"""Scrollbar widget placeholder."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Scrollbar(Widget):
    """Placeholder Scrollbar widget that performs no UI work."""

    command: Callable[[float], None] | None = None
    _value: float = 0.0

    def __init__(
        self,
        master: MasterProvider,
        *,
        orient: str = "vertical",
        command: Callable[[float], None] | None = None,
        name: str | None = None,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "scrollbar"
        self.parent_id = master.widget_id
        self.command = command
        self.object_name = name
        super().__post_init__()

    def configure(self, **kwargs: Any) -> None:
        """Store a new ``command`` callback; all other options are ignored."""
        command = kwargs.pop("command", None)
        if command is not None:
            self.command = command

    def set(self, value: float, max_value: float | None = None) -> None:
        """Record the scroll position; ``max_value`` is ignored."""
        self._value = value

    def bind(
        self,
        event: str,
        callback: Callable[[dict[str, Any]], None] | None,
        add: str | bool | None = None,
    ) -> str | None:
        """Accept a binding and return ``None`` without registering it."""
        return None
