"""FastAPI server hosting the TkWebview UI."""

from __future__ import annotations

import asyncio
import inspect
import json
import logging
import socket
import threading
from collections.abc import Awaitable
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

import uvicorn
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from tkwebview.internal.assets import (
    ASSET_DIR,
    CUSTOM_CSS_ROUTE,
    build_html_shell,
    resolve_custom_css_file,
)

LOGGER = logging.getLogger(__name__)

MessageHandler = Callable[[dict[str, Any]], Optional[Awaitable[None]]]
ConnectHandler = Callable[[WebSocket], Optional[Awaitable[None]]]


@dataclass
class WebServer:
    """Host the UI HTML and websocket bridge."""

    host: str = "127.0.0.1"
    port: int = 0
    app: FastAPI = field(init=False)
    _server: uvicorn.Server | None = None
    _thread: threading.Thread | None = None
    _loop: asyncio.AbstractEventLoop | None = None
    _connections: set[WebSocket] = field(default_factory=set)
    _on_message: MessageHandler | None = None
    _on_connect: ConnectHandler | None = None
    _on_disconnect: ConnectHandler | None = None
    _started: threading.Event = field(default_factory=threading.Event)

    def __post_init__(self) -> None:
        self.app = FastAPI()
        self._configure_routes()

    @property
    def url(self) -> str:
        """Return the local base URL of the server."""
        return f"http://localhost:{self.port}"

    def set_handlers(
        self,
        *,
        on_connect: ConnectHandler | None = None,
        on_disconnect: ConnectHandler | None = None,
        on_message: MessageHandler | None = None,
    ) -> None:
        """Install optional connect, disconnect, and message handlers."""
        self._on_connect = on_connect
        self._on_disconnect = on_disconnect
        self._on_message = on_message

    def start(self) -> None:
        """Start the uvicorn server on a daemon thread and wait until it is up.

        Falls back to a free port when the configured port is unavailable.
        """
        if self._thread and self._thread.is_alive():
            return
        self.port = self._select_port()
        LOGGER.warning("TkWebview server running at %s", self.url)
        config = uvicorn.Config(
            self.app,
            host=self.host,
            port=self.port,
            log_level="warning",
        )
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self._started.wait(timeout=2)

    def _select_port(self) -> int:
        if self._is_port_available(self.port):
            return self.port
        return self._find_free_port()

    def _is_port_available(self, port: int) -> bool:
        if port <= 0:
            return False
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((self.host, port))
            except OSError:
                return False
            return True

    def _find_free_port(self) -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind((self.host, 0))
            return int(sock.getsockname()[1])

    def stop(self) -> None:
        """Signal the server to shut down and join its thread."""
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None:
            self._thread.join(timeout=2)

    def send(self, message: dict[str, Any]) -> None:
        """Broadcast a JSON message to every connected websocket."""
        if not self._loop:
            return
        asyncio.run_coroutine_threadsafe(self._broadcast(message), self._loop)

    def send_bytes(self, payload: bytes) -> None:
        """Broadcast a binary frame to every connected websocket."""
        if not self._loop:
            return
        asyncio.run_coroutine_threadsafe(self._broadcast_bytes(payload), self._loop)

    async def send_to(self, socket: WebSocket, message: dict[str, Any]) -> None:
        """Send a JSON message to a single websocket."""
        await socket.send_text(json.dumps(message))

    async def send_bytes_to(self, socket: WebSocket, payload: bytes) -> None:
        """Send a binary frame to a single websocket."""
        await socket.send_bytes(payload)

    def _run(self) -> None:
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._started.set()
        if self._server is not None:
            self._loop.run_until_complete(self._server.serve())

    def _configure_routes(self) -> None:
        self.app.mount(
            "/assets",
            StaticFiles(directory=str(ASSET_DIR)),
            name="assets",
        )

        @self.app.get("/")
        async def index() -> HTMLResponse:
            return HTMLResponse(build_html_shell())

        @self.app.get(f"{CUSTOM_CSS_ROUTE}/{{css_name}}")
        async def custom_css(css_name: str) -> FileResponse:
            path = resolve_custom_css_file(css_name)
            if not path:
                raise HTTPException(status_code=404, detail="Custom CSS not found.")
            return FileResponse(path, media_type="text/css")

        @self.app.websocket("/ws")
        async def websocket_endpoint(socket: WebSocket) -> None:
            await socket.accept()
            self._connections.add(socket)
            await self._dispatch_connect(socket)
            try:
                while True:
                    data = await socket.receive_text()
                    message = self._safe_parse_json(data)
                    if message is not None:
                        await self._dispatch_message(message)
            except WebSocketDisconnect:
                LOGGER.info("Websocket disconnected")
            finally:
                self._connections.discard(socket)
                await self._dispatch_disconnect(socket)

    async def _dispatch_connect(self, socket: WebSocket) -> None:
        if not self._on_connect:
            return
        result = self._on_connect(socket)
        if inspect.isawaitable(result):
            await result

    async def _dispatch_disconnect(self, socket: WebSocket) -> None:
        if not self._on_disconnect:
            return
        result = self._on_disconnect(socket)
        if inspect.isawaitable(result):
            await result

    async def _dispatch_message(self, message: dict[str, Any]) -> None:
        if not self._on_message:
            return
        result = self._on_message(message)
        if inspect.isawaitable(result):
            await result

    async def _broadcast(self, message: dict[str, Any]) -> None:
        if not self._connections:
            return
        data = json.dumps(message)
        stale: list[WebSocket] = []
        for connection in list(self._connections):
            try:
                await connection.send_text(data)
            except Exception:
                LOGGER.exception("Failed sending websocket message")
                stale.append(connection)
        for connection in stale:
            self._connections.discard(connection)

    async def _broadcast_bytes(self, payload: bytes) -> None:
        if not self._connections:
            return
        stale: list[WebSocket] = []
        for connection in list(self._connections):
            try:
                await connection.send_bytes(payload)
            except Exception:
                LOGGER.exception("Failed sending websocket bytes")
                stale.append(connection)
        for connection in stale:
            self._connections.discard(connection)

    def _safe_parse_json(self, data: str) -> dict[str, Any] | None:
        try:
            parsed = json.loads(data)
        except json.JSONDecodeError:
            LOGGER.warning("Invalid websocket payload: %s", data)
            return None
        if not isinstance(parsed, dict):
            LOGGER.warning("Unexpected websocket payload type: %s", parsed)
            return None
        return parsed
