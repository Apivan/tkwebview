"""Matplotlib canvas widget."""

from __future__ import annotations

from dataclasses import dataclass

from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class MatplotlibCanvas(Widget):
    """Canvas widget that hosts Matplotlib frames."""

    def __init__(
        self,
        master: MasterProvider,
        *,
        width: int | None = None,
        height: int | None = None,
        name: str | None = None,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "matplotlib"
        self.parent_id = master.widget_id
        self.object_name = name
        super().__post_init__()
        props: dict[str, object] = {}
        if width is not None:
            props["width"] = width
        if height is not None:
            props["height"] = height
        self._create(props)
