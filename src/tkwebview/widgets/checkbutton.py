"""Checkbutton widget."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from tkwebview.image import PhotoImage
from tkwebview.variables import BooleanVar, Variable
from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Checkbutton(Widget):
    """Checkbutton widget."""

    command: Callable[[], None] | None = None
    variable: Variable[bool] = field(default_factory=BooleanVar)
    _checked: bool = False

    def __init__(
        self,
        master: MasterProvider,
        text: str = "",
        variable: Variable[bool] | None = None,
        state: str | None = None,
        style: str | None = None,
        command: Callable[[], None] | None = None,
        *,
        image: PhotoImage | str | None = None,
        compound: str | None = None,
        name: str | None = None,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "checkbutton"
        self.parent_id = master.widget_id
        self.variable = variable or BooleanVar(False)
        self.command = command
        self.object_name = name
        self._checked = bool(self.variable.get())
        super().__post_init__()
        props: dict[str, object] = {"text": text, "checked": self._checked}
        if state == "disabled":
            props["disabled"] = True
        if state == "alternate":
            props["alternate"] = True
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
        self._checked = checked
        if self.variable.get() != checked:
            self.variable.set(checked)
        if self.command:
            self.command()

    def _sync_from_variable(self) -> None:
        checked = bool(self.variable.get())
        if checked != self._checked:
            self._checked = checked
            self.configure(checked=checked)
