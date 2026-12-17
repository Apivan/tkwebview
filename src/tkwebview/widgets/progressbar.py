"""Progressbar widget."""

from __future__ import annotations

from dataclasses import dataclass

from tkwebview.variables import Variable
from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Progressbar(Widget):
    """Progress bar widget."""

    variable: Variable[float] | None = None
    _value: float = 0.0

    def __init__(
        self,
        master: MasterProvider,
        *,
        value: float = 0.0,
        maximum: float = 100.0,
        variable: Variable[float] | None = None,
        orient: str = "horizontal",
        length: int | None = None,
        mode: str | None = None,
        name: str | None = None,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "progressbar"
        self.parent_id = master.widget_id
        self.variable = variable
        self._value = float(variable.get()) if variable else float(value)
        self.object_name = name
        super().__post_init__()
        props: dict[str, object] = {"value": self._value, "max": maximum}
        if mode is not None:
            props["mode"] = mode
        if orient is not None:
            props["orient"] = orient
        if length is not None:
            props["length"] = length
            length_value = self._coerce_int(length)
            if length_value is not None:
                if str(orient).lower() == "vertical":
                    props.setdefault("height", length_value)
                else:
                    props.setdefault("width", length_value)
        self._create(props)
        if self.variable:
            self.variable.trace_add("write", self._sync_from_variable)

    def _sync_from_variable(self) -> None:
        if not self.variable:
            return
        value = float(self.variable.get())
        if value != self._value:
            self._value = value
            self.configure(value=value)
