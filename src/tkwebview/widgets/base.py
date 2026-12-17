"""Base widget types."""

from __future__ import annotations

import math
import weakref
from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Any, Callable, ClassVar, Protocol

from tkwebview.compat import Event, Misc
from tkwebview.image import normalize_widget_props
from tkwebview.internal.bridge import BridgeLike

if TYPE_CHECKING:
    from tkwebview.app import Tk


def _default_root() -> Tk | None:
    """Return the running application root, or None when unavailable."""
    try:
        from tkwebview.app import get_default_root
    except ImportError:
        return None
    return get_default_root()


class MasterProvider(Protocol):
    """Protocol for widgets that can provide a bridge."""

    @property
    def bridge(self) -> BridgeLike:
        """Return the bridge used to send commands to the client."""

    @property
    def widget_id(self) -> str:
        """Return the widget's unique identifier."""


class LayoutManager(str, Enum):
    """Geometry managers a widget can be managed by."""

    PACK = "pack"
    GRID = "grid"
    PLACE = "place"


@dataclass
class Widget(Misc):
    """Base widget storing common metadata."""

    _registry: ClassVar[weakref.WeakValueDictionary[str, Widget]] = (
        weakref.WeakValueDictionary()
    )
    _children_registry: ClassVar[dict[str, list[weakref.ref[Widget]]]] = {}

    bridge: BridgeLike
    widget_type: str
    widget_id: str = field(init=False)
    parent_id: str | None = None
    object_name: str | None = None
    _bound_events: set[str] = field(default_factory=set, init=False, repr=False)
    _grid_info: dict[str, Any] = field(default_factory=dict, init=False, repr=False)
    _grid_removed: bool = field(default=False, init=False, repr=False)
    _layout_manager: LayoutManager | None = field(default=None, init=False, repr=False)
    _destroyed: bool = field(default=False, init=False, repr=False)
    _x: int | None = field(default=None, init=False, repr=False)
    _y: int | None = field(default=None, init=False, repr=False)
    _width: int | None = field(default=None, init=False, repr=False)
    _height: int | None = field(default=None, init=False, repr=False)
    _configure_bound: bool = field(default=False, init=False, repr=False)
    _config: dict[str, Any] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self) -> None:
        self._bound_events = set()
        self._grid_info = {}
        self._grid_removed = False
        self._x = None
        self._y = None
        self._width = None
        self._height = None
        self._configure_bound = False
        self._config = {}
        self.widget_id = self.bridge.next_id()
        self._register_widget()

    def _register_widget(self) -> None:
        Widget._registry[self.widget_id] = self
        if not self.parent_id:
            return
        children = Widget._children_registry.setdefault(self.parent_id, [])
        children.append(weakref.ref(self))

    def _unregister_widget(self) -> None:
        Widget._registry.pop(self.widget_id, None)
        if not self.parent_id:
            return
        children = Widget._children_registry.get(self.parent_id)
        if not children:
            return
        remaining: list[weakref.ref[Widget]] = []
        for ref in children:
            child = ref()
            if child is None or child is self:
                continue
            remaining.append(ref)
        if remaining:
            Widget._children_registry[self.parent_id] = remaining
        else:
            Widget._children_registry.pop(self.parent_id, None)

    @classmethod
    def _children_for_id(cls, widget_id: str) -> list[Widget]:
        refs = cls._children_registry.get(widget_id, [])
        if not refs:
            return []
        children: list[Widget] = []
        live_refs: list[weakref.ref[Widget]] = []
        for ref in refs:
            child = ref()
            if child is None or child._destroyed:
                continue
            children.append(child)
            live_refs.append(ref)
        if live_refs != refs:
            if live_refs:
                cls._children_registry[widget_id] = live_refs
            else:
                cls._children_registry.pop(widget_id, None)
        return children

    def _create(self, props: dict[str, Any] | None = None) -> None:
        payload: dict[str, Any] = {
            "type": "create",
            "widget": self.widget_type,
            "id": self.widget_id,
            "parent": self.parent_id,
        }
        raw_props: dict[str, Any] = dict(props or {})
        combined_props: dict[str, Any] = {}
        if raw_props:
            combined_props.update(normalize_widget_props(raw_props))
        if self.object_name is not None:
            combined_props["object_name"] = self.object_name
        if combined_props:
            payload["props"] = combined_props
        if raw_props:
            self._update_config(raw_props)
        self.bridge.send_command(payload)
        self._apply_size_hint(combined_props)
        self._ensure_winfo_binding()

    def _apply_size_hint(self, props: dict[str, Any]) -> None:
        if not props:
            return
        self._update_winfo_from_values(
            width=props.get("width"),
            height=props.get("height"),
        )

    def _ensure_winfo_binding(self) -> None:
        if self._configure_bound:
            return
        self._configure_bound = True
        self._register_binding(
            "<Configure>",
            self._handle_configure_event,
            add=True,
            internal=True,
        )

    def _handle_configure_event(self, payload: dict[str, Any]) -> None:
        self._update_winfo_from_values(
            width=payload.get("width"),
            height=payload.get("height"),
            x=payload.get("x"),
            y=payload.get("y"),
        )

    def _register_binding(
        self,
        event: str,
        callback: Callable[[dict[str, Any]], None],
        *,
        add: bool,
        internal: bool,
    ) -> str | None:
        if not event:
            return None
        wrapped = self._wrap_event_callback(callback)
        token = self.bridge.register_callback(
            self.widget_id,
            event,
            wrapped,
            add=add,
            internal=internal,
        )
        if event not in self._bound_events:
            self._bound_events.add(event)
            self.bridge.send_command(
                {
                    "type": "bind",
                    "id": self.widget_id,
                    "event": event,
                },
            )
        return token

    def _wrap_event_callback(
        self,
        callback: Callable[[dict[str, Any]], None],
    ) -> Callable[[dict[str, Any] | Event], None]:
        def handler(payload: dict[str, Any] | Event) -> None:
            if isinstance(payload, Event):
                payload.widget = self
                callback(payload)
                return
            callback(Event(payload, widget=self))

        return handler

    def _update_config(self, props: dict[str, Any]) -> None:
        for key, value in props.items():
            self._config[str(key).lower()] = value

    def _apply_state_option(self, props: dict[str, Any], state_value: object) -> None:
        if state_value is None:
            return
        tokens: list[str] = []
        if isinstance(state_value, (list, tuple, set)):
            for entry in state_value:
                tokens.extend(str(entry).split())
        else:
            tokens.extend(str(state_value).split())
        for token in tokens:
            if not token:
                continue
            normalized = token.strip().lower()
            if normalized == "normal":
                props["disabled"] = False
                props["readonly"] = False
                continue
            enabled = not normalized.startswith("!")
            name = normalized[1:] if normalized.startswith("!") else normalized
            name = name.strip().lower()
            if name in {"disabled", "readonly", "alternate", "invalid"}:
                props[name] = enabled
        if props.get("disabled"):
            props.pop("readonly", None)
        elif props.get("readonly"):
            props["disabled"] = False

    def _resolve_state(self) -> str:
        has_state_flags = any(
            key in self._config
            for key in ("disabled", "readonly", "alternate", "invalid")
        )
        if has_state_flags:
            if self._config.get("disabled"):
                return "disabled"
            if self._config.get("readonly"):
                return "readonly"
            if self._config.get("invalid"):
                return "invalid"
            if self._config.get("alternate"):
                return "alternate"
            return "normal"
        state_value = self._config.get("state")
        if state_value is not None:
            if isinstance(state_value, (list, tuple, set)):
                return " ".join(str(item) for item in state_value)
            return str(state_value)
        return "normal"

    @staticmethod
    def _coerce_int(value: Any) -> int | None:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(number):
            return None
        return int(round(number))

    def _update_winfo_from_values(
        self,
        *,
        width: object | None = None,
        height: object | None = None,
        x: object | None = None,
        y: object | None = None,
    ) -> None:
        if width is not None:
            parsed = self._coerce_int(width)
            if parsed is not None:
                self._width = parsed
        if height is not None:
            parsed = self._coerce_int(height)
            if parsed is not None:
                self._height = parsed
        if x is not None:
            parsed = self._coerce_int(x)
            if parsed is not None:
                self._x = parsed
        if y is not None:
            parsed = self._coerce_int(y)
            if parsed is not None:
                self._y = parsed

    def bind(
        self,
        event: str,
        callback: Callable[[dict[str, Any]], None] | None,
        add: str | bool | None = None,
    ) -> str | None:
        """Bind ``callback`` to ``event`` and return the registration token.

        Returns None when ``callback`` is None; pass ``add="+"`` or True to add
        the binding alongside existing ones.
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
        """Remove bindings for ``event``.

        With ``funcid``, remove only that callback token; otherwise remove
        every user callback for the event while keeping internal bindings.
        """
        if not event:
            return
        if funcid is not None:
            self.bridge.unregister_callback(
                self.widget_id,
                event,
                token=str(funcid),
            )
            return
        self.bridge.unregister_callback(
            self.widget_id,
            event,
            keep_internal=True,
        )

    def event_generate(self, sequence: str, **kwargs: Any) -> None:
        """Emit a synthetic ``sequence`` event with ``kwargs`` as its payload."""
        payload: dict[str, Any] = {}
        if kwargs:
            payload.update(kwargs)
        payload.setdefault("type", sequence)
        self.bridge.emit_event(self.widget_id, sequence, payload)

    def after(
        self,
        milliseconds: int,
        callback: Callable[..., None] | None = None,
        *args: object,
    ) -> str:
        """Schedule ``callback`` after ``milliseconds`` and return the token."""

        def wrapped() -> None:
            if callback is None:
                return
            callback(*args)

        scheduled = wrapped if args or callback is None else callback
        scheduler = self.bridge.scheduler
        if scheduler is not None:
            return scheduler.after(milliseconds, scheduled)
        root = _default_root()
        if root is not None:
            token = root.after(milliseconds, callback, *args)
            scheduler = getattr(root, "_scheduler", None)
            if scheduler is not None and self.bridge.scheduler is None:
                self.bridge.scheduler = scheduler
            return token
        from tkwebview.internal.scheduler import Scheduler

        scheduler = Scheduler()
        self.bridge.scheduler = scheduler
        return scheduler.after(milliseconds, scheduled)

    def after_cancel(self, token: object) -> None:
        """Cancel a pending :meth:`after` callback using its token."""
        if not token:
            return
        token_str = str(token)
        scheduler = self.bridge.scheduler
        if scheduler is not None:
            scheduler.after_cancel(token_str)
            return
        root = _default_root()
        if root is not None:
            root.after_cancel(token_str)
            scheduler = getattr(root, "_scheduler", None)
            if scheduler is not None and self.bridge.scheduler is None:
                self.bridge.scheduler = scheduler

    def configure(self, **kwargs: Any) -> None:
        """Set widget options and forward them to the client.

        A ``state`` option is translated into ``disabled``/``readonly`` flags
        before the update is sent.
        """
        config_kwargs = dict(kwargs)
        payload_kwargs = dict(kwargs)
        state_value = payload_kwargs.pop("state", None)
        if state_value is not None:
            self._apply_state_option(payload_kwargs, state_value)
        normalized = normalize_widget_props(payload_kwargs)
        if config_kwargs:
            self._update_config(config_kwargs)
        if payload_kwargs:
            self._update_config(payload_kwargs)
        self._update_winfo_from_values(
            width=normalized.get("width"),
            height=normalized.get("height"),
        )
        self.bridge.send_command(
            {
                "type": "configure",
                "id": self.widget_id,
                "props": normalized,
            },
        )

    def config(self, **kwargs: Any) -> None:
        """Alias for :meth:`configure`."""
        self.configure(**kwargs)

    def state(self, states: Iterable[str] | None = None) -> None:
        """Apply state flags such as ``"disabled"`` or ``"!readonly"``.

        A ``!`` prefix clears the flag; unrecognized names are ignored.
        """
        if not states:
            return
        updates: dict[str, bool] = {}
        entries = [states] if isinstance(states, str) else states
        for entry in entries:
            if not entry:
                continue
            for token in str(entry).split():
                if not token:
                    continue
                enabled = not token.startswith("!")
                name = token[1:] if token.startswith("!") else token
                name = name.strip().lower()
                if name in {"disabled", "readonly", "alternate", "invalid"}:
                    updates[name] = enabled
        if updates:
            self.configure(**updates)

    def destroy(self) -> None:
        """Destroy the widget, unregister it, and notify the client."""
        if self._destroyed:
            return
        self._destroyed = True
        self._unregister_widget()
        self.bridge.send_command(
            {
                "type": "destroy",
                "id": self.widget_id,
            },
        )

    def cget(self, option: str) -> object | None:
        """Return the current value of ``option``, or None when it is unset."""
        key = str(option).strip().lower()
        if not key:
            return None
        if key == "state":
            return self._resolve_state()
        return self._config.get(key)

    def __getitem__(self, option: str) -> object | None:
        return self.cget(option)

    def __setitem__(self, option: str, value: object) -> None:
        self.configure(**{str(option): value})

    def winfo_width(self) -> int:
        """Return the widget's current width in pixels, or 0 when unknown."""
        if self._width is None:
            return 0
        return int(self._width)

    def winfo_height(self) -> int:
        """Return the widget's current height in pixels, or 0 when unknown."""
        if self._height is None:
            return 0
        return int(self._height)

    def winfo_x(self) -> int:
        """Return the widget's x offset within its parent, or 0 when unknown."""
        if self._x is None:
            return 0
        return int(self._x)

    def winfo_y(self) -> int:
        """Return the widget's y offset within its parent, or 0 when unknown."""
        if self._y is None:
            return 0
        return int(self._y)

    def winfo_rootx(self) -> int:
        """Return the widget's x position (currently the same as winfo_x)."""
        return self.winfo_x()

    def winfo_rooty(self) -> int:
        """Return the widget's y position (currently the same as winfo_y)."""
        return self.winfo_y()

    def winfo_reqwidth(self) -> int:
        """Return the widget's requested width (currently equals winfo_width)."""
        return self.winfo_width()

    def winfo_reqheight(self) -> int:
        """Return the widget's requested height (currently equals winfo_height)."""
        return self.winfo_height()

    def winfo_screenwidth(self) -> int:
        """Return the screen width from the default root, or the widget's width."""
        root = _default_root()
        if root is not None:
            return root.winfo_screenwidth()
        return self.winfo_width()

    def winfo_screenheight(self) -> int:
        """Return the screen height from the default root, or the widget's height."""
        root = _default_root()
        if root is not None:
            return root.winfo_screenheight()
        return self.winfo_height()

    def winfo_children(self) -> list[Widget]:
        """Return the list of live child widgets."""
        return self._children_for_id(self.widget_id)

    def winfo_manager(self) -> str:
        """Return the managing geometry manager's name, or "" when unmanaged."""
        return self._layout_manager or ""

    def winfo_exists(self) -> int:
        """Return 1 if the widget has not been destroyed, otherwise 0."""
        return 0 if self._destroyed else 1

    def winfo_geometry(self) -> str:
        """Return the geometry string in ``WIDTHxHEIGHT+X+Y`` form."""
        return (
            f"{self.winfo_width()}x{self.winfo_height()}"
            f"+{self.winfo_x()}+{self.winfo_y()}"
        )

    def update_idletasks(self) -> None:
        """Run pending scheduled tasks immediately by draining the scheduler."""
        scheduler = self.bridge.scheduler
        if scheduler is not None:
            scheduler.drain()
            return
        root = _default_root()
        if root is not None:
            root_scheduler = getattr(root, "_scheduler", None)
            if root_scheduler:
                root_scheduler.drain()

    def pack(
        self,
        padx: int | tuple[int, int] | None = None,
        pady: int | tuple[int, int] | None = None,
        fill: str | None = None,
        expand: bool | None = None,
        side: str | None = None,
        anchor: str | None = None,
        ipadx: int | tuple[int, int] | None = None,
        ipady: int | tuple[int, int] | None = None,
        in_: MasterProvider | str | None = None,
        before: MasterProvider | str | None = None,
        after: MasterProvider | str | None = None,
        **kwargs: Any,
    ) -> None:
        """Manage the widget with the pack geometry manager."""
        self._layout_manager = LayoutManager.PACK
        parent_id = self._resolve_widget_id(in_) or self.parent_id
        before_id = self._resolve_widget_id(before)
        after_id = self._resolve_widget_id(after)
        props: dict[str, Any] = {
            "padx": padx,
            "pady": pady,
            "fill": fill,
            "expand": expand,
            "side": side,
            "anchor": anchor,
            "ipadx": ipadx,
            "ipady": ipady,
            **kwargs,
        }
        if before_id is not None:
            props["before"] = before_id
        if after_id is not None:
            props["after"] = after_id
        self.bridge.send_command(
            {
                "type": "layout",
                "id": self.widget_id,
                "parent": parent_id,
                "manager": "pack",
                "props": props,
            },
        )

    def grid(
        self,
        row: int = 0,
        column: int = 0,
        rowspan: int = 1,
        columnspan: int = 1,
        padx: int | tuple[int, int] | None = None,
        pady: int | tuple[int, int] | None = None,
        ipadx: int | tuple[int, int] | None = None,
        ipady: int | tuple[int, int] | None = None,
        sticky: str | None = None,
        in_: MasterProvider | str | None = None,
        **kwargs: Any,
    ) -> None:
        """Manage the widget with the grid geometry manager."""
        self._layout_manager = LayoutManager.GRID
        parent_id = self._resolve_widget_id(in_) or self.parent_id
        self._grid_info = {
            "row": row,
            "column": column,
            "rowspan": rowspan,
            "columnspan": columnspan,
            "padx": padx,
            "pady": pady,
            "ipadx": ipadx,
            "ipady": ipady,
            "sticky": sticky,
            "in": parent_id,
        }
        self._grid_removed = False
        self.bridge.send_command(
            {
                "type": "layout",
                "id": self.widget_id,
                "parent": parent_id,
                "manager": "grid",
                "props": {
                    "row": row,
                    "column": column,
                    "rowspan": rowspan,
                    "columnspan": columnspan,
                    "padx": padx,
                    "pady": pady,
                    "ipadx": ipadx,
                    "ipady": ipady,
                    "sticky": sticky,
                    **kwargs,
                },
            },
        )

    def grid_configure(
        self,
        row: int | None = None,
        column: int | None = None,
        rowspan: int | None = None,
        columnspan: int | None = None,
        padx: int | tuple[int, int] | None = None,
        pady: int | tuple[int, int] | None = None,
        ipadx: int | tuple[int, int] | None = None,
        ipady: int | tuple[int, int] | None = None,
        sticky: str | None = None,
        in_: MasterProvider | str | None = None,
        **kwargs: Any,
    ) -> None:
        """Update grid options, keeping values set by earlier grid calls.

        Options left as None retain their previous values; without prior grid
        info, Tk defaults (row 0, column 0, span 1) are used.
        """
        self._layout_manager = LayoutManager.GRID
        info = (
            dict(self._grid_info)
            if self._grid_info
            else {
                "row": 0,
                "column": 0,
                "rowspan": 1,
                "columnspan": 1,
                "padx": None,
                "pady": None,
                "ipadx": None,
                "ipady": None,
                "sticky": None,
                "in": self.parent_id,
            }
        )
        if row is not None:
            info["row"] = row
        if column is not None:
            info["column"] = column
        if rowspan is not None:
            info["rowspan"] = rowspan
        if columnspan is not None:
            info["columnspan"] = columnspan
        if padx is not None:
            info["padx"] = padx
        if pady is not None:
            info["pady"] = pady
        if ipadx is not None:
            info["ipadx"] = ipadx
        if ipady is not None:
            info["ipady"] = ipady
        if sticky is not None:
            info["sticky"] = sticky
        if in_ is not None:
            info["in"] = self._resolve_widget_id(in_) or self.parent_id
        parent_id = info.get("in") or self.parent_id
        self._grid_info = info
        self._grid_removed = False
        self.bridge.send_command(
            {
                "type": "layout",
                "id": self.widget_id,
                "parent": parent_id,
                "manager": "grid",
                "props": {
                    "row": info.get("row"),
                    "column": info.get("column"),
                    "rowspan": info.get("rowspan"),
                    "columnspan": info.get("columnspan"),
                    "padx": info.get("padx"),
                    "pady": info.get("pady"),
                    "ipadx": info.get("ipadx"),
                    "ipady": info.get("ipady"),
                    "sticky": info.get("sticky"),
                    **kwargs,
                },
            },
        )

    def grid_remove(self) -> None:
        """Unmap the widget from grid while remembering its grid options."""
        self._grid_removed = True
        self._forget_layout(LayoutManager.GRID)

    def grid_info(self) -> dict[str, Any]:
        """Return the widget's grid options, or {} when not currently gridded."""
        if self._grid_removed or not self._grid_info:
            return {}
        return dict(self._grid_info)

    def rowconfigure(
        self,
        index: int,
        weight: int | None = None,
        minsize: int | None = None,
        uniform: str | None = None,
    ) -> None:
        """Configure weight, minsize, and uniform for the grid row ``index``."""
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
        """Configure weight, minsize, and uniform for the grid column ``index``."""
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

    def grid_propagate(self, flag: bool = True) -> None:
        """Enable or disable geometry propagation for the grid manager."""
        self.configure(grid_propagate=flag)

    def place(
        self,
        x: int | None = None,
        y: int | None = None,
        relx: float | None = None,
        rely: float | None = None,
        relwidth: float | None = None,
        relheight: float | None = None,
        width: int | None = None,
        height: int | None = None,
        anchor: str | None = None,
        bordermode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Manage the widget with the place geometry manager."""
        self._layout_manager = LayoutManager.PLACE
        self.bridge.send_command(
            {
                "type": "layout",
                "id": self.widget_id,
                "parent": self.parent_id,
                "manager": "place",
                "props": {
                    "x": x,
                    "y": y,
                    "relx": relx,
                    "rely": rely,
                    "relwidth": relwidth,
                    "relheight": relheight,
                    "width": width,
                    "height": height,
                    "anchor": anchor,
                    "bordermode": bordermode,
                    **kwargs,
                },
            },
        )

    def pack_forget(self) -> None:
        """Unmap a widget managed by the pack geometry manager."""
        self._forget_layout(LayoutManager.PACK)

    def grid_forget(self) -> None:
        """Unmap a widget managed by grid and clear its grid options."""
        self._forget_layout(LayoutManager.GRID)
        self._grid_info.clear()
        self._grid_removed = False

    def place_forget(self) -> None:
        """Unmap a widget managed by the place geometry manager."""
        self._forget_layout(LayoutManager.PLACE)

    def focus_set(self) -> None:
        """Direct keyboard focus to this widget."""
        self.bridge.send_command(
            {
                "type": "focus",
                "id": self.widget_id,
            },
        )

    def _forget_layout(self, manager: LayoutManager) -> None:
        if self._layout_manager is manager:
            self._layout_manager = None
        self.bridge.send_command(
            {
                "type": "layout-forget",
                "id": self.widget_id,
                "manager": manager,
            },
        )

    @staticmethod
    def _resolve_widget_id(widget: MasterProvider | str | None) -> str | None:
        if widget is None:
            return None
        widget_id = getattr(widget, "widget_id", None)
        if widget_id is not None:
            return str(widget_id)
        if isinstance(widget, str):
            return widget
        return None
