"""Dialog request helpers."""

from __future__ import annotations

import threading
import time
from typing import Any

from tkwebview.app import get_default_root
from tkwebview.widgets.base import MasterProvider


def resolve_dialog_master(master: MasterProvider | None) -> MasterProvider:
    """Return the given master or the default root, raising if neither exists."""
    if master is not None:
        return master
    root = get_default_root()
    if root is None:
        raise RuntimeError("Dialogs require a Tk instance to be created.")
    return root


def request_dialog(
    master: MasterProvider,
    dialog_type: str,
    payload: dict[str, Any],
    *,
    timeout: float | None = None,
) -> dict[str, Any]:
    """Show a dialog of the given type and block until a response arrives.

    Returns the response payload, or an empty dict on timeout. Called on the
    scheduler thread, it drains the queue while waiting instead of blocking.
    """
    bridge = master.bridge
    scheduler = bridge.scheduler
    if scheduler is None:
        raise RuntimeError("Dialogs require an active Tk mainloop.")
    dialog_id = bridge.next_id()
    response: dict[str, Any] = {}
    completed = threading.Event()

    def _handler(reply: dict[str, Any]) -> None:
        response.update(reply)
        completed.set()

    bridge.register_callback(dialog_id, "dialog-response", _handler)
    bridge.send_command(
        {
            "type": "dialog",
            "id": dialog_id,
            "dialog": dialog_type,
            "payload": payload,
        },
        record=False,
    )

    scheduler_thread = getattr(scheduler, "_thread", None)
    if threading.current_thread() == scheduler_thread:
        start = time.monotonic()
        while not completed.is_set():
            scheduler.drain()
            if timeout is not None and (time.monotonic() - start) > timeout:
                break
            time.sleep(0.01)
    else:
        completed.wait(timeout=timeout)

    bridge.unregister_callback(dialog_id, "dialog-response")
    return response
