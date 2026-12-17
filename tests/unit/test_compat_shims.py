"""Unit tests for Tk compatibility shims."""

from __future__ import annotations

import tkwebview as tk
from tkwebview.internal.bridge import Bridge
from tkwebview.internal.scheduler import Scheduler
from tkwebview.internal.server import WebServer
from tkwebview.widgets.base import Widget


class _DummyServer(WebServer):
    def set_handlers(self, **_kwargs: object) -> None:
        return

    def send(self, _message: dict[str, object], *, record: bool = True) -> None:
        return

    def send_bytes(self, _payload: bytes) -> None:
        return


def test_scrolledtext_basic() -> None:
    from tkwebview import scrolledtext

    app = tk.Tk()
    widget = scrolledtext.ScrolledText(app, width=12, height=3)
    widget.insert("1.0", "Hello")
    assert "Hello" in widget.get("1.0", "end")
    app.destroy()


def test_core_type_shims() -> None:
    assert hasattr(tk, "Misc")
    assert hasattr(tk, "Widget")
    assert hasattr(tk, "TclError")
    assert hasattr(tk, "Event")
    assert issubclass(tk.Widget, tk.Misc)


def test_event_wrapper() -> None:
    event = tk.Event({"x": 12, "y": 34, "button": 0, "key": "a"}, widget="root")
    assert event.x == 12
    assert event.y == 34
    assert event.num == 1
    assert event.keysym == "a"
    assert event.widget == "root"
    assert event["x"] == 12
    assert event.get("x") == 12


def test_bind_event_callback_receives_event() -> None:
    bridge = Bridge(server=_DummyServer(), scheduler=Scheduler())
    widget = Widget(bridge=bridge, widget_type="frame")
    received: list[object] = []

    def handler(event: object) -> None:
        received.append(event)

    widget.bind("<Button-1>", handler)
    bridge.emit_event(widget.widget_id, "<Button-1>", {"x": 10, "y": 20})
    scheduler = bridge.scheduler
    assert scheduler is not None
    scheduler.drain()

    assert len(received) == 1
    event = received[0]
    assert isinstance(event, tk.Event)
    assert event.x == 10
    assert event.y == 20
    assert event.widget is widget


def test_winfo_helpers_and_registry() -> None:
    app = tk.Tk()
    frame = tk.Frame(app)
    label = tk.Label(frame, text="Hi")
    label.pack()

    assert label.winfo_manager() == "pack"
    assert label.winfo_exists() == 1
    assert label in frame.winfo_children()
    assert frame in app.winfo_children()

    geometry = label.winfo_geometry()
    assert "x" in geometry and "+" in geometry

    label.destroy()
    assert label.winfo_exists() == 0
    app.destroy()


def test_root_methods() -> None:
    app = tk.Tk()
    token = app.bind("<Button-1>", lambda _: None)
    assert isinstance(token, str)
    app.wm_protocol("WM_DELETE_WINDOW", lambda: None)
    app.iconphoto(True, tk.PhotoImage(width=1, height=1))
    app.withdraw()
    app.deiconify()
    app.destroy()


def test_variable_trace_callbacks() -> None:
    var = tk.StringVar(value="start", name="demo_var")
    seen: list[tuple[str, str, str]] = []
    no_args_calls: list[str] = []

    def trace_callback(name: str, index: str, mode: str) -> None:
        seen.append((name, index, mode))

    def trace_no_args() -> None:
        no_args_calls.append("ok")

    token_add = var.trace_add("write", trace_callback)
    token_trace = var.trace("w", trace_no_args)
    var.set("next")

    assert token_add
    assert token_trace
    assert ("demo_var", "", "w") in seen
    assert no_args_calls == ["ok"]
