"""Container widgets."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tkwebview.app import get_default_root
from tkwebview.internal.options import normalize_options
from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Frame(Widget):
    """Simple frame widget."""

    def xview(self, *args: object) -> tuple[float, float] | None:
        """Return (0.0, 1.0) when queried; scroll arguments are ignored."""
        return _view_stub(*args)

    def yview(self, *args: object) -> tuple[float, float] | None:
        """Return (0.0, 1.0) when queried; scroll arguments are ignored."""
        return _view_stub(*args)

    def xview_moveto(self, fraction: float) -> None:
        """Scroll stub that accepts a fraction and does nothing."""
        self.xview("moveto", fraction)

    def yview_moveto(self, fraction: float) -> None:
        """Scroll stub that accepts a fraction and does nothing."""
        self.yview("moveto", fraction)

    def xview_scroll(self, number: int, what: str) -> None:
        """Scroll stub that accepts a count and unit and does nothing."""
        self.xview("scroll", number, what)

    def yview_scroll(self, number: int, what: str) -> None:
        """Scroll stub that accepts a count and unit and does nothing."""
        self.yview("scroll", number, what)

    def create_window(self, *args: object, **kwargs: object) -> int:
        """Return an incrementing stub id without embedding any widget."""
        counter = getattr(self, "_window_counter", 0) + 1
        self._window_counter = counter
        return counter

    def itemconfigure(self, *args: object, **kwargs: object) -> None:
        """No-op stub that accepts canvas item options and does nothing."""
        return None

    def itemconfig(self, *args: object, **kwargs: object) -> None:
        """Alias for :meth:`itemconfigure`."""
        self.itemconfigure(*args, **kwargs)

    def __init__(
        self,
        master: MasterProvider | None = None,
        *,
        width: int | None = None,
        height: int | None = None,
        padding: int | tuple[int, int] | tuple[int, int, int, int] | None = None,
        style: str | None = None,
        background: str | None = None,
        bg: str | None = None,
        relief: str | None = None,
        borderwidth: int | None = None,
        bd: int | None = None,
        highlightthickness: int | None = None,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        resolved_master = master or get_default_root()
        if resolved_master is None:
            raise RuntimeError("Frame requires a Tk master instance.")
        self.bridge = resolved_master.bridge
        self.widget_type = "frame"
        self.parent_id = resolved_master.widget_id
        self.object_name = name
        super().__post_init__()
        props: dict[str, object] = {}
        if width is not None:
            props["width"] = width
        if height is not None:
            props["height"] = height
        if padding is not None:
            props["padding"] = padding
        if style is not None:
            props["style"] = style
        resolved_bg = background if background is not None else bg
        if resolved_bg is not None:
            props["background"] = resolved_bg
        if relief is not None:
            props["relief"] = relief
        resolved_border = borderwidth if borderwidth is not None else bd
        if resolved_border is not None:
            props["borderwidth"] = resolved_border
        if highlightthickness is not None:
            props["highlightthickness"] = highlightthickness
        props.update(normalize_options(kwargs, exclude_callables=True))
        # Exact identity distinguishes subclasses; isinstance includes Frame itself.
        if type(self) is not Frame:
            props["class_derived"] = type(self).__name__
        self._create(props)

    def configure(self, **kwargs: Any) -> None:
        """Update frame options, accepting Tk's ``bg`` and ``bd`` aliases."""
        super().configure(**normalize_options(kwargs))


@dataclass
class LabelFrame(Widget):
    """Frame widget with a label caption."""

    def xview(self, *args: object) -> tuple[float, float] | None:
        """Return (0.0, 1.0) when queried; scroll arguments are ignored."""
        return _view_stub(*args)

    def yview(self, *args: object) -> tuple[float, float] | None:
        """Return (0.0, 1.0) when queried; scroll arguments are ignored."""
        return _view_stub(*args)

    def xview_moveto(self, fraction: float) -> None:
        """Scroll stub that accepts a fraction and does nothing."""
        self.xview("moveto", fraction)

    def yview_moveto(self, fraction: float) -> None:
        """Scroll stub that accepts a fraction and does nothing."""
        self.yview("moveto", fraction)

    def xview_scroll(self, number: int, what: str) -> None:
        """Scroll stub that accepts a count and unit and does nothing."""
        self.xview("scroll", number, what)

    def yview_scroll(self, number: int, what: str) -> None:
        """Scroll stub that accepts a count and unit and does nothing."""
        self.yview("scroll", number, what)

    def __init__(
        self,
        master: MasterProvider | None = None,
        text: str = "",
        *,
        width: int | None = None,
        height: int | None = None,
        padding: int | tuple[int, int] | tuple[int, int, int, int] | None = None,
        style: str | None = None,
        background: str | None = None,
        bg: str | None = None,
        relief: str | None = None,
        borderwidth: int | None = None,
        bd: int | None = None,
        highlightthickness: int | None = None,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        resolved_master = master or get_default_root()
        if resolved_master is None:
            raise RuntimeError("LabelFrame requires a Tk master instance.")
        self.bridge = resolved_master.bridge
        self.widget_type = "labelframe"
        self.parent_id = resolved_master.widget_id
        self.object_name = name
        super().__post_init__()
        props: dict[str, object] = {"text": text}
        if width is not None:
            props["width"] = width
        if height is not None:
            props["height"] = height
        if padding is not None:
            props["padding"] = padding
        if style is not None:
            props["style"] = style
        resolved_bg = background if background is not None else bg
        if resolved_bg is not None:
            props["background"] = resolved_bg
        if relief is not None:
            props["relief"] = relief
        resolved_border = borderwidth if borderwidth is not None else bd
        if resolved_border is not None:
            props["borderwidth"] = resolved_border
        if highlightthickness is not None:
            props["highlightthickness"] = highlightthickness
        props.update(normalize_options(kwargs, exclude_callables=True))
        self._create(props)

    def configure(self, **kwargs: Any) -> None:
        """Update label-frame options, accepting Tk's ``bg`` and ``bd`` aliases."""
        super().configure(**normalize_options(kwargs))


def _view_stub(*args: object) -> tuple[float, float] | None:
    if not args:
        return (0.0, 1.0)
    return None
