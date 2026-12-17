"""Scheduling helper for Tk-compatible callbacks."""

from __future__ import annotations

import logging
import queue
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

LOGGER = logging.getLogger(__name__)


@dataclass
class Scheduler:
    """Simple timer scheduler and UI queue."""

    _queue: queue.Queue[Callable[[], None]] = field(
        default_factory=queue.Queue,
    )
    _timers: dict[str, float] = field(default_factory=dict)
    _callbacks: dict[str, Callable[[], None]] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock)
    _running: bool = False
    _thread: threading.Thread | None = None
    _counter: int = 0

    def start(self) -> None:
        """Start the background timer thread if it is not already running."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop the timer thread, waiting up to one second for it to exit."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=1)

    def after(self, milliseconds: int, callback: Callable[[], None]) -> str:
        """Run ``callback`` after a delay in milliseconds and return its token."""
        token = self._next_token()
        with self._lock:
            self._timers[token] = time.time() + milliseconds / 1000.0
            self._callbacks[token] = callback
        return token

    def after_cancel(self, token: str) -> None:
        """Cancel a pending timer by its token."""
        with self._lock:
            self._timers.pop(token, None)
            self._callbacks.pop(token, None)

    def enqueue(self, callback: Callable[[], None]) -> None:
        """Queue a callback for the next drain of the UI queue."""
        self._queue.put(callback)

    def drain(self) -> None:
        """Run all queued callbacks, logging and skipping any that fail."""
        while not self._queue.empty():
            callback = self._queue.get()
            try:
                callback()
            except Exception:
                LOGGER.exception("Scheduled callback failed")

    def _next_token(self) -> str:
        self._counter += 1
        return f"after-{self._counter}"

    def _run(self) -> None:
        while self._running:
            now = time.time()
            due: dict[str, Callable[[], None]] = {}
            with self._lock:
                for token, when in list(self._timers.items()):
                    if when <= now:
                        callback = self._callbacks.pop(token, None)
                        self._timers.pop(token, None)
                        if callback:
                            due[token] = callback
            for callback in due.values():
                self.enqueue(callback)
            self.drain()
            time.sleep(0.01)
