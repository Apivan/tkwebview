"""Sizegrip widget."""

from __future__ import annotations

from dataclasses import dataclass

from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Sizegrip(Widget):
    """Sizegrip widget."""

    def __init__(self, master: MasterProvider, *, name: str | None = None) -> None:
        self.bridge = master.bridge
        self.widget_type = "sizegrip"
        self.parent_id = master.widget_id
        self.object_name = name
        super().__post_init__()
        self._create()
