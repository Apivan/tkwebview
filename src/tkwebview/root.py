"""Root window widget wrapper."""

from __future__ import annotations

from dataclasses import dataclass, field

from tkwebview.internal.bridge import Bridge


@dataclass
class RootWidget:
    """Provides a widget-like root for child widgets."""

    bridge: Bridge
    widget_id: str = field(default="root")
    title: str = "TkWebview"
    _ready: bool = False

    def ensure_ready(self) -> None:
        """Create the root DOM node on the bridge if not already done."""
        if self._ready:
            return
        self.bridge.send_command(
            {
                "type": "create",
                "widget": "div",
                "id": self.widget_id,
                "parent": None,
            },
        )
        self._ready = True

    def rowconfigure(
        self,
        index: int,
        weight: int | None = None,
        minsize: int | None = None,
        uniform: str | None = None,
    ) -> None:
        """Send a row grid-configuration command to the browser."""
        self.bridge.send_command(
            {
                "type": "grid-config",
                "id": self.widget_id,
                "axis": "row",
                "index": index,
                "weight": weight,
                "minsize": minsize,
                "uniform": uniform,
            },
        )

    def grid_rowconfigure(
        self,
        index: int,
        weight: int | None = None,
        minsize: int | None = None,
        uniform: str | None = None,
    ) -> None:
        """Alias for :meth:`rowconfigure`."""
        self.rowconfigure(
            index=index,
            weight=weight,
            minsize=minsize,
            uniform=uniform,
        )

    def columnconfigure(
        self,
        index: int,
        weight: int | None = None,
        minsize: int | None = None,
        uniform: str | None = None,
    ) -> None:
        """Send a column grid-configuration command to the browser."""
        self.bridge.send_command(
            {
                "type": "grid-config",
                "id": self.widget_id,
                "axis": "column",
                "index": index,
                "weight": weight,
                "minsize": minsize,
                "uniform": uniform,
            },
        )

    def grid_columnconfigure(
        self,
        index: int,
        weight: int | None = None,
        minsize: int | None = None,
        uniform: str | None = None,
    ) -> None:
        """Alias for :meth:`columnconfigure`."""
        self.columnconfigure(
            index=index,
            weight=weight,
            minsize=minsize,
            uniform=uniform,
        )
