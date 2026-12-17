"""Messagebox dialogs rendered in the webview."""

from __future__ import annotations

from typing import Any

from tkwebview.internal.dialogs import request_dialog, resolve_dialog_master
from tkwebview.widgets.base import MasterProvider


def _resolve_parent(options: dict[str, Any]) -> MasterProvider | None:
    return options.get("parent") or options.get("master")


def _messagebox(
    *,
    title: str,
    message: str,
    buttons: list[dict[str, str]],
    icon: str | None = None,
    default: str | None = None,
    cancel: str | None = None,
    parent: MasterProvider | None = None,
) -> str | None:
    master = resolve_dialog_master(parent)
    payload = {
        "title": title,
        "message": message,
        "icon": icon,
        "buttons": buttons,
        "default": default,
        "cancel": cancel,
    }
    response = request_dialog(master, "messagebox", payload)
    return response.get("response")


def showinfo(
    title: str | None = None, message: str | None = None, **options: Any
) -> str:
    """Show an info dialog with an OK button and return ``"ok"``."""
    result = _messagebox(
        title=title or "Info",
        message=message or "",
        icon="info",
        buttons=[{"id": "ok", "label": "OK"}],
        default="ok",
        cancel="ok",
        parent=_resolve_parent(options),
    )
    return result or "ok"


def showwarning(
    title: str | None = None, message: str | None = None, **options: Any
) -> str:
    """Show a warning dialog with an OK button and return ``"ok"``."""
    result = _messagebox(
        title=title or "Warning",
        message=message or "",
        icon="warning",
        buttons=[{"id": "ok", "label": "OK"}],
        default="ok",
        cancel="ok",
        parent=_resolve_parent(options),
    )
    return result or "ok"


def showerror(
    title: str | None = None, message: str | None = None, **options: Any
) -> str:
    """Show an error dialog with an OK button and return ``"ok"``."""
    result = _messagebox(
        title=title or "Error",
        message=message or "",
        icon="error",
        buttons=[{"id": "ok", "label": "OK"}],
        default="ok",
        cancel="ok",
        parent=_resolve_parent(options),
    )
    return result or "ok"


def askyesno(
    title: str | None = None, message: str | None = None, **options: Any
) -> bool:
    """Ask a yes/no question, returning True for yes and False otherwise."""
    result = _messagebox(
        title=title or "Question",
        message=message or "",
        icon="question",
        buttons=[{"id": "yes", "label": "Yes"}, {"id": "no", "label": "No"}],
        default=str(options.get("default") or "yes"),
        cancel="no",
        parent=_resolve_parent(options),
    )
    return result == "yes"


def askyesnocancel(
    title: str | None = None, message: str | None = None, **options: Any
) -> bool | None:
    """Ask yes/no/cancel, returning True, False, or None when cancelled."""
    result = _messagebox(
        title=title or "Question",
        message=message or "",
        icon="question",
        buttons=[
            {"id": "yes", "label": "Yes"},
            {"id": "no", "label": "No"},
            {"id": "cancel", "label": "Cancel"},
        ],
        default=str(options.get("default") or "yes"),
        cancel="cancel",
        parent=_resolve_parent(options),
    )
    if result == "yes":
        return True
    if result == "no":
        return False
    return None


def askokcancel(
    title: str | None = None, message: str | None = None, **options: Any
) -> bool:
    """Ask OK/cancel, returning True only when the user picks OK."""
    result = _messagebox(
        title=title or "Confirm",
        message=message or "",
        icon="question",
        buttons=[{"id": "ok", "label": "OK"}, {"id": "cancel", "label": "Cancel"}],
        default=str(options.get("default") or "ok"),
        cancel="cancel",
        parent=_resolve_parent(options),
    )
    return result == "ok"


def askretrycancel(
    title: str | None = None, message: str | None = None, **options: Any
) -> bool:
    """Ask retry/cancel, returning True only when the user picks Retry."""
    result = _messagebox(
        title=title or "Retry",
        message=message or "",
        icon="warning",
        buttons=[
            {"id": "retry", "label": "Retry"},
            {"id": "cancel", "label": "Cancel"},
        ],
        default=str(options.get("default") or "retry"),
        cancel="cancel",
        parent=_resolve_parent(options),
    )
    return result == "retry"


def askquestion(
    title: str | None = None, message: str | None = None, **options: Any
) -> str:
    """Ask a yes/no question, returning ``"yes"`` or ``"no"`` (dismissal is "no")."""
    result = _messagebox(
        title=title or "Question",
        message=message or "",
        icon="question",
        buttons=[{"id": "yes", "label": "Yes"}, {"id": "no", "label": "No"}],
        default=str(options.get("default") or "yes"),
        cancel="no",
        parent=_resolve_parent(options),
    )
    return result or "no"
