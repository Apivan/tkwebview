"""Menubutton widget."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tkwebview.image import PhotoImage
from tkwebview.menu import Menu
from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Menubutton(Widget):
    """Menubutton widget driven by a Menu."""

    menu: Menu = field(default_factory=Menu)

    def __init__(
        self,
        master: MasterProvider,
        text: str = "",
        *,
        menu: Menu | None = None,
        direction: str | None = None,
        state: str | None = None,
        style: str | None = None,
        image: PhotoImage | str | None = None,
        compound: str | None = None,
        name: str | None = None,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "menubutton"
        self.parent_id = master.widget_id
        self.menu = menu or Menu()
        self.object_name = name
        super().__post_init__()
        props: dict[str, object] = {
            "text": text,
            "items": self._serialize_menu(self.menu),
        }
        if state == "disabled":
            props["disabled"] = True
        if style is not None:
            props["style"] = style
        if image is not None:
            props["image"] = image
        if compound is not None:
            props["compound"] = compound
        self._create(props)
        self.bridge.register_callback(self.widget_id, "select", self._on_select)

    @staticmethod
    def _serialize_menu(menu: Menu) -> list[dict[str, object]]:
        return [
            {"label": item.label, "separator": item.separator} for item in menu.items
        ]

    def _on_select(self, payload: dict[str, object]) -> None:
        index: Any = payload.get("index")
        if not isinstance(index, int):
            try:
                index = int(index)
            except (TypeError, ValueError):
                return
        if index < 0 or index >= len(self.menu.items):
            return
        item = self.menu.items[index]
        if item.command:
            item.command()
