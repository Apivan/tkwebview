"""Combobox widget."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Callable

from tkwebview.variables import Variable
from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Combobox(Widget):
    """Combobox widget with selectable values."""

    command: Callable[[str], None] | None = None
    textvariable: Variable[str] | None = None
    _values: list[str] = field(default_factory=list)
    _value: str = ""

    def __init__(
        self,
        master: MasterProvider,
        *,
        values: Sequence[str] | None = None,
        textvariable: Variable[str] | None = None,
        state: str | None = None,
        command: Callable[[str], None] | None = None,
        width: int | None = None,
        height: int | None = None,
        style: str | None = None,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "combobox"
        self.parent_id = master.widget_id
        self._values = list(values or [])
        self.textvariable = textvariable
        self.command = command
        self.object_name = name
        self._value = textvariable.get() if textvariable else ""
        super().__post_init__()
        props: dict[str, object] = {"options": self._values, "value": self._value}
        if state == "readonly":
            props["readonly"] = True
        elif state == "disabled":
            props["disabled"] = True
        if width is not None:
            props["width"] = width
        if height is not None:
            props["height"] = height
        if style is not None:
            props["style"] = style
        if kwargs:
            safe_kwargs = {
                key: value for key, value in kwargs.items() if not callable(value)
            }
            props.update(safe_kwargs)
        self._create(props)
        self.bind("change", self._on_change)
        if self.textvariable:
            self.textvariable.trace_add("write", self._sync_from_variable)

    def current(self, index: int) -> None:
        """Select the value at ``index`` when it is within range."""
        if 0 <= index < len(self._values):
            self._set_value(self._values[index], update_variable=True)

    def set(self, value: str) -> None:
        """Set the combobox value and sync the linked textvariable."""
        self._set_value(value, update_variable=True)

    def get(self) -> str:
        """Return the current value."""
        return self._value

    def configure(self, **kwargs: Any) -> None:
        """Update combobox options, normalizing ``values`` and ``value``.

        A value not in the option list snaps to the first option, or "" when
        the list is empty.
        """
        values = kwargs.pop("values", None)
        options = kwargs.get("options")
        if values is not None:
            options = values
        if options is not None:
            self._values = list(options or [])
            raw_value = kwargs.get("value", self._value)
            value = "" if raw_value is None else str(raw_value)
            if value not in self._values:
                value = self._values[0] if self._values else ""
            kwargs["options"] = self._values
            kwargs["value"] = value
            if value != self._value:
                self._value = value
                if self.textvariable and self.textvariable.get() != value:
                    self.textvariable.set(value)
        elif "value" in kwargs:
            new_value = "" if kwargs["value"] is None else str(kwargs["value"])
            if new_value != self._value:
                self._value = new_value
                if self.textvariable and self.textvariable.get() != new_value:
                    self.textvariable.set(new_value)
        if not kwargs:
            return
        super().configure(**kwargs)

    def cget(self, option: str) -> object | None:
        """Return an option value; ``"values"`` returns the tuple of options."""
        key = str(option).strip().lower()
        if key == "values":
            return tuple(self._values)
        return super().cget(option)

    def _on_change(self, payload: dict[str, object]) -> None:
        value = str(payload.get("value", ""))
        self._set_value(value, update_variable=True)
        if self.command:
            self.command(value)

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
