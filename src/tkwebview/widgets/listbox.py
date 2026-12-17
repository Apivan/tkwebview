"""Listbox widget."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Callable

from tkwebview.constants import END
from tkwebview.variables import Variable
from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Listbox(Widget):
    """Listbox widget for selectable lists."""

    listvariable: Variable[Sequence[object]] | None = None
    selectmode: str | None = None
    _tkv_items: list[str] = field(default_factory=list)
    _selection: list[int] = field(default_factory=list)
    _active_index: int | None = None
    _yscrollcommand: Callable[[float, float], None] | None = None
    _xscrollcommand: Callable[[float, float], None] | None = None

    def __init__(
        self,
        master: MasterProvider,
        *,
        listvariable: Variable[Sequence[object]] | None = None,
        selectmode: str | None = None,
        height: int | None = None,
        width: int | None = None,
        yscrollcommand: Callable[[float, float], None] | None = None,
        xscrollcommand: Callable[[float, float], None] | None = None,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "listbox"
        self.parent_id = master.widget_id
        self.listvariable = listvariable
        self.selectmode = selectmode
        self.object_name = name
        initial_items = listvariable.get() if listvariable else []
        self._tkv_items = self._normalize_items(initial_items)
        self._selection = []
        self._active_index = None
        self._yscrollcommand = yscrollcommand
        self._xscrollcommand = xscrollcommand
        super().__post_init__()
        props: dict[str, object] = {"items": self._tkv_items}
        if selectmode is not None:
            props["selectmode"] = selectmode
        if height is not None:
            props["height"] = height
        if width is not None:
            props["width"] = width
        safe_kwargs = {
            key: value for key, value in kwargs.items() if not callable(value)
        }
        props.update(safe_kwargs)
        self._create(props)
        self.bind("change", self._on_select)
        if self.listvariable:
            self.listvariable.trace_add("write", self._sync_from_variable)

    def size(self) -> int:
        """Return the number of items in the listbox."""
        return len(self._tkv_items)

    def get(
        self,
        first: int | str,
        last: int | str | None = None,
    ) -> str | tuple[str, ...]:
        """Return the item at ``first``, or items from ``first`` to ``last``.

        A single index returns one item ("" when out of range); a range returns
        a tuple of items, mirroring tkinter.
        """
        if not self._tkv_items:
            return () if last is not None else ""
        start = self._resolve_index(first, default=0)
        if last is None:
            if 0 <= start < len(self._tkv_items):
                return self._tkv_items[start]
            return ""
        end = self._resolve_index(last, default=start)
        if start > end:
            return ()
        start = max(0, min(start, len(self._tkv_items) - 1))
        end = max(0, min(end, len(self._tkv_items) - 1))
        return tuple(self._tkv_items[start : end + 1])

    def insert(self, index: int | str, *elements: object) -> None:
        """Insert ``elements`` before the item at ``index`` (END appends)."""
        if not elements:
            return
        insert_at = self._resolve_insert_index(index)
        values = [str(item) for item in elements]
        for offset, value in enumerate(values):
            self._tkv_items.insert(insert_at + offset, value)
        if values:
            self._shift_selection(insert_at, len(values))
        self.configure(items=self._tkv_items, selection=self._selection)

    def delete(self, first: int | str, last: int | str | None = None) -> None:
        """Delete the items from ``first`` to ``last`` (one item by default)."""
        if not self._tkv_items:
            return
        start = self._resolve_index(first, default=0)
        end = self._resolve_index(
            last if last is not None else first,
            default=start,
        )
        if start > end:
            return
        start = max(0, min(start, len(self._tkv_items) - 1))
        end = max(0, min(end, len(self._tkv_items) - 1))
        if start > end:
            return
        del self._tkv_items[start : end + 1]
        self._trim_selection_after_delete(start, end)
        self.configure(items=self._tkv_items, selection=self._selection)

    def curselection(self) -> tuple[int, ...]:
        """Return the selected indices as a tuple."""
        return tuple(self._selection)

    def selection_set(self, first: int | str, last: int | str | None = None) -> None:
        """Select the items from ``first`` to ``last`` (inclusive).

        In browse/single select modes only the first index is kept.
        """
        indices = self._resolve_range(first, last)
        if not indices:
            return
        if self._is_single_select():
            self._selection = [indices[0]]
        else:
            selection_set = set(self._selection)
            selection_set.update(indices)
            self._selection = sorted(selection_set)
        self._selection = self._normalize_selection(self._selection)
        self.configure(selection=self._selection)

    def selection_clear(self, first: int | str, last: int | str | None = None) -> None:
        """Clear the selection of the items from ``first`` to ``last``."""
        indices = set(self._resolve_range(first, last))
        if not indices:
            return
        self._selection = [index for index in self._selection if index not in indices]
        self._selection = self._normalize_selection(self._selection)
        self.configure(selection=self._selection)

    def selection_includes(self, index: int | str) -> bool:
        """Return whether ``index`` is currently selected."""
        resolved = self._resolve_index(index, default=-1)
        return resolved in self._selection

    def activate(self, index: int | str) -> None:
        """Set the active item to ``index`` when it is in range."""
        resolved = self._resolve_index(index, default=-1)
        if 0 <= resolved < len(self._tkv_items):
            self._active_index = resolved

    def see(self, index: int | str) -> None:
        """Scroll ``index`` into view (currently a no-op)."""
        return None

    def configure(self, **kwargs: Any) -> None:
        """Update listbox options, tracking scroll callbacks.

        Setting ``yscrollcommand`` or ``xscrollcommand`` invokes the new
        callback immediately with the current (0.0, 1.0) fractions.
        """
        yscroll_changed = "yscrollcommand" in kwargs
        xscroll_changed = "xscrollcommand" in kwargs
        if yscroll_changed:
            self._yscrollcommand = kwargs.pop("yscrollcommand")
        if xscroll_changed:
            self._xscrollcommand = kwargs.pop("xscrollcommand")
        super().configure(**kwargs)
        if yscroll_changed:
            self._notify_yscrollcommand()
        if xscroll_changed:
            self._notify_xscrollcommand()

    def yview(self, *args: object) -> tuple[float, float] | None:
        """Query or adjust the vertical view position.

        With no arguments return (0.0, 1.0); other forms notify
        ``yscrollcommand`` and return None.
        """
        if not args:
            return (0.0, 1.0)
        self._notify_yscrollcommand()
        return None

    def yview_moveto(self, fraction: float) -> None:
        """Scroll the vertical view to ``fraction``."""
        self.yview("moveto", fraction)

    def yview_scroll(self, number: int, what: str) -> None:
        """Scroll the vertical view by ``number`` units or pages."""
        self.yview("scroll", number, what)

    def xview(self, *args: object) -> tuple[float, float] | None:
        """Query or adjust the horizontal view position.

        With no arguments return (0.0, 1.0); other forms notify
        ``xscrollcommand`` and return None.
        """
        if not args:
            return (0.0, 1.0)
        self._notify_xscrollcommand()
        return None

    def xview_moveto(self, fraction: float) -> None:
        """Scroll the horizontal view to ``fraction``."""
        self.xview("moveto", fraction)

    def xview_scroll(self, number: int, what: str) -> None:
        """Scroll the horizontal view by ``number`` units or pages."""
        self.xview("scroll", number, what)

    def _notify_yscrollcommand(self) -> None:
        if not self._yscrollcommand:
            return
        self._yscrollcommand(0.0, 1.0)

    def _notify_xscrollcommand(self) -> None:
        if not self._xscrollcommand:
            return
        self._xscrollcommand(0.0, 1.0)

    def _resolve_insert_index(self, index: int | str) -> int:
        if index == END:
            return len(self._tkv_items)
        resolved = self._resolve_index(index, default=len(self._tkv_items))
        return max(0, min(resolved, len(self._tkv_items)))

    def _resolve_index(self, index: int | str, default: int) -> int:
        if index == END:
            return len(self._tkv_items) - 1
        if isinstance(index, int):
            return index
        if str(index).isdigit():
            return int(index)
        return default

    def _resolve_range(self, first: int | str, last: int | str | None) -> list[int]:
        start = self._resolve_index(first, default=0)
        end = self._resolve_index(
            last if last is not None else first,
            default=start,
        )
        if start > end:
            start, end = end, start
        if not self._tkv_items:
            return []
        start = max(0, min(start, len(self._tkv_items) - 1))
        end = max(0, min(end, len(self._tkv_items) - 1))
        return list(range(start, end + 1))

    def _is_single_select(self) -> bool:
        mode = (self.selectmode or "browse").lower()
        if mode == "single":
            mode = "browse"
        return mode in {"browse", "single"}

    def _normalize_selection(self, selection: Sequence[int]) -> list[int]:
        mode = (self.selectmode or "browse").lower()
        if mode == "none":
            return []
        if not selection:
            return []
        valid = [index for index in selection if 0 <= index < len(self._tkv_items)]
        if self._is_single_select():
            return valid[:1]
        return sorted(set(valid))

    def _shift_selection(self, start: int, delta: int) -> None:
        if not self._selection:
            return
        self._selection = [
            index + delta if index >= start else index for index in self._selection
        ]

    def _trim_selection_after_delete(self, start: int, end: int) -> None:
        if not self._selection:
            return
        removed = end - start + 1
        updated: list[int] = []
        for index in self._selection:
            if index < start:
                updated.append(index)
            elif index > end:
                updated.append(index - removed)
        self._selection = updated

    def _normalize_items(self, value: Sequence[object]) -> list[str]:
        if isinstance(value, str):
            return [value]
        if isinstance(value, (list, tuple)):
            return [str(item) for item in value]
        try:
            return [str(item) for item in list(value)]
        except TypeError:
            return [str(value)]

    def _sync_from_variable(self) -> None:
        if not self.listvariable:
            return
        items = self._normalize_items(self.listvariable.get())
        if items == self._tkv_items:
            return
        self._tkv_items = items
        self._selection = self._normalize_selection(self._selection)
        self.configure(items=self._tkv_items, selection=self._selection)

    def _on_select(self, payload: dict[str, object]) -> None:
        selection: list[int] = []
        raw = payload.get("selection")
        if isinstance(raw, (list, tuple)):
            for item in raw:
                resolved = self._coerce_index(item)
                if resolved is not None:
                    selection.append(resolved)
        if not selection and payload.get("index") is not None:
            resolved = self._coerce_index(payload.get("index"))
            if resolved is not None:
                selection = [resolved]
        normalized = self._normalize_selection(selection)
        if normalized != selection:
            self.configure(selection=normalized)
        self._selection = normalized
        if normalized:
            self._active_index = normalized[0]

    @staticmethod
    def _coerce_index(value: object) -> int | None:
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
        return None
