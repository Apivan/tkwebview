"""Color chooser dialog rendered in the webview."""

from __future__ import annotations

from typing import Any

from tkwebview.internal.dialogs import request_dialog, resolve_dialog_master
from tkwebview.widgets.base import MasterProvider


def _resolve_parent(options: dict[str, Any]) -> MasterProvider | None:
    return options.get("parent") or options.get("master")


def _normalize_color(value: object | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        if text:
            return text
        return None
    if isinstance(value, (list, tuple)) and len(value) >= 3:
        try:
            r = int(float(value[0]))
            g = int(float(value[1]))
            b = int(float(value[2]))
        except (TypeError, ValueError):
            return None
        r = max(0, min(r, 255))
        g = max(0, min(g, 255))
        b = max(0, min(b, 255))
        return f"#{r:02x}{g:02x}{b:02x}"
    return None


def askcolor(
    color: object | None = None,
    **options: Any,
) -> tuple[tuple[int, int, int] | None, str | None]:
    """Open a color chooser dialog and return ``(rgb, hex)``.

    ``color`` may be a hex string or an ``(r, g, b)`` sequence; both results
    are None when the dialog is cancelled or the response is unusable.
    """
    title = options.get("title") or "Choose Color"
    initial = _normalize_color(color)
    payload = {
        "title": title,
        "color": initial,
    }
    parent = resolve_dialog_master(_resolve_parent(options))
    response = request_dialog(parent, "colorchooser", payload)
    rgb = response.get("rgb")
    hex_value = response.get("hex")
    if not isinstance(rgb, (list, tuple)) or hex_value is None:
        return None, None
    try:
        r, g, b = (int(rgb[0]), int(rgb[1]), int(rgb[2]))
    except (TypeError, ValueError, IndexError):
        return None, None
    return (r, g, b), str(hex_value)
