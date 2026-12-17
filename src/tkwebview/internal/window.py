"""Webview window adapter backed by a FastAPI server."""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path

import webview

from tkwebview.internal.bridge import Bridge
from tkwebview.internal.scheduler import Scheduler
from tkwebview.internal.server import WebServer

LOGGER = logging.getLogger(__name__)
CONFIG_FILE_NAME = ".config"


def _load_config(path: Path) -> dict[str, object] | None:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        LOGGER.warning("Failed reading config file %s: %s", path, exc)
        return None
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        LOGGER.warning("Invalid config JSON in %s: %s", path, exc)
        return None
    if not isinstance(data, dict):
        LOGGER.warning("Config JSON must be an object: %s", path)
        return None
    return data


def _coerce_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "on"}
    if isinstance(value, (int, float)):
        return value != 0
    return False


@dataclass
class WindowAdapter:
    """Wrapper around a webview window + websocket server."""

    title: str
    width: int
    height: int
    host: str = "127.0.0.1"
    port: int = 0
    scheduler: Scheduler | None = None
    webview_window: webview.Window | None = None
    bridge: Bridge | None = None
    server: WebServer | None = None

    def attach_scheduler(self, scheduler: Scheduler) -> None:
        """Attach a scheduler and share it with the bridge."""
        self.scheduler = scheduler
        if self.bridge:
            self.bridge.scheduler = scheduler

    def update_title(self, title: str) -> None:
        """Store the title and apply it to the webview window when present."""
        self.title = title
        if not self.webview_window:
            return
        set_title = getattr(self.webview_window, "set_title", None)
        if callable(set_title):
            set_title(title)

    def resize(self, width: int, height: int) -> None:
        """Store the new size and apply it to the webview window when present."""
        self.width = width
        self.height = height
        if not self.webview_window:
            return
        resize = getattr(self.webview_window, "resize", None)
        if callable(resize):
            resize(width, height)

    def start(self) -> None:
        """Start the web server and run the webview event loop.

        With ``TKWEBVIEW_SERVER_ONLY`` enabled, no window is opened and the
        call blocks until interrupted while the server keeps running.
        """
        if not self.server:
            self.server = WebServer(host=self.host, port=self.port)
        if not self.bridge:
            self.bridge = Bridge(self.server, self.scheduler)
        self.server.start()
        self.port = self.server.port
        if self._server_only_enabled():
            self._wait_for_shutdown()
            return
        self._create_window()
        webview.start(debug=self._devtools_enabled())

    def destroy(self) -> None:
        """Stop the server and destroy the webview window if present."""
        if self.server:
            self.server.stop()
        if self.webview_window:
            self.webview_window.destroy()

    def _create_window(self) -> webview.Window:
        if self.webview_window:
            return self.webview_window
        url = self.server.url if self.server else f"http://localhost:{self.port}"
        window = webview.create_window(
            self.title,
            url=url,
            width=self.width,
            height=self.height,
        )
        if window is None:
            raise RuntimeError("pywebview failed to create the application window.")
        self.webview_window = window
        return window

    def __post_init__(self) -> None:
        self.server = WebServer(host=self.host, port=self.port)
        self.bridge = Bridge(self.server, self.scheduler)

    @staticmethod
    def _server_only_enabled() -> bool:
        value = os.getenv("TKWEBVIEW_SERVER_ONLY", "").strip().lower()
        return value in {"1", "true", "yes"}

    @staticmethod
    def _devtools_enabled() -> bool:
        config_path = Path.cwd() / CONFIG_FILE_NAME
        if not config_path.is_file():
            return False
        config = _load_config(config_path)
        if config is None:
            return False
        return _coerce_bool(config.get("showDevtoolEnabled", False))

    @staticmethod
    def _wait_for_shutdown() -> None:
        try:
            while True:
                time.sleep(0.25)
        except KeyboardInterrupt:
            return
