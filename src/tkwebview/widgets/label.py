"""Label widget."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tkwebview.image import PhotoImage
from tkwebview.variables import Variable
from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Label(Widget):
    """Label widget."""

    textvariable: Variable[str] | None = None
    _text: str = ""

    def __init__(
        self,
        master: MasterProvider,
        text: str = "",
        textvariable: Variable[str] | None = None,
        style: str | None = None,
        *,
        image: PhotoImage | str | None = None,
        compound: str | None = None,
        width: int | None = None,
        height: int | None = None,
        padding: int | tuple[int, int] | tuple[int, int, int, int] | None = None,
        anchor: str | None = None,
        justify: str | None = None,
        wraplength: int | float | None = None,
        font: object | None = None,
        relief: str | None = None,
        borderwidth: int | None = None,
        name: str | None = None,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "label"
        self.parent_id = master.widget_id
        self.object_name = name
        self.textvariable = textvariable
        self._text = textvariable.get() if textvariable else text
        super().__post_init__()
        props: dict[str, object] = {"text": self._text}
        if style is not None:
            props["style"] = style
        if width is not None:
            props["width"] = width
        if height is not None:
            props["height"] = height
        if padding is not None:
            props["padding"] = padding
        if anchor is not None:
            props["anchor"] = anchor
        if justify is not None:
            props["justify"] = justify
        if wraplength is not None:
            props["wraplength"] = wraplength
        if font is not None:
            props.update(_parse_font(font))
        if relief is not None:
            props["relief"] = relief
        if borderwidth is not None:
            props["borderwidth"] = borderwidth
        if image is not None:
            props["image"] = image
        if compound is not None:
            props["compound"] = compound
        self._create(props)
        if self.textvariable:
            self.textvariable.trace_add("write", self._sync_from_variable)

    def _sync_from_variable(self) -> None:
        if not self.textvariable:
            return
        value = self.textvariable.get()
        if value != self._text:
            self._text = value
            self.configure(text=value)


def _parse_font(font: object) -> dict[str, Any]:
    if isinstance(font, str):
        return {"font_family": font}
    if isinstance(font, (list, tuple)):
        tokens = list(font)
        if not tokens:
            return {}
        if isinstance(tokens[0], str) and str(tokens[0]).startswith("-"):
            result: dict[str, Any] = {}
            index = 0
            while index + 1 < len(tokens):
                key = str(tokens[index]).lstrip("-").lower()
                value = tokens[index + 1]
                if key == "size":
                    try:
                        result["font_size"] = int(value)
                    except (TypeError, ValueError):
                        pass
                elif key == "weight":
                    result["font_weight"] = str(value)
                elif key == "family":
                    result["font_family"] = str(value)
                index += 2
            return result
        result = {"font_family": str(tokens[0])}
        if len(tokens) > 1:
            try:
                result["font_size"] = int(tokens[1])
            except (TypeError, ValueError):
                pass
        return result
    return {}
