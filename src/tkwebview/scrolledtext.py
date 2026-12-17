"""ScrolledText compatibility widget."""

from __future__ import annotations

from typing import Any

from tkwebview.widgets.base import MasterProvider
from tkwebview.widgets.scrollbar import Scrollbar
from tkwebview.widgets.text import Text


class ScrolledText(Text):
    """Text widget with a scrollbar stub for Tk compatibility."""

    def __init__(
        self,
        master: MasterProvider,
        *,
        width: int | None = None,
        height: int | None = None,
        wrap: str | None = None,
        state: str | None = None,
        font: object | None = None,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            master,
            width=width,
            height=height,
            wrap=wrap,
            state=state,
            font=font,
            name=name,
            **kwargs,
        )
        self.vbar = Scrollbar(master, orient="vertical")


__all__ = ["ScrolledText"]
