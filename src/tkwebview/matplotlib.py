"""Matplotlib integration for TkWebview."""

from __future__ import annotations

import logging
import math
import struct
from pathlib import Path
from typing import Any, cast

from matplotlib import backend_tools
from matplotlib.backend_bases import KeyEvent, MouseEvent, NavigationToolbar2
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from tkwebview.variables import StringVar
from tkwebview.widgets.base import MasterProvider
from tkwebview.widgets.button import Button
from tkwebview.widgets.container import Frame
from tkwebview.widgets.label import Label
from tkwebview.widgets.matplotlib import MatplotlibCanvas

LOGGER = logging.getLogger(__name__)

_FRAME_MAGIC = b"TKWV"
_FRAME_VERSION = 1
_FRAME_TYPE_RGBA = 1
_CURSOR_MAP = {
    backend_tools.Cursors.POINTER: "default",
    backend_tools.Cursors.HAND: "grab",
    backend_tools.Cursors.SELECT_REGION: "crosshair",
    backend_tools.Cursors.MOVE: "move",
    backend_tools.Cursors.WAIT: "wait",
    backend_tools.Cursors.RESIZE_HORIZONTAL: "ew-resize",
    backend_tools.Cursors.RESIZE_VERTICAL: "ns-resize",
}
_SPECIAL_KEY_MAP = {
    "Alt": "alt",
    "AltGraph": "alt",
    "CapsLock": "caps_lock",
    "Control": "control",
    "Meta": "super",
    "NumLock": "num_lock",
    "ScrollLock": "scroll_lock",
    "Shift": "shift",
    "Super": "super",
    "Enter": "enter",
    "Tab": "tab",
    "ArrowDown": "down",
    "ArrowLeft": "left",
    "ArrowRight": "right",
    "ArrowUp": "up",
    "End": "end",
    "Home": "home",
    "PageDown": "pagedown",
    "PageUp": "pageup",
    "Backspace": "backspace",
    "Delete": "delete",
    "Insert": "insert",
    "Escape": "escape",
    "Pause": "pause",
    "Select": "select",
    "Dead": "dead",
    "F1": "f1",
    "F2": "f2",
    "F3": "f3",
    "F4": "f4",
    "F5": "f5",
    "F6": "f6",
    "F7": "f7",
    "F8": "f8",
    "F9": "f9",
    "F10": "f10",
    "F11": "f11",
    "F12": "f12",
    "Space": " ",
    "Spacebar": " ",
}
_MODIFIER_BASE_KEYS = {"control", "shift", "alt", "super"}
_MODIFIER_ORDER = ("ctrl", "alt", "super", "shift")

__all__ = ["FigureCanvasTkAgg", "NavigationToolbar2Tk"]


def _encode_frame(widget_id: str, width: int, height: int, rgba: memoryview) -> bytes:
    id_bytes = widget_id.encode("utf-8")
    header = struct.pack(
        ">4sBBHII",
        _FRAME_MAGIC,
        _FRAME_VERSION,
        _FRAME_TYPE_RGBA,
        len(id_bytes),
        width,
        height,
    )
    rgba_bytes = rgba.cast("B")
    payload = bytearray(len(header) + len(id_bytes) + rgba_bytes.nbytes)
    payload[: len(header)] = header
    payload[len(header) : len(header) + len(id_bytes)] = id_bytes
    payload[len(header) + len(id_bytes) :] = rgba_bytes
    return bytes(payload)


