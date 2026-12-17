"""Application-level Tk compatibility APIs."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

from tkwebview.compat import Event
from tkwebview.internal.bridge import Bridge
from tkwebview.internal.scheduler import Scheduler
from tkwebview.internal.window import WindowAdapter
from tkwebview.root import RootWidget

if TYPE_CHECKING:
    from tkwebview.widgets.base import Widget

_default_root: Tk | None = None


def get_default_root() -> Tk | None:
    """Return the process-wide default Tk root, or None if none is active."""
    return _default_root


def _set_default_root(root: Tk) -> None:
    global _default_root
    if _default_root is None:
        _default_root = root


class _TkCallAdapter:
    def __init__(self, root: Tk) -> None:
        self._root = root

    def call(self, *args: object, **kwargs: object) -> str:
        """Run a Tk-style command against the root, ignoring keyword arguments."""
        _ = kwargs
        return self._root._call(*args)


class Tk:
    """Tk-compatible application root."""

    _title: str
    _width: int
    _height: int
    _window: WindowAdapter | None
    _scheduler: Scheduler | None
    _root: RootWidget | None
    _min_width: int | None
    _min_height: int | None
    _bound_events: set[str]
    _protocols: dict[str, Callable[[], None]]
    _icon_images: tuple[object, ...]
    _icon_default: bool
    _withdrawn: bool
    tk: _TkCallAdapter

    def __init__(
        self,
        screenName: str | None = None,
        baseName: str | None = None,
        className: str = "Tk",
        useTk: bool = True,
        sync: bool = False,
        use: str | None = None,
        *,
        title: str = "TkWebview",
        width: int = 800,
        height: int = 600,
    ) -> None:
        self._title = title
        self._width = width
        self._height = height
        self._window = None
        self._scheduler = None
        self._root = None
        self._min_width = None
        self._min_height = None
        self._bound_events = set()
        self._protocols = {}
        self._icon_images = ()
        self._icon_default = False
        self._withdrawn = False
        self.tk = _TkCallAdapter(self)
        _set_default_root(self)

    def title(self, text: str | None = None) -> str:
        """Set the window title, or return the current title when text is None."""
        if text is None:
            return self._title
        self._set_title(text)
        return self._title

    def wm_title(self, text: str | None = None) -> str:
        """Alias for :meth:`title`."""
        return self.title(text)

    def geometry(self, new_geometry: str | None = None) -> str:
        """Set the window size from a "WxH" string, or return the current size."""
        if new_geometry is None:
            return f"{self._width}x{self._height}"
        width, height = self._parse_geometry(new_geometry)
        if width is not None and height is not None:
            self._set_size(width, height)
        return f"{self._width}x{self._height}"

    def wm_geometry(self, new_geometry: str | None = None) -> str:
        """Alias for :meth:`geometry`."""
        return self.geometry(new_geometry)

    @property
    def width(self) -> int:
        """Return the current window width in pixels."""
        return self._width

    @property
    def height(self) -> int:
        """Return the current window height in pixels."""
        return self._height

    def _set_title(self, title: str) -> None:
        self._title = title
        if self._window:
            self._window.update_title(title)
        if self._root:
            self._root.title = title

    def _set_size(self, width: int, height: int) -> None:
        self._width = width
        self._height = height
        if self._window:
            self._window.resize(width, height)

    @staticmethod
    def _parse_geometry(geometry: str) -> tuple[int | None, int | None]:
        geometry = geometry.strip()
        if not geometry:
            return None, None
        size_part = geometry.split("+", 1)[0].strip().lower()
        if "x" not in size_part:
            return None, None
        width_text, height_text = size_part.split("x", 1)
        try:
            return int(width_text), int(height_text)
        except ValueError:
            return None, None

    def _call(self, *args: object) -> str:
        if not args:
            return ""
        command = str(args[0]).strip().lower()
        if command == "wm":
            return self._handle_wm_call(tuple(args[1:]))
        if command in {"source", "set_theme"}:
            return ""
        return ""

    def _handle_wm_call(self, args: tuple[object, ...]) -> str:
        if not args:
            return ""
        action = str(args[0]).strip().lower()
        params = self._strip_wm_target(args[1:])
        if action in {"withdraw", "iconify"}:
            self.withdraw()
            return ""
        if action == "deiconify":
            self.deiconify()
            return ""
        if action == "title":
            if not params:
                return self.title()
            self.title(str(params[-1]))
            return ""
        if action == "geometry":
            if not params:
                return self.geometry()
            self.geometry(str(params[-1]))
            return ""
        if action == "protocol":
            if not params:
                return ""
            name = str(params[0])
            func = params[1] if len(params) > 1 else None
            if callable(func):
                self.wm_protocol(name, func)
            elif name:
                self.wm_protocol(name, None)
            return ""
        if action == "iconphoto":
            if not params:
                return ""
            default_flag = False
            images: list[object] = []
            for item in params:
                if isinstance(item, str) and item.strip().startswith("."):
                    continue
                if not images and isinstance(item, (bool, int)):
                    default_flag = bool(item)
                    continue
                images.append(item)
            if images:
                self.iconphoto(default_flag, *images)
            return ""
        return ""

    @staticmethod
    def _strip_wm_target(args: tuple[object, ...]) -> tuple[object, ...]:
        if args and isinstance(args[0], str) and args[0].strip().startswith("."):
            return args[1:]
        return args

    def mainloop(self) -> None:
        """Start the FastAPI/websocket GUI loop."""
        self._ensure_window()
        if not self._window or not self._scheduler:
            raise RuntimeError("Window initialization failed.")
        if self._root:
            self._root.ensure_ready()
        self._scheduler.start()
        try:
            self._window.start()
        finally:
            self.destroy()

    def dojavascript(self, script: str) -> None:
        """Execute JavaScript in the webview runtime."""
        self._ensure_window()
        if not self._window or not self._window.bridge:
            raise RuntimeError("Window not ready.")
        self._window.bridge.send_command(
            {
                "type": "javascript",
                "script": script,
            },
        )

    def after(
        self,
        milliseconds: int,
        callback: Callable[..., None] | None = None,
        *args: object,
    ) -> str:
        """Schedule a callback after a delay."""
        if not self._scheduler:
            self._scheduler = Scheduler()

        def wrapped() -> None:
            if callback is None:
                return
            callback(*args)

        if callback is None or args:
            return self._scheduler.after(milliseconds, wrapped)
        return self._scheduler.after(milliseconds, callback)

    def after_cancel(self, token: object) -> None:
        """Cancel a scheduled callback."""
        if not self._scheduler or not token:
            return
        self._scheduler.after_cancel(str(token))

    def bind(
        self,
        event: str,
        callback: Callable[[dict[str, object]], None] | None,
        add: str | bool | None = None,
    ) -> str | None:
        """Register an event callback on the root window.

        Returns the bridge callback token, or None when ``callback`` is None.
        """
        if callback is None:
            return None
        add_binding = False
        if isinstance(add, str):
            add_binding = add.strip() == "+"
        elif add:
            add_binding = True
        return self._register_binding(
            event,
            callback,
            add=add_binding,
            internal=False,
        )

    def unbind(self, event: str, funcid: str | None = None) -> None:
        """Remove root event callbacks, keeping internal bindings.

        With ``funcid``, only the callback registered under that token is
        removed.
        """
        if not event:
            return
        bridge = self.bridge
        if funcid is not None:
            bridge.unregister_callback("root", event, token=str(funcid))
            return
        bridge.unregister_callback("root", event, keep_internal=True)

    def _register_binding(
        self,
        event: str,
        callback: Callable[[dict[str, object]], None],
        *,
        add: bool,
        internal: bool,
    ) -> str | None:
        if not event:
            return None
        bridge = self.bridge
        wrapped = self._wrap_event_callback(callback)
        token = bridge.register_callback(
            "root",
            event,
            wrapped,
            add=add,
            internal=internal,
        )
        if event not in self._bound_events:
            self._bound_events.add(event)
            bridge.send_command(
                {
                    "type": "bind",
                    "id": "root",
                    "event": event,
                }
            )
        return token

    def _wrap_event_callback(
        self,
        callback: Callable[[dict[str, object]], None],
    ) -> Callable[[dict[str, object] | Event], None]:
        def handler(payload: dict[str, object] | Event) -> None:
            if isinstance(payload, Event):
                payload.widget = self
                callback(payload)
                return
            callback(Event(payload, widget=self))

        return handler

    def protocol(
        self,
        name: str,
        func: Callable[[], None] | None = None,
    ) -> Callable[[], None] | None:
        """Register a protocol handler, or return the current one when func is None."""
        if func is None:
            return self._protocols.get(name)

        def handler(_: dict[str, object]) -> None:
            func()

        self._protocols[name] = func
        self.bridge.register_callback("root", name, handler)
        return func

    def wm_protocol(
        self,
        name: str,
        func: Callable[[], None] | None = None,
    ) -> Callable[[], None] | None:
        """Alias for :meth:`protocol`."""
        return self.protocol(name, func)

    def iconphoto(self, default: bool = False, *images: object) -> None:
        """Store images as the window icon without applying them."""
        self._icon_default = bool(default)
        self._icon_images = tuple(images)

    def withdraw(self) -> None:
        """Hide the window."""
        self._withdrawn = True
        self._set_window_visibility(False)

    def deiconify(self) -> None:
        """Show the window after a withdrawal."""
        self._withdrawn = False
        self._set_window_visibility(True)

    def _set_window_visibility(self, visible: bool) -> None:
        if not self._window or not self._window.webview_window:
            return
        action = "show" if visible else "hide"
        handler = getattr(self._window.webview_window, action, None)
        if callable(handler):
            handler()

    def rowconfigure(
        self,
        index: int,
        weight: int | None = None,
        minsize: int | None = None,
        uniform: str | None = None,
    ) -> None:
        """Configure a grid row on the root widget."""
        self._get_master().rowconfigure(
            index=index,
            weight=weight,
            minsize=minsize,
            uniform=uniform,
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
        """Configure a grid column on the root widget."""
        self._get_master().columnconfigure(
            index=index,
            weight=weight,
            minsize=minsize,
            uniform=uniform,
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

    def _get_master(self) -> RootWidget:
        self._ensure_window()
        if not self._window or not self._window.bridge:
            raise RuntimeError("Window not ready.")
        if not self._root:
            self._root = RootWidget(self._window.bridge, title=self._title)
        return self._root

    def _ensure_window(self) -> None:
        if self._window is not None:
            return
        self._window = WindowAdapter(self._title, self._width, self._height)
        if not self._scheduler:
            self._scheduler = Scheduler()
        self._window.attach_scheduler(self._scheduler)
        if self._window.bridge:
            self._root = RootWidget(self._window.bridge, title=self._title)
        else:
            self._root = None

    def destroy(self) -> None:
        """Destroy the window, stop the scheduler, and clear the default root."""
        if self._window:
            self._window.destroy()
        if self._scheduler:
            self._scheduler.stop()
        global _default_root
        if _default_root is self:
            _default_root = None

    def update(self) -> None:
        """Process queued callbacks; an alias for :meth:`update_idletasks`."""
        self.update_idletasks()

    def update_idletasks(self) -> None:
        """Run all callbacks currently queued on the scheduler."""
        if self._scheduler:
            self._scheduler.drain()

    def minsize(self, width: int, height: int) -> None:
        """Record the window's minimum size without enforcing it."""
        self._min_width = width
        self._min_height = height

    def winfo_width(self) -> int:
        """Return the current window width."""
        return self._width

    def winfo_height(self) -> int:
        """Return the current window height."""
        return self._height

    def winfo_rootx(self) -> int:
        """Return 0, a placeholder for the window's screen-space x origin."""
        return 0

    def winfo_rooty(self) -> int:
        """Return 0, a placeholder for the window's screen-space y origin."""
        return 0

    def winfo_screenwidth(self) -> int:
        """Return the minimum width when set, otherwise the current width."""
        return self._min_width or self._width

    def winfo_screenheight(self) -> int:
        """Return the minimum height when set, otherwise the current height."""
        return self._min_height or self._height

    def winfo_children(self) -> list[Widget]:
        """Return the widgets currently parented to this root."""
        from tkwebview.widgets.base import Widget

        return Widget._children_for_id(self.widget_id)

    @property
    def master(self) -> RootWidget:
        """Return the root widget used as the grid master for children."""
        return self._get_master()

    @property
    def bridge(self) -> Bridge:
        """Return the browser bridge from the underlying root widget."""
        return self._get_master().bridge

    @property
    def widget_id(self) -> str:
        """Return the root widget's id (always ``"root"``)."""
        return self._get_master().widget_id
