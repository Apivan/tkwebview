"""Text widget."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from tkwebview.constants import END, INSERT
from tkwebview.widgets.base import MasterProvider, Widget
from tkwebview.widgets.label import _parse_font

_RELATIVE_INDEX_RE = re.compile(r"^(end|insert)([+-]\d+)?c?$", re.IGNORECASE)


@dataclass
class Text(Widget):
    """Multiline text widget."""

    _value: str = ""
    _insert_index: int = 0

    def __init__(
        self,
        master: MasterProvider,
        *,
        width: int | None = None,
        height: int | None = None,
        wrap: str | None = None,
        state: str | None = None,
        font: object | None = None,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "text"
        self.parent_id = master.widget_id
        self.object_name = name
        self._value = ""
        self._insert_index = 0
        super().__post_init__()
        props: dict[str, object] = {}
        if width is not None:
            props["width"] = width
        if height is not None:
            props["height"] = height
        if wrap is not None:
            props["wrap"] = wrap
        if state is not None:
            normalized = str(state).lower()
            if normalized == "disabled":
                props["disabled"] = True
            elif normalized == "readonly":
                props["readonly"] = True
            elif normalized == "normal":
                props["disabled"] = False
        if font is not None:
            props.update(_parse_font(font))
        safe_kwargs = {
            key: value for key, value in kwargs.items() if not callable(value)
        }
        props.update(safe_kwargs)
        self._create(props)
        self.bind("input", self._on_input)

    def get(self, start: int | str, end: int | str | None = None) -> str:
        """Return the text between two indices, or one character if no end.

        Indices may be integer offsets, ``END``, ``INSERT``, ``end`` or
        ``insert`` with an optional ``+N``/``-N`` character delta, or
        ``line.column`` positions.
        """
        start_index = self._resolve_index(start, default=0)
        if end is None:
            end_index = min(start_index + 1, len(self._value))
            return self._value[start_index:end_index]
        end_index = self._resolve_index(end, default=start_index)
        if end_index <= start_index:
            return ""
        value = self._value[start_index:end_index]
        if end in {END, "end"} and not value.endswith("\n"):
            return f"{value}\n"
        return value

    def insert(self, index: int | str, chars: object) -> None:
        """Insert text at the given index, defaulting to the end of the text."""
        text = str(chars)
        position = self._resolve_index(index, default=len(self._value))
        new_value = f"{self._value[:position]}{text}{self._value[position:]}"
        self._set_value(new_value, insert_index=position + len(text))

    def delete(self, start: int | str, end: int | str | None = None) -> None:
        """Delete the text between two indices, or one character if no end is given."""
        start_index = self._resolve_index(start, default=0)
        if end is None:
            end_index = min(start_index + 1, len(self._value))
        else:
            end_index = self._resolve_index(end, default=start_index)
        if end_index <= start_index:
            return
        new_value = f"{self._value[:start_index]}{self._value[end_index:]}"
        self._set_value(new_value, insert_index=start_index)

    def see(self, index: int | str) -> None:
        """Accept an index to scroll into view; currently a no-op."""
        _ = index
        return None

    def configure(self, **kwargs: Any) -> None:
        """Configure options, mapping ``state`` and applying ``value`` as new text."""
        state = kwargs.pop("state", None)
        if state is not None:
            normalized = str(state).lower()
            if normalized == "disabled":
                kwargs["disabled"] = True
                kwargs.pop("readonly", None)
            elif normalized == "readonly":
                kwargs["readonly"] = True
                kwargs["disabled"] = False
            elif normalized == "normal":
                kwargs["disabled"] = False
                kwargs.pop("readonly", None)
        if "value" in kwargs:
            self._value = str(kwargs.get("value") or "")
        super().configure(**kwargs)

    def config(self, **kwargs: Any) -> None:
        """Alias for ``configure``."""
        self.configure(**kwargs)

    def _on_input(self, payload: dict[str, object]) -> None:
        value = str(payload.get("value", ""))
        self._set_value(value, insert_index=len(value))

    def _set_value(self, value: str, *, insert_index: int | None) -> None:
        self._value = value
        if insert_index is not None:
            self._insert_index = max(0, min(insert_index, len(value)))
        self.configure(value=value)

    def _resolve_index(self, index: int | str, default: int) -> int:
        if index == END:
            return len(self._value)
        if index == INSERT:
            return self._insert_index
        if isinstance(index, int):
            return max(0, min(index, len(self._value)))
        text = str(index).strip()
        if not text:
            return default
        lowered = text.lower()
        if lowered == "end":
            return len(self._value)
        if lowered == "insert":
            return self._insert_index
        relative_match = _RELATIVE_INDEX_RE.match(lowered)
        if relative_match:
            base = (
                len(self._value)
                if relative_match.group(1) == "end"
                else self._insert_index
            )
            delta = int(relative_match.group(2) or 0)
            return max(0, min(base + delta, len(self._value)))
        if "." in lowered:
            line_text, column_text = lowered.split(".", 1)
            if line_text.isdigit():
                return self._resolve_line_column(int(line_text), column_text)
        if lowered.isdigit():
            return max(0, min(int(lowered), len(self._value)))
        return default

    def _resolve_line_column(self, line: int, column_text: str) -> int:
        if line <= 0:
            line = 1
        lines = self._value.split("\n")
        if line > len(lines):
            return len(self._value)
        offset = 0
        for idx in range(line - 1):
            offset += len(lines[idx]) + 1
        current_line = lines[line - 1]
        if column_text == "end":
            column = len(current_line)
        elif column_text.isdigit():
            column = int(column_text)
        else:
            column = 0
        column = max(0, min(column, len(current_line)))
        return min(offset + column, len(self._value))