class FigureCanvasTkAgg(FigureCanvasAgg):
    """Agg-backed canvas streaming frames to TkWebview."""

    def __init__(
        self,
        figure: Figure,
        master: MasterProvider,
        *,
        sync_css_size: bool = False,
        redraw_on_resize: bool = True,
    ) -> None:
        super().__init__(figure)
        self._sync_css_size = bool(sync_css_size)
        self._redraw_on_resize = bool(redraw_on_resize)
        self._resize_draw_token: str | None = None
        self._pending_resize_size: tuple[int, int] | None = None
        self._last_resize_size: tuple[int, int] | None = None
        width, height = self.get_width_height()
        widget_width = width if self._sync_css_size else None
        widget_height = height if self._sync_css_size else None
        self._widget = MatplotlibCanvas(
            master, width=widget_width, height=widget_height
        )
        if not self._sync_css_size:
            self._update_internal_widget_size(width, height)
        self._size = (width, height)
        self._idle_draw_token: str | None = None
        self._cursor: str | None = None
        self._last_mouse_position: tuple[int, int] | None = None
        self._bind_events()
        self._bind_container_size()

    def get_tk_widget(self) -> MatplotlibCanvas:
        """Return the underlying canvas widget for embedding and layout."""
        return self._widget

    def draw(self) -> None:
        """Render the figure and stream the frame to the browser."""
        super().draw()
        self._send_frame()

    def drawWithResolution(
        self,
        *,
        scale: float | None = None,
        width: int | None = None,
        height: int | None = None,
    ) -> None:
        """Render at a higher resolution, then downscale to the widget size.

        Accepts a scale factor or explicit target pixel dimensions; falls back
        to a plain :meth:`draw` when the target resolution is not usable.
        """
        resolution_scale = self._resolve_resolution_scale(
            scale=scale,
            width=width,
            height=height,
        )
        if resolution_scale is None or math.isclose(resolution_scale, 1.0):
            self.draw()
            return
        original_dpi = float(self.figure.dpi)
        target_dpi = original_dpi * resolution_scale
        if not math.isfinite(target_dpi) or target_dpi <= 0:
            self.draw()
            return
        try:
            self.figure.set_dpi(target_dpi)
            super().draw()
            self._send_frame(update_widget_size=False)
        finally:
            self.figure.set_dpi(original_dpi)

    def draw_idle(self) -> None:
        """Schedule a redraw on the scheduler thread, or draw immediately."""
        scheduler = self._widget.bridge.scheduler
        if scheduler is None:
            self.draw()
            return
        if self._idle_draw_token is not None:
            return
        self._idle_draw_token = scheduler.after(16, self._flush_idle_draw)

    def _flush_idle_draw(self) -> None:
        self._idle_draw_token = None
        self.draw()

    def _send_frame(self, *, update_widget_size: bool = True) -> None:
        width, height = self.get_width_height()
        if update_widget_size and (width, height) != self._size:
            self._size = (width, height)
            if self._sync_css_size:
                self._widget.configure(width=width, height=height)
            else:
                self._update_internal_widget_size(width, height)
        rgba = self.buffer_rgba()
        payload = _encode_frame(self._widget.widget_id, width, height, rgba)
        self._widget.bridge.send_binary(self._widget.widget_id, payload)

    def _update_internal_widget_size(self, width: int, height: int) -> None:
        self._widget._update_config({"width": width, "height": height})
        self._widget._update_winfo_from_values(width=width, height=height)

    def _resolve_resolution_scale(
        self,
        *,
        scale: float | None = None,
        width: int | None = None,
        height: int | None = None,
    ) -> float | None:
        if scale is not None:
            try:
                scale_value = float(scale)
            except (TypeError, ValueError):
                return None
            if not math.isfinite(scale_value) or scale_value <= 0:
                return None
            return scale_value
        if width is None and height is None:
            return None
        base_width, base_height = self.get_width_height()
        if base_width <= 0 or base_height <= 0:
            return None
        scale_x: float | None = None
        scale_y: float | None = None
        if width is not None:
            try:
                scale_x = float(width) / float(base_width)
            except (TypeError, ValueError, ZeroDivisionError):
                return None
        if height is not None:
            try:
                scale_y = float(height) / float(base_height)
            except (TypeError, ValueError, ZeroDivisionError):
                return None
        if scale_x is None and scale_y is None:
            return None
        if scale_x is None or scale_y is None:
            candidate = scale_y if scale_x is None else scale_x
            if candidate is None or not math.isfinite(candidate) or candidate <= 0:
                return None
            return candidate
        if not math.isfinite(scale_x) or not math.isfinite(scale_y):
            return None
        if scale_x <= 0 or scale_y <= 0:
            return None
        if math.isclose(scale_x, scale_y, rel_tol=0.02):
            return (scale_x + scale_y) / 2.0
        return min(scale_x, scale_y)

    def set_cursor(self, cursor: backend_tools.Cursors) -> None:
        """Apply the CSS cursor matching a Matplotlib cursor enum."""
        css_cursor = _CURSOR_MAP.get(cursor, "default")
        if css_cursor == self._cursor:
            return
        self._cursor = css_cursor
        self._widget.configure(cursor=css_cursor)

    def _bind_events(self) -> None:
        self._widget.bind("mousedown", self._handle_mouse_down)
        self._widget.bind("mouseup", self._handle_mouse_up)
        self._widget.bind("mousemove", self._handle_mouse_move)
        self._widget.bind("wheel", self._handle_mouse_wheel)
        self._widget.bind("keydown", self._handle_key_down)
        self._widget.bind("keyup", self._handle_key_up)

    def _bind_container_size(self) -> None:
        self._widget.bridge.register_callback(
            self._widget.widget_id,
            "matplotlib-container-size",
            self._handle_container_size,
            internal=True,
            add=True,
        )

    def _handle_container_size(self, payload: dict[str, Any]) -> None:
        width = payload.get("width")
        height = payload.get("height")
        width_value = self._coerce_size_value(width)
        height_value = self._coerce_size_value(height)
        if width_value is None or height_value is None:
            return
        if not self._redraw_on_resize:
            return
        width_px = int(round(width_value))
        height_px = int(round(height_value))
        if width_px <= 0 or height_px <= 0:
            return
        target = (width_px, height_px)
        if self._last_resize_size == target:
            return
        self._pending_resize_size = target
        self._schedule_resize_draw()

    @staticmethod
    def _coerce_size_value(value: Any) -> float | None:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(number) or number <= 0:
            return None
        return number

    def _schedule_resize_draw(self) -> None:
        if self._pending_resize_size is None:
            return
        if self._resize_draw_token is not None:
            try:
                self._widget.after_cancel(self._resize_draw_token)
            except Exception:
                pass
        self._resize_draw_token = self._widget.after(16, self._flush_resize_draw)

    def _flush_resize_draw(self) -> None:
        self._resize_draw_token = None
        pending = self._pending_resize_size
        if pending is None:
            return
        self._pending_resize_size = None
        self._last_resize_size = pending
        self._resize_figure_to_pixels(pending[0], pending[1])
        self.draw()

    def _resize_figure_to_pixels(self, width: int, height: int) -> None:
        dpi = float(self.figure.dpi)
        if not math.isfinite(dpi) or dpi <= 0:
            return
        width_in = width / dpi
        height_in = height / dpi
        current = self.figure.get_size_inches()
        if (
            len(current) >= 2
            and math.isclose(current[0], width_in, rel_tol=1e-4, abs_tol=1e-2)
            and math.isclose(current[1], height_in, rel_tol=1e-4, abs_tol=1e-2)
        ):
            return
        self.figure.set_size_inches(width_in, height_in, forward=False)

    def _handle_mouse_down(self, payload: dict[str, Any]) -> None:
        self._dispatch_button_event(payload, pressed=True)

    def _handle_mouse_up(self, payload: dict[str, Any]) -> None:
        self._dispatch_button_event(payload, pressed=False)

    def _handle_mouse_move(self, payload: dict[str, Any]) -> None:
        coords = self._extract_coords(payload)
        if coords is None:
            return
        x, y = coords
        self._emit_mouse_event("motion_notify_event", x, y, payload)

    def _handle_mouse_wheel(self, payload: dict[str, Any]) -> None:
        coords = self._extract_coords(payload)
        if coords is None:
            return
        try:
            delta = float(payload.get("delta_y", 0.0))
        except (TypeError, ValueError):
            return
        if delta == 0:
            return
        step = -1 if delta > 0 else 1
        x, y = coords
        self._emit_mouse_event("scroll_event", x, y, payload, step=step)

    def _handle_key_down(self, payload: dict[str, Any]) -> None:
        if payload.get("repeat"):
            return
        self._emit_key_event("key_press_event", payload)

    def _handle_key_up(self, payload: dict[str, Any]) -> None:
        self._emit_key_event("key_release_event", payload)

    def _dispatch_button_event(self, payload: dict[str, Any], *, pressed: bool) -> None:
        coords = self._extract_coords(payload)
        button = _resolve_button(payload.get("button"))
        if coords is None or button is None:
            return
        x, y = coords
        if pressed:
            detail = payload.get("detail", 1)
            dblclick = False
            try:
                dblclick = int(detail) > 1
            except (TypeError, ValueError):
                dblclick = False
            self._emit_mouse_event(
                "button_press_event",
                x,
                y,
                payload,
                button=button,
                dblclick=dblclick,
            )
        else:
            self._emit_mouse_event(
                "button_release_event",
                x,
                y,
                payload,
                button=button,
            )

    def _extract_coords(self, payload: dict[str, Any]) -> tuple[float, float] | None:
        try:
            x = float(payload.get("x", 0.0))
            y = float(payload.get("y", 0.0))
        except (TypeError, ValueError):
            return None
        _, height = self.get_width_height()
        return x, float(height) - y

    def _emit_mouse_event(
        self,
        name: str,
        x: float,
        y: float,
        payload: dict[str, Any],
        *,
        button: int | None = None,
        step: int = 0,
        dblclick: bool = False,
    ) -> None:
        # Matplotlib coerces pixel coordinates to int internally.
        x_int, y_int = int(x), int(y)
        self._last_mouse_position = (x_int, y_int)
        try:
            event = MouseEvent(
                name,
                self,
                x_int,
                y_int,
                button=cast(Any, button),
                step=step,
                dblclick=dblclick,
                guiEvent=payload,
            )
        except Exception:
            LOGGER.exception("Failed building Matplotlib mouse event")
            return
        buttons = payload.get("buttons")
        if buttons is not None and hasattr(event, "buttons"):
            try:
                event.buttons = int(buttons)
            except (TypeError, ValueError):
                pass
        self.callbacks.process(name, event)

    def _emit_key_event(self, name: str, payload: dict[str, Any]) -> None:
        key = _resolve_key_payload(payload)
        if key is None:
            return
        coords = self._last_mouse_position
        x = coords[0] if coords else None
        y = coords[1] if coords else None
        try:
            # Matplotlib accepts None coordinates at runtime despite its
            # inferred `int` signature.
            event = KeyEvent(
                name,
                self,
                key,
                x=cast(Any, x),
                y=cast(Any, y),
                guiEvent=payload,
            )
        except Exception:
            LOGGER.exception("Failed building Matplotlib key event")
            return
        self.callbacks.process(name, event)


