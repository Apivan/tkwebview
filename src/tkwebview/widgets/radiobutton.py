"""Radiobutton widget."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from tkwebview.image import PhotoImage
from tkwebview.variables import StringVar, Variable
from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Radiobutton(Widget):
    """Radiobutton widget."""

    command: Callable[[], None] | None = None
    variable: Variable[Any] = field(default_factory=StringVar)
    value: object | None = None
    _checked: bool = False
    _group: str = ""

    def __init__(
        self,
        master: MasterProvider,
        text: str = "",
        *,
        variable: Variable[Any] | None = None,
        value: object | None = None,
        state: str | None = None,
        style: str | None = None,
        command: Callable[[], None] | None = None,
        name: str | None = None,
        image: PhotoImage | str | None = None,
        compound: str | None = None,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "radiobutton"
        self.parent_id = master.widget_id
        self.variable = variable or StringVar(value="")
        self.value = value if value is not None else text
        self.command = command
        self.object_name = name
        self._checked = self.variable.get() == self.value
        self._group = f"radio-{id(self.variable)}"
        super().__post_init__()
        props: dict[str, object] = {
            "text": text,
            "value": self.value,
            "checked": self._checked,
            "group": self._group,
        }
        if state == "disabled":
            props["disabled"] = True
        if style is not None:
            props["style"] = style
        if image is not None:
            props["image"] = image
        if compound is not None:
            props["compound"] = compound
        self._create(props)
        self.bind("change", self._on_change)
        self.variable.trace_add("write", self._sync_from_variable)

    def _on_change(self, payload: dict[str, object]) -> None:
        checked = bool(payload.get("checked", False))
        if not checked:
            return
        self._checked = True
        if self.variable.get() != self.value:
            self.variable.set(self.value)
        if self.command:
            self.command()

    def _sync_from_variable(self) -> None:
        checked = self.variable.get() == self.value
        if checked != self._checked:
            self._checked = checked
            self.configure(checked=checked)
