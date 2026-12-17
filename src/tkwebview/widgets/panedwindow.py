"""Paned window widget."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from tkwebview.widgets.base import MasterProvider, Widget


class Orient(str, Enum):
    """Orientation values accepted by :class:`PanedWindow`."""

    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"


@dataclass
class PanedWindow(Widget):
    """Paned window widget with simple grid layout."""

    orient: Orient = Orient.VERTICAL
    _panes: list[str] = field(default_factory=list)

    def __init__(
        self,
        master: MasterProvider,
        *,
        orient: str = "vertical",
        name: str | None = None,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "panedwindow"
        self.parent_id = master.widget_id
        self.orient = Orient(orient.lower())
        self._panes = []
        self.object_name = name
        super().__post_init__()
        self._create({"orient": self.orient.value})

    def add(self, child: Widget, *, weight: int | None = None) -> None:
        """Add a widget as a pane with an optional resize weight (default 0)."""
        index = len(self._panes)
        self._panes.append(child.widget_id)
        weight_value = weight if weight is not None else 0
        if self.orient is Orient.VERTICAL:
            child.grid(row=index, column=0, sticky="nsew")
            self.rowconfigure(index=index, weight=weight_value)
            self.columnconfigure(index=0, weight=1)
        else:
            child.grid(row=0, column=index, sticky="nsew")
            self.columnconfigure(index=index, weight=weight_value)
            self.rowconfigure(index=0, weight=1)
