"""Scale widget."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from tkwebview.variables import Variable
from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Scale(Widget):
    """Scale widget backed by a variable."""

    command: Callable[[float], None] | None = None
    variable: Variable[float] | None = None
    _value: float = 0.0

    def __init__(
        self,
        master: MasterProvider,
        *,
        from_: float = 0.0,
        to: float = 100.0,
        variable: Variable[float] | None = None,
        orient: str = "horizontal",
        command: Callable[[float], None] | None = None,
        name: str | None = None,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "scale"
        self.parent_id = master.widget_id
        self.variable = variable
        self.command = command
        self.object_name = name
        self._value = float(variable.get()) if variable else float(from_)
        super().__post_init__()
        self._create(
            {
                "min": from_,
                "max": to,
                "value": self._value,
                "orient": orient,
            },
        )
        self.bind("input", self._on_input)
        if self.variable:
            self.variable.trace_add("write", self._sync_from_variable)

    def get(self) -> float:
        """Return the current value of the scale."""
        return self._value

    def set(self, value: float) -> None:
        """Set the scale value and update the linked variable, if any."""
        self._set_value(value, update_variable=True)

    def _on_input(self, payload: dict[str, Any]) -> None:
        try:
            value = float(payload.get("value", 0))
        except (TypeError, ValueError):
            value = 0.0
        self._set_value(value, update_variable=True)
        if self.command:
            self.command(value)

    def _sync_from_variable(self) -> None:
        if not self.variable:
            return
        value = float(self.variable.get())
        if value != self._value:
            self._set_value(value, update_variable=False)

    def _set_value(self, value: float, update_variable: bool) -> None:
        self._value = value
        self.configure(value=value)
        if self.variable and update_variable and self.variable.get() != value:
            self.variable.set(value)