def _resolve_button(button: Any) -> int | None:
    mapping = {0: 1, 1: 2, 2: 3}
    try:
        return mapping.get(int(button))
    except (TypeError, ValueError):
        return None


def _resolve_key_payload(payload: dict[str, Any]) -> str | None:
    base_key = _normalize_key_value(payload.get("key"), payload.get("code"))
    if base_key is None:
        return None
    ctrl = bool(payload.get("ctrl"))
    alt = bool(payload.get("alt"))
    meta = bool(payload.get("meta"))
    shift = bool(payload.get("shift"))
    modifiers: list[str] = []
    if base_key in _MODIFIER_BASE_KEYS:
        if ctrl and base_key != "control":
            modifiers.append("ctrl")
        if alt and base_key != "alt":
            modifiers.append("alt")
        if meta and base_key != "super":
            modifiers.append("super")
        if shift and base_key != "shift":
            modifiers.append("shift")
    else:
        if ctrl:
            modifiers.append("ctrl")
        if alt:
            modifiers.append("alt")
        if meta:
            modifiers.append("super")
        if shift and len(base_key) != 1:
            modifiers.append("shift")
    if modifiers:
        ordered = [name for name in _MODIFIER_ORDER if name in modifiers]
        ordered.extend(name for name in modifiers if name not in ordered)
        return "+".join([*ordered, base_key])
    return base_key


