"""Python/JS bridge for the websocket UI server."""

from __future__ import annotations

import logging
import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from functools import partial
from typing import Any, Callable

from fastapi import WebSocket

from tkwebview.internal.scheduler import Scheduler
from tkwebview.internal.server import WebServer

LOGGER = logging.getLogger(__name__)


class BridgeLike(ABC):
    """Interface shared by :class:`Bridge` and no-op fallbacks.

    Implementations own a scheduler (possibly ``None`` for inert bridges),
    allocate widget/callback identifiers, and deliver commands and events to
    the browser.
    """

    scheduler: Scheduler | None

    @abstractmethod
    def next_id(self) -> str:
        """Return a fresh identifier for a widget or dialog."""
        ...

    @abstractmethod
    def register_callback(
        self,
        callback_id: str,
        event: str,
        callback: Callable[[dict[str, Any]], None],
        *,
        add: bool = False,
        internal: bool = False,
    ) -> str:
        """Register a callback for an event and return its removal token.

        Unless ``add`` is true, existing non-internal callbacks for the same
        event are replaced.
        """
        ...

    @abstractmethod
    def unregister_callback(
        self,
        widget_id: str,
        event: str,
        token: str | None = None,
        *,
        keep_internal: bool = False,
    ) -> None:
        """Remove callbacks registered for a widget event, optionally by token."""
        ...

    @abstractmethod
    def emit_event(self, widget_id: str, event: str, payload: dict[str, Any]) -> None:
        """Deliver an event payload to the callbacks registered for a widget."""
        ...

    @abstractmethod
    def send_command(self, command: dict[str, Any], *, record: bool = True) -> None:
        """Send a command dict to the browser, optionally recording it for replay."""
        ...

    @abstractmethod
    def send_binary(self, widget_id: str, payload: bytes) -> None:
        """Send a binary payload to the browser for a widget."""
        ...


@dataclass
class CallbackEntry:
    """A registered callback entry with its token and internal flag."""

    token: str
    callback: Callable[[dict[str, Any]], None]
    internal: bool = False


@dataclass
class Bridge(BridgeLike):
    """Bridge between Python callbacks and the JS runtime."""

    server: WebServer
    scheduler: Scheduler | None
    _id_counter: int = 0
    _callback_counter: int = 0
    _callbacks: dict[str, dict[str, list[CallbackEntry]]] = field(default_factory=dict)
    _history: list[dict[str, Any]] = field(default_factory=list)
    _history_lock: threading.Lock = field(default_factory=threading.Lock)
    _binary_cache: dict[str, bytes] = field(default_factory=dict)
    _binary_lock: threading.Lock = field(default_factory=threading.Lock)

    def __post_init__(self) -> None:
        self.server.set_handlers(
            on_connect=self._handle_connect,
            on_disconnect=self._handle_disconnect,
            on_message=self._handle_message,
        )

    def register_callback(
        self,
        callback_id: str,
        event: str,
        callback: Callable[[dict[str, Any]], None],
        *,
        add: bool = False,
        internal: bool = False,
    ) -> str:
        """Register a callback for an event and return its removal token.

        Unless ``add`` is true, existing non-internal callbacks for the same
        event are replaced.
        """
        token = self._next_callback_token()
        entry = CallbackEntry(token=token, callback=callback, internal=internal)
        event_callbacks = self._callbacks.setdefault(callback_id, {})
        entries = event_callbacks.get(event, [])
        if not add:
            entries = [item for item in entries if item.internal]
        entries.append(entry)
        event_callbacks[event] = entries
        return token

    def next_id(self) -> str:
        """Return a fresh ``twv-N`` identifier."""
        self._id_counter += 1
        return f"twv-{self._id_counter}"

    def emit_event(self, widget_id: str, event: str, payload: dict[str, Any]) -> None:
        """Queue an event's callbacks on the scheduler with an Event payload.

        The payload is wrapped in an :class:`Event` bound to the widget; nothing
        happens when there are no callbacks or no scheduler.
        """
        LOGGER.info("Event %s for %s: %s", event, widget_id, payload)
        callbacks = self._callbacks.get(widget_id, {}).get(event)
        if not callbacks or not self.scheduler:
            return
        from tkwebview.compat import Event

        widget = self._resolve_event_widget(widget_id)
        for entry in list(callbacks):
            if isinstance(payload, Event):
                event_widget = payload.widget if payload.widget is not None else widget
                event_payload = Event(payload, widget=event_widget)
            else:
                event_payload = Event(payload, widget=widget)
            self.scheduler.enqueue(partial(entry.callback, event_payload))

    def send_command(self, command: dict[str, Any], *, record: bool = True) -> None:
        """Send a command to the browser and record it for replay when record is set."""
        if record:
            with self._history_lock:
                self._history.append(command)
        self.server.send(command)

    def unregister_callback(
        self,
        widget_id: str,
        event: str,
        token: str | None = None,
        *,
        keep_internal: bool = False,
    ) -> None:
        """Remove callbacks for a widget event.

        With ``token``, only that entry is removed. Without a token,
        non-internal entries are removed unless ``keep_internal`` keeps them.
        """
        callbacks = self._callbacks.get(widget_id)
        if not callbacks:
            return
        entries = callbacks.get(event, [])
        if token is not None:
            entries = [item for item in entries if item.token != token]
        elif keep_internal:
            entries = [item for item in entries if item.internal]
        else:
            entries = []
        if entries:
            callbacks[event] = entries
        else:
            callbacks.pop(event, None)
        if not callbacks:
            self._callbacks.pop(widget_id, None)

    def send_binary(self, widget_id: str, payload: bytes) -> None:
        """Send a binary frame to all clients and cache it for reconnects."""
        with self._binary_lock:
            self._binary_cache[widget_id] = payload
        self.server.send_bytes(payload)

    async def _handle_connect(self, socket: WebSocket) -> None:
        with self._history_lock:
            history = list(self._history)
        for command in history:
            await self.server.send_to(socket, command)
        with self._binary_lock:
            binary_frames = list(self._binary_cache.values())
        for payload in binary_frames:
            await self.server.send_bytes_to(socket, payload)

    async def _handle_disconnect(self, socket: WebSocket) -> None:
        LOGGER.info("Websocket client disconnected: %s", socket.client)

    def _handle_message(self, message: dict[str, Any]) -> None:
        message_type = message.get("type")
        if message_type != "event":
            LOGGER.debug("Ignoring websocket message: %s", message_type)
            return
        widget_id = str(message.get("id", ""))
        event = str(message.get("event", ""))
        payload = message.get("payload")
        if not isinstance(payload, dict):
            payload = {}
        if not widget_id or not event:
            return
        self.emit_event(widget_id, event, payload)

    def _next_callback_token(self) -> str:
        self._callback_counter += 1
        return f"cb-{self._callback_counter}"

    def _resolve_event_widget(self, widget_id: str) -> object | None:
        if widget_id == "root":
            try:
                from tkwebview.app import get_default_root
            except ImportError:
                return None
            return get_default_root()
        try:
            from tkwebview.widgets.base import Widget
        except ImportError:
            return None
        return Widget._registry.get(widget_id)
