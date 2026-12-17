"""Spinbox widget."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tkwebview.constants import END
from tkwebview.variables import Variable
from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Spinbox(Widget):
    """Spinbox widget with numeric bounds."""

    textvariable: Variable[str] | None = None
    _value: str = ""

    def __init__(
        self,
        master: MasterProvider,
        *,
        from_: float = 0.0,
        to: float = 100.0,
        increment: float = 1.0,
        textvariable: Variable[str] | None = None,
        format: str | None = None,
        state: str | None = None,
        width: int | None = None,
        style: str | None = None,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "spinbox"
        self.parent_id = master.widget_id
        self.textvariable = textvariable
        self.object_name = name
        self._value = textvariable.get() if textvariable else ""
        super().__post_init__()
        props: dict[str, object] = {
            "value": self._value,
            "min": from_,
            "max": to,
            "step": increment,
        }
        if format is not None:
            props["format"] = format
        if state == "disabled":
            props["disabled"] = True
        if state == "readonly":
            props["readonly"] = True
        if width is not None:
            props["width"] = width
        if style is not None:
            props["style"] = style
        if kwargs:
            safe_kwargs = {
                key: value for key, value in kwargs.items() if not callable(value)
            }
            props.update(safe_kwargs)
        self._create(props)
        self.bind("input", self._on_input)
        if self.textvariable:
            self.textvariable.trace_add("write", self._sync_from_variable)

    def get(self) -> str:
        """Return the current text value."""
        return self._value

    def insert(self, index: int | str, text: str) -> None:
        """Insert text at a numeric index, appending for ``END`` or other indices."""
        if index == END:
            new_value = f"{self._value}{text}"
        elif str(index).isdigit() and int(index) <= len(self._value):
            position = int(index)
            new_value = f"{self._value[:position]}{text}{self._value[position:]}"
        else:
            new_value = f"{self._value}{text}"
        self._set_value(new_value, update_variable=True)

    def delete(self, start: int | str, end: int | str | None = None) -> None:
        """Delete the text between two indices, or one character if no end is given."""
        if end is None:
            end = start
        start_index = self._resolve_index(start, default=0)
        end_index = self._resolve_index(end, default=start_index + 1)
        if start_index >= end_index:
            return
        new_value = f"{self._value[:start_index]}{self._value[end_index:]}"
        self._set_value(new_value, update_variable=True)

    def _resolve_index(self, index: int | str, default: int) -> int:
        if index == END:
            return len(self._value)
        if str(index).isdigit():
            return min(int(index), len(self._value))
        return default

    def _on_input(self, payload: dict[str, object]) -> None:
        value = str(payload.get("value", ""))
        self._set_value(value, update_variable=True)

    def _sync_from_variable(self) -> None:
        if not self.textvariable:
            return
        value = self.textvariable.get()
        if value != self._value:
            self._set_value(value, update_variable=False)

    def _set_value(self, value: str, update_variable: bool) -> None:
        self._value = value
        self.configure(value=value)
        if self.textvariable and update_variable and self.textvariable.get() != value:
            self.textvariable.set(value)
