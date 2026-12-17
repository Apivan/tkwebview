"""Simple menu models for Tk-style widgets."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Callable

from tkwebview.app import get_default_root
from tkwebview.internal.bridge import Bridge

if TYPE_CHECKING:
    from tkwebview.internal.scheduler import Scheduler


@dataclass(frozen=True)
class MenuItem:
    """A single menu entry: a label, optional command, or separator."""

    label: str
    command: Callable[[], None] | None = None
    separator: bool = False


@dataclass
class Menu:
    """Tk-style menu model that can render as a popup in the webview."""

    items: list[MenuItem] = field(default_factory=list)
    _listeners: list[Callable[[Menu], None]] = field(
        default_factory=list,
        init=False,
        repr=False,
    )
    _master: object | None = field(default=None, init=False, repr=False)
    _popup_id: str | None = field(default=None, init=False, repr=False)
    _popup_done: threading.Event | None = field(default=None, init=False, repr=False)

    def __init__(
        self,
        master: object | None = None,
        *,
        tearoff: bool | None = None,
    ) -> None:
        self.items = []
        self._listeners = []
        self._master = master
        self._popup_id = None
        self._popup_done = None

    def add_listener(self, callback: Callable[[Menu], None]) -> None:
        """Register a callback invoked with the menu whenever its items change."""
        if callback not in self._listeners:
            self._listeners.append(callback)

    def _notify(self) -> None:
        for callback in list(self._listeners):
            callback(self)

    def add_command(
        self, label: str, command: Callable[[], None] | None = None
    ) -> None:
        """Append a labelled command item and notify listeners."""
        self.items.append(MenuItem(label=label, command=command))
        self._notify()

    def add_separator(self) -> None:
        """Append a separator item and notify listeners."""
        self.items.append(MenuItem(label="", separator=True))
        self._notify()

    def delete(self, first: int | str, last: int | str | None = None) -> None:
        """Remove items between two indices, accepting "end"/"last" as positions."""
        if not self.items:
            return
        start = self._resolve_index(first)
        if start is None:
            return
        end = start if last is None else self._resolve_index(last)
        if end is None:
            return
        if start < 0:
            start = 0
        if end < 0:
            end = 0
        if start >= len(self.items):
            return
        if end >= len(self.items):
            end = len(self.items) - 1
        if start > end:
            start, end = end, start
        del self.items[start : end + 1]
        self._notify()

    def index(self, index: int | str) -> int | None:
        """Resolve an index token to a position, or None if invalid or out of range."""
        resolved = self._resolve_index(index)
        if resolved is None:
            return None
        if resolved < 0 or resolved >= len(self.items):
            return None
        return resolved

    def tk_popup(
        self, x: int | float, y: int | float, entry: int | None = None
    ) -> None:
        """Show the menu as a popup at (x, y) and block until it is dismissed.

        The chosen item's command runs before returning. Requires an active
        Tk mainloop; any previously open popup is closed first.
        """
        bridge = self._resolve_bridge()
        scheduler = bridge.scheduler
        if scheduler is None:
            raise RuntimeError("Menu popups require an active Tk mainloop.")
        if self._popup_id is not None:
            self.grab_release()
        popup_id = bridge.next_id()
        completed = threading.Event()
        self._popup_id = popup_id
        self._popup_done = completed

        def _handle_select(payload: dict[str, object]) -> None:
            index: Any = payload.get("index")
            if not isinstance(index, int):
                try:
                    index = int(index)
                except (TypeError, ValueError):
                    completed.set()
                    return
            if index < 0 or index >= len(self.items):
                completed.set()
                return
            item = self.items[index]
            try:
                if not item.separator and item.command:
                    item.command()
            finally:
                completed.set()

        def _handle_dismiss(payload: dict[str, object]) -> None:
            _ = payload
            completed.set()

        bridge.register_callback(popup_id, "select", _handle_select)
        bridge.register_callback(popup_id, "menu-dismiss", _handle_dismiss)
        x_value = self._coerce_coordinate(x)
        y_value = self._coerce_coordinate(y)
        bridge.send_command(
            {
                "type": "dialog",
                "id": popup_id,
                "dialog": "menu",
                "payload": {
                    "x": x_value,
                    "y": y_value,
                    "entry": entry,
                    "items": [
                        {"label": item.label, "separator": item.separator}
                        for item in self.items
                    ],
                },
            },
            record=False,
        )

        self._wait_for_popup(scheduler, completed)

        bridge.unregister_callback(popup_id, "select")
        bridge.unregister_callback(popup_id, "menu-dismiss")
        if self._popup_id == popup_id:
            self._popup_id = None
            self._popup_done = None

    def _wait_for_popup(self, scheduler: Scheduler, completed: threading.Event) -> None:
        """Block until the popup completes, draining when on the scheduler thread.

        Waiting on the scheduler's own worker thread would deadlock on
        ``completed.wait()``; that path drains the queue instead.
        """
        scheduler_thread = getattr(scheduler, "_thread", None)
        if threading.current_thread() == scheduler_thread:
            while not completed.is_set():
                scheduler.drain()
                time.sleep(0.01)
        else:
            completed.wait()

    def grab_release(self) -> None:
        """Close the open popup and release the blocked ``tk_popup`` call."""
        if not self._popup_id:
            return
        popup_id = self._popup_id
        completed = self._popup_done
        self._popup_id = None
        self._popup_done = None
        try:
            bridge = self._resolve_bridge()
        except RuntimeError:
            if completed:
                completed.set()
            return
        bridge.send_command(
            {
                "type": "dialog",
                "id": popup_id,
                "dialog": "menu",
                "payload": {"action": "close"},
            },
            record=False,
        )
        if completed:
            completed.set()

    def _resolve_index(self, value: int | str | None) -> int | None:
        if value is None:
            return None
        if isinstance(value, str):
            token = value.strip().lower()
            if token in {"end", "last"}:
                return len(self.items) - 1
            try:
                return int(token)
            except ValueError:
                return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _coerce_coordinate(value: Any) -> int:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return 0
        return int(round(number))

    def _resolve_bridge(self) -> Bridge:
        master = self._master
        bridge = getattr(master, "bridge", None)
        if isinstance(bridge, Bridge):
            return bridge
        root = get_default_root()
        if root is None:
            raise RuntimeError("Menus require a Tk instance to be created.")
        return root.bridge
