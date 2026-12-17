"""Separator widget."""

from __future__ import annotations

from dataclasses import dataclass

from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Separator(Widget):
    """Separator widget."""

    def __init__(
        self,
        master: MasterProvider,
        orient: str = "horizontal",
        *,
        name: str | None = None,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "separator"
        self.parent_id = master.widget_id
        self.object_name = name
        super().__post_init__()
        self._create({"orient": orient})
