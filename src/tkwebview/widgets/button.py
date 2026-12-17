"""Button widget."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable

from tkwebview.image import PhotoImage
from tkwebview.internal.bridge import BridgeLike
from tkwebview.widgets.base import MasterProvider, Widget
from tkwebview.widgets.label import _parse_font

if TYPE_CHECKING:
    from tkwebview.internal.scheduler import Scheduler

LOGGER = logging.getLogger(__name__)


class _NoOpBridge(BridgeLike):
    """Inert bridge for widgets created without a master."""

    _id_counter = 0

    def __init__(self) -> None:
        self.scheduler: Scheduler | None = None

    def next_id(self) -> str:
        type(self)._id_counter += 1
        return f"noop-{self._id_counter}"

    def send_command(self, *args: object, **kwargs: object) -> None:
        _ = args, kwargs

    def register_callback(self, *args: object, **kwargs: object) -> str:
        _ = args, kwargs
        return f"noop-cb-{self.next_id()}"

    def unregister_callback(self, *args: object, **kwargs: object) -> None:
        _ = args, kwargs

    def emit_event(self, *args: object, **kwargs: object) -> None:
        _ = args, kwargs

    def send_binary(self, *args: object, **kwargs: object) -> None:
        _ = args, kwargs


@dataclass
class Button(Widget):
    """Button widget with command callback."""

    command: Callable[[], None] | None = None

    _command_bound: bool = False

    def __init__(
        self,
        master: MasterProvider | None = None,
        text: str = "",
        command: Callable[[], None] | None = None,
        style: str | None = None,
        image: PhotoImage | str | None = None,
        compound: str | None = None,
        *,
        width: int | None = None,
        height: int | None = None,
        padding: int | tuple[int, int] | tuple[int, int, int, int] | None = None,
        state: str | None = None,
        justify: str | None = None,
        font: object | None = None,
        relief: str | None = None,
        borderwidth: int | None = None,
        cursor: str | None = None,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        resolved_master = master
        if resolved_master is None:
            LOGGER.warning(
                "Button created without a master; widget is a no-op. Pass a Tk "
                "master to create a real widget."
            )
            self.bridge = _NoOpBridge()
            self.parent_id = None
        else:
            self.bridge = resolved_master.bridge
            self.parent_id = resolved_master.widget_id
        self.widget_type = "button"
        self.command = command
        self._command_bound = False
        self.object_name = name
        super().__post_init__()
        props: dict[str, object] = {"text": text}
        if style is not None:
            props["style"] = style
        if image is not None:
            props["image"] = image
        if compound is not None:
            props["compound"] = compound
        if width is not None:
            props["width"] = width
        if height is not None:
            props["height"] = height
        if padding is not None:
            props["padding"] = padding
        if justify is not None:
            props["justify"] = justify
        if font is not None:
            props.update(_parse_font(font))
        if relief is not None:
            props["relief"] = relief
        if borderwidth is not None:
            props["borderwidth"] = borderwidth
        if cursor is not None:
            props["cursor"] = cursor
        if state is not None:
            self._apply_state_option(props, state)
        if kwargs:
            safe_kwargs = {
                key: value for key, value in kwargs.items() if not callable(value)
            }
            props.update(safe_kwargs)
        self._create(props)
        if command is not None:
            self._update_config({"command": command})
        self._ensure_command_binding()

    def _ensure_command_binding(self) -> None:
        if self._command_bound:
            return
        self._command_bound = True
        self.bind("click", self._on_click, add=True)

    def _on_click(self, payload: dict[str, Any]) -> None:
        _ = payload
        if callable(self.command):
            self.command()

    def configure(self, **kwargs: Any) -> None:
        """Update button options; ``command`` sets the click callback."""
        command = _COMMAND_SENTINEL
        if "command" in kwargs:
            command = kwargs.pop("command")
        if kwargs:
            super().configure(**kwargs)
        if command is _COMMAND_SENTINEL:
            return
        self.command = command if callable(command) else None
        self._update_config({"command": command})
        self._ensure_command_binding()


_COMMAND_SENTINEL = object()