def _normalize_key_value(key: object, code: object) -> str | None:
    key_text = _coerce_key_text(key)
    if not key_text:
        return None
    mapped = _SPECIAL_KEY_MAP.get(key_text)
    if mapped is not None:
        return mapped
    if key_text == " ":
        return " "
    if key_text == "Unidentified":
        code_text = _coerce_key_text(code)
        return _fallback_from_code(code_text)
    return key_text


def _coerce_key_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value)
    return text or None


def _fallback_from_code(code: str | None) -> str | None:
    if not code:
        return None
    if code.startswith("Key") and len(code) == 4:
        return code[-1].lower()
    if code.startswith("Digit") and len(code) == 6:
        return code[-1]
    if code.startswith("Numpad") and len(code) == 7:
        return code[-1]
    if code == "Space":
        return " "
    return None


class NavigationToolbar2Tk(NavigationToolbar2):
    """Simple Matplotlib toolbar rendered with TkWebview widgets."""

    def __init__(
        self,
        canvas: FigureCanvasTkAgg,
        window: MasterProvider,
        *,
        pack_toolbar: bool = True,
    ) -> None:
        self.canvas: FigureCanvasTkAgg = canvas
        self.window = window
        self._frame = Frame(window)
        self.message = StringVar(value="")
        self._message = Label(self._frame, textvariable=self.message)
        super().__init__(canvas)
        self._init_toolbar()
        if pack_toolbar:
            self._frame.pack(side="top", fill="x")

    def _init_toolbar(self) -> None:
        if getattr(self, "_toolbar_ready", False):
            return
        for text, _tooltip, _icon, callback_name in self.toolitems:
            if not text or not callback_name:
                continue
            callback = getattr(self, callback_name, None)
            if not callable(callback):
                continue
            button = Button(self._frame, text=text, command=callback)
            button.pack(side="left", padx=4, pady=4)
        self._message.pack(side="right", padx=8)
        self._toolbar_ready = True

    def set_message(self, s: str) -> None:
        """Update the toolbar status message."""
        if hasattr(self, "message"):
            try:
                self.message.set(s)
                return
            except Exception:
                pass
        self._message.configure(text=s)

    def set_cursor(self, cursor: int) -> None:
        """Ignore Matplotlib cursor requests; the browser owns the pointer."""
        return None

    def draw_rubberband(
        self, event: object, x0: float, y0: float, x1: float, y1: float
    ) -> None:
        """Overlay a selection rectangle on the plotted frame."""
        self.canvas.get_tk_widget().configure(
            rubberband={
                "x0": float(x0),
                "y0": float(y0),
                "x1": float(x1),
                "y1": float(y1),
            },
        )

    def remove_rubberband(self) -> None:
        """Remove the selection rectangle overlay."""
        self.canvas.get_tk_widget().configure(rubberband=None)

    def save_figure(self, *args: Any, **kwargs: Any) -> None:
        """Save the current figure to ``tkwebview-figure.png`` in the cwd."""
        target = Path.cwd() / "tkwebview-figure.png"
        try:
            self.canvas.figure.savefig(target)
            LOGGER.info("Saved figure to %s", target)
        except Exception:
            LOGGER.exception("Failed to save Matplotlib figure")

    def pack(self, *args: Any, **kwargs: Any) -> None:
        """Position the toolbar with :meth:`pack`."""
        self._frame.pack(*args, **kwargs)

    def grid(self, *args: Any, **kwargs: Any) -> None:
        """Position the toolbar with :meth:`grid`."""
        self._frame.grid(*args, **kwargs)

    def place(self, *args: Any, **kwargs: Any) -> None:
        """Position the toolbar with :meth:`place`."""
        self._frame.place(*args, **kwargs)
