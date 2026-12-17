"""Toplevel window widget."""

from __future__ import annotations

import threading
import time
from typing import Any, Callable

from tkwebview.app import get_default_root
from tkwebview.widgets.base import MasterProvider, Widget

DEFAULT_WIDTH = 360
DEFAULT_HEIGHT = 240


class Toplevel(Widget):
    """Tk-compatible toplevel window, rendered in the webview."""

    _title: str
    _width: int
    _height: int
    _x: int | None
    _y: int | None
    _visible: bool
    _overrideredirect: bool
    _resizable_x: bool
    _resizable_y: bool
    _min_width: int | None
    _min_height: int | None
    _max_width: int | None
    _max_height: int | None
    _grabbed: bool
    _closed_event: threading.Event
    _protocols: dict[str, Callable[[], None]]
    _transient_parent: MasterProvider | None
    _master: MasterProvider

    def __init__(
        self,
        master: MasterProvider | None = None,
        *args: object,
        title: str | None = None,
        width: int | None = None,
        height: int | None = None,
        background: str | None = None,
        bg: str | None = None,
        name: str | None = None,
        **kwargs: object,
    ) -> None:
        resolved_master = master or get_default_root()
        if resolved_master is None:
            raise RuntimeError("Toplevel requires a Tk master instance.")
        self._master = resolved_master
        self.bridge = resolved_master.bridge
        self.widget_type = "toplevel"
        self.parent_id = "root"
        self.object_name = name
        super().__post_init__()
        self._title = title or "TkWebview"
        self._width = int(width) if width is not None else DEFAULT_WIDTH
        self._height = int(height) if height is not None else DEFAULT_HEIGHT
        self._x = None
        self._y = None
        self._visible = True
        self._overrideredirect = False
        self._resizable_x = True
        self._resizable_y = True
        self._min_width = None
        self._min_height = None
        self._max_width = None
        self._max_height = None
        self._grabbed = False
        self._closed_event = threading.Event()
        self._protocols = {}
        self._transient_parent = None
        props: dict[str, object] = {
            "title": self._title,
            "width": self._width,
            "height": self._height,
            "resizable": self._resolve_resize_mode(),
        }
        resolved_bg = background if background is not None else bg
        if resolved_bg is not None:
            props["background"] = resolved_bg
        safe_kwargs = {
            key: value for key, value in kwargs.items() if not callable(value)
        }
        if "bg" in safe_kwargs and "background" not in safe_kwargs:
            safe_kwargs["background"] = safe_kwargs.pop("bg")
        props.update(safe_kwargs)
        # Exact identity is needed to tag subclasses, not all Toplevel instances.
        if type(self) is not Toplevel and "class_derived" not in props:
            props["class_derived"] = type(self).__name__
        self._create(props)
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    def title(self, text: str | None = None) -> str:
        """Get or set the window title, returning the current title."""
        if text is None:
            return self._title
        self._set_title(text)
        return self._title

    def wm_title(self, text: str | None = None) -> str:
        """Alias for ``title``."""
        return self.title(text)

    def _set_title(self, title: str) -> None:
        self._title = title
        self.configure(title=title)

    def geometry(self, new_geometry: str | None = None) -> str:
        """Return the current geometry, or apply a ``"WxH+X+Y"`` geometry string."""
        if new_geometry is None:
            if self._x is None or self._y is None:
                return f"{self._width}x{self._height}"
            return f"{self._width}x{self._height}+{self._x}+{self._y}"
        width, height, x, y = self._parse_geometry(new_geometry)
        if width is not None and height is not None:
            self._set_size(width, height)
        if x is not None or y is not None:
            self._set_position(x, y)
        return self.geometry()

    def wm_geometry(self, new_geometry: str | None = None) -> str:
        """Alias for ``geometry``."""
        return self.geometry(new_geometry)

    def _set_size(self, width: int, height: int) -> None:
        self._width = width
        self._height = height
        self.configure(width=width, height=height)

    def _set_position(self, x: int | None, y: int | None) -> None:
        if x is not None:
            self._x = max(0, int(x))
        if y is not None:
            self._y = max(0, int(y))
        self.configure(x=self._x, y=self._y)

    @staticmethod
    def _parse_geometry(
        geometry: str,
    ) -> tuple[int | None, int | None, int | None, int | None]:
        geometry = geometry.strip()
        if not geometry:
            return None, None, None, None
        size_part, *offset_parts = geometry.replace("-", "+-").split("+")
        size_part = size_part.strip().lower()
        width: int | None = None
        height: int | None = None
        if "x" in size_part:
            width_text, height_text = size_part.split("x", 1)
            try:
                width = int(width_text)
                height = int(height_text)
            except ValueError:
                width = None
                height = None
        offsets = [part.strip() for part in offset_parts if part.strip()]
        x = None
        y = None
        if offsets:
            try:
                x = int(offsets[0])
            except ValueError:
                x = None
        if len(offsets) > 1:
            try:
                y = int(offsets[1])
            except ValueError:
                y = None
        return width, height, x, y

    def resizable(self, width: bool = True, height: bool = True) -> None:
        """Set whether the window can be resized horizontally and vertically."""
        self._resizable_x = bool(width)
        self._resizable_y = bool(height)
        mode = self._resolve_resize_mode()
        self.configure(resizable=mode)

    def _resolve_resize_mode(self) -> str:
        if self._resizable_x and self._resizable_y:
            return "both"
        if self._resizable_x:
            return "horizontal"
        if self._resizable_y:
            return "vertical"
        return "none"

    def overrideredirect(self, flag: bool = True) -> None:
        """Set whether the window is shown without window-manager decorations."""
        self._overrideredirect = bool(flag)
        self.configure(overrideredirect=self._overrideredirect)

    def transient(self, master: MasterProvider | None = None) -> None:
        """Mark this window as a transient dialog of the given master."""
        resolved = master or self._master
        self._transient_parent = resolved
        parent_id = getattr(resolved, "widget_id", None)
        self.bridge.send_command(
            {
                "type": "toplevel-transient",
                "id": self.widget_id,
                "parent": parent_id,
            }
        )

    def grab_set(self) -> None:
        """Grab input so pointer and keyboard events go only to this window."""
        self._grabbed = True
        self.bridge.send_command(
            {
                "type": "toplevel-grab",
                "id": self.widget_id,
            }
        )

    def grab_release(self) -> None:
        """Release the input grab set by ``grab_set``."""
        if not self._grabbed:
            return
        self._grabbed = False
        self.bridge.send_command(
            {
                "type": "toplevel-release",
                "id": self.widget_id,
            }
        )

    def grab_set_global(self) -> None:
        """Set a global grab; identical to ``grab_set`` in the webview."""
        self.grab_set()

    def protocol(
        self,
        name: str,
        func: Callable[[], None] | None = None,
    ) -> Callable[[], None] | None:
        """Register a protocol handler, or return the current one for ``name``."""
        if func is None:
            return self._protocols.get(name)

        def handler(_: dict[str, Any]) -> None:
            func()

        self._protocols[name] = func
        self.bridge.register_callback(self.widget_id, name, handler)
        return func

    def wm_protocol(
        self,
        name: str,
        func: Callable[[], None] | None = None,
    ) -> Callable[[], None] | None:
        """Alias for ``protocol``."""
        return self.protocol(name, func)

    def withdraw(self) -> None:
        """Hide the window without destroying it."""
        self._visible = False
        self.configure(visible=False)

    def deiconify(self) -> None:
        """Show the window again after ``withdraw``."""
        self._visible = True
        self.configure(visible=True)

    def minsize(self, width: int, height: int) -> None:
        """Set the window's minimum size in pixels."""
        self._min_width = int(width)
        self._min_height = int(height)
        self.configure(min_width=self._min_width, min_height=self._min_height)

    def maxsize(self, width: int, height: int) -> None:
        """Set the window's maximum size in pixels."""
        self._max_width = int(width)
        self._max_height = int(height)
        self.configure(max_width=self._max_width, max_height=self._max_height)

    def update_idletasks(self) -> None:
        """Drain pending UI commands queued for the webview."""
        scheduler = self.bridge.scheduler
        if scheduler:
            scheduler.drain()

    def update(self) -> None:
        """Process pending UI updates; identical to ``update_idletasks`` here."""
        self.update_idletasks()

    def wait_window(self, window: Toplevel | None = None) -> None:
        """Block the calling thread until the window (default: this one) closes."""
        target = window or self
        scheduler = target.bridge.scheduler
        scheduler_thread = getattr(scheduler, "_thread", None) if scheduler else None
        if scheduler and threading.current_thread() == scheduler_thread:
            while not target._closed_event.is_set():
                scheduler.drain()
                time.sleep(0.01)
            return
        target._closed_event.wait()

    def mainloop(self) -> None:
        """Block until this window closes, serving as the event loop."""
        self.wait_window()

    def destroy(self) -> None:
        """Close the window, releasing grabs and handlers; repeats are ignored."""
        if self._closed_event.is_set():
            return
        self.grab_release()
        self._closed_event.set()
        for name in list(self._protocols.keys()):
            self.bridge.unregister_callback(self.widget_id, name)
        self._protocols.clear()
        super().destroy()

    def winfo_width(self) -> int:
        """Return the window's current width in pixels."""
        return self._width

    def winfo_height(self) -> int:
        """Return the window's current height in pixels."""
        return self._height

    def winfo_rootx(self) -> int:
        """Return the window's x position, or 0 if no position was set."""
        return self._x or 0

    def winfo_rooty(self) -> int:
        """Return the window's y position, or 0 if no position was set."""
        return self._y or 0

    def winfo_screenwidth(self) -> int:
        """Return the screen width via the default root, else the window width."""
        root = get_default_root()
        if root is not None:
            return root.winfo_screenwidth()
        return self._width

    def winfo_screenheight(self) -> int:
        """Return the screen height via the default root, else the window height."""
        root = get_default_root()
        if root is not None:
            return root.winfo_screenheight()
        return self._height

    def configure(self, **kwargs: Any) -> None:
        """Configure window options such as title, size, position, and visibility."""
        normalized = dict(kwargs)
        if "bg" in normalized and "background" not in normalized:
            normalized["background"] = normalized.pop("bg")
        if "title" in normalized and normalized["title"] is not None:
            self._title = str(normalized["title"])
        if "width" in normalized and normalized["width"] is not None:
            try:
                self._width = int(normalized["width"])
            except (TypeError, ValueError):
                normalized.pop("width")
        if "height" in normalized and normalized["height"] is not None:
            try:
                self._height = int(normalized["height"])
            except (TypeError, ValueError):
                normalized.pop("height")
        if "x" in normalized and normalized["x"] is not None:
            try:
                self._x = int(normalized["x"])
            except (TypeError, ValueError):
                normalized.pop("x")
        if "y" in normalized and normalized["y"] is not None:
            try:
                self._y = int(normalized["y"])
            except (TypeError, ValueError):
                normalized.pop("y")
        if "visible" in normalized and normalized["visible"] is not None:
            self._visible = bool(normalized["visible"])
        if (
            "overrideredirect" in normalized
            and normalized["overrideredirect"] is not None
        ):
            self._overrideredirect = bool(normalized["overrideredirect"])
        if "resizable" in normalized and normalized["resizable"] is not None:
            self._apply_resizable(normalized["resizable"])
            if isinstance(normalized["resizable"], bool):
                normalized["resizable"] = self._resolve_resize_mode()
        super().configure(**normalized)

    def _apply_resizable(self, value: object) -> None:
        if isinstance(value, bool):
            self._resizable_x = value
            self._resizable_y = value
            return
        token = str(value).lower().strip()
        if token == "both":
            self._resizable_x = True
            self._resizable_y = True
            return
        if token in {"horizontal", "x"}:
            self._resizable_x = True
            self._resizable_y = False
            return
        if token in {"vertical", "y"}:
            self._resizable_x = False
            self._resizable_y = True
            return
        if token == "none":
            self._resizable_x = False
            self._resizable_y = False
