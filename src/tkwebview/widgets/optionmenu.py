"""Option menu widget."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from tkwebview.menu import Menu, MenuItem
from tkwebview.variables import StringVar, Variable
from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class OptionMenu(Widget):
    """Option menu widget."""

    command: Callable[[str], None] | None = None
    variable: Variable[str] = field(default_factory=StringVar)
    menu: Menu = field(init=False)
    _values: list[str] = field(default_factory=list)
    _value: str = ""

    def __init__(
        self,
        master: MasterProvider,
        variable: Variable[str],
        *values: str,
        command: Callable[[str], None] | None = None,
        name: str | None = None,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "optionmenu"
        self.parent_id = master.widget_id
        self.variable = variable
        self._values = list(values)
        self.command = command
        self.object_name = name
        current = self.variable.get()
        if not current and self._values:
            current = self._values[0]
            self.variable.set(current)
        self._value = current
        super().__post_init__()
        self._create({"options": self._values, "value": self._value})
        self.menu = Menu()
        for option in self._values:
            self.menu.add_command(label=option, command=self._menu_command(option))
        self.menu.add_listener(self._sync_from_menu)
        self.bind("change", self._on_change)
        self.variable.trace_add("write", self._sync_from_variable)

    def set(self, value: str) -> None:
        """Set the selected value and update the linked variable."""
        self._set_value(value, update_variable=True)

    def get(self) -> str:
        """Return the currently selected value."""
        return self._value

    def _on_change(self, payload: dict[str, object]) -> None:
        value = str(payload.get("value", ""))
        self._set_value(value, update_variable=True)
        item = self._find_menu_item(value)
        if item and item.command:
            item.command()
        elif self.command:
            self.command(value)

    def _sync_from_variable(self) -> None:
        value = self.variable.get()
        if value != self._value:
            self._set_value(value, update_variable=False)

    def _set_value(self, value: str, update_variable: bool) -> None:
        self._value = value
        self.configure(value=value)
        if update_variable and self.variable.get() != value:
            self.variable.set(value)

    def __getitem__(self, key: str) -> object | None:
        if str(key) == "menu":
            return self.menu
        return super().__getitem__(key)

    def _menu_command(self, value: str) -> Callable[[], None]:
        def handler() -> None:
            self.variable.set(value)
            if self.command:
                self.command(value)

        return handler

    def _find_menu_item(self, value: str) -> MenuItem | None:
        for item in self.menu.items:
            if item.separator:
                continue
            if item.label == value:
                return item
        return None

    def _sync_from_menu(self, menu: Menu) -> None:
        values = [item.label for item in menu.items if not item.separator]
        self._values = values
        next_value = self._value
        if values and next_value not in values:
            next_value = values[0]
        if next_value != self._value:
            self._value = next_value
        self.configure(options=values, value=next_value)
