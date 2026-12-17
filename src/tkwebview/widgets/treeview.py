"""Treeview widget."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Callable

from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Treeview(Widget):
    """Treeview widget with basic table rendering."""

    _columns: list[str] = field(default_factory=list)
    _headings: dict[str, str] = field(default_factory=dict)
    _column_widths: dict[str, int] = field(default_factory=dict)
    _rows: list[dict[str, object]] = field(default_factory=list)
    _selection: list[str] = field(default_factory=list)
    _yscrollcommand: Callable[[float, float], None] | None = None
    _height_rows: int | None = None
    _yview_first: float = 0.0

    def __init__(
        self,
        master: MasterProvider,
        *,
        columns: Sequence[object] | None = None,
        height: int | None = None,
        selectmode: str | None = None,
        yscrollcommand: Callable[[float, float], None] | None = None,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "treeview"
        self.parent_id = master.widget_id
        self._columns = [str(column) for column in (columns or [])]
        self._headings = {}
        self._column_widths = {}
        self._rows = []
        self._selection = []
        self._yscrollcommand = yscrollcommand
        self._height_rows = self._coerce_height(height)
        self._yview_first = 0.0
        self.object_name = name
        super().__post_init__()
        props: dict[str, object] = {"columns": self._columns}
        if height is not None:
            props["height"] = height
        if selectmode is not None:
            props["selectmode"] = selectmode
        safe_kwargs = {
            key: value for key, value in kwargs.items() if not callable(value)
        }
        props.update(safe_kwargs)
        self._create(props)
        self._register_binding(
            "<<TreeviewSelect>>",
            self._on_select,
            add=True,
            internal=True,
        )

    def configure(self, **kwargs: Any) -> None:
        """Configure options; ``height`` and ``yscrollcommand`` refresh the yview."""
        height_changed = "height" in kwargs
        scroll_changed = "yscrollcommand" in kwargs
        if scroll_changed:
            self._yscrollcommand = kwargs.pop("yscrollcommand")
        if height_changed:
            self._height_rows = self._coerce_height(kwargs.get("height"))
        super().configure(**kwargs)
        if height_changed or scroll_changed:
            self._sync_yview()

    def heading(self, column: object, text: str | None = None, **kwargs: Any) -> None:
        """Set a column's heading text and forward any other options."""
        key = str(column)
        if text is not None:
            self._headings[key] = text
        self.configure(headings=self._headings, **kwargs)

    def column(self, column: object, width: int | None = None, **kwargs: Any) -> None:
        """Set a column's display width and forward any other options."""
        key = str(column)
        if width is not None:
            self._column_widths[key] = width
        self.configure(column_widths=self._column_widths, **kwargs)

    def insert(
        self,
        parent: object,
        index: int | str,
        iid: object | None = None,
        text: str = "",
        values: Sequence[object] | None = None,
    ) -> str:
        """Insert a row and return its item id, appending unless an index is given."""
        row_id = str(iid) if iid is not None else f"row-{len(self._rows) + 1}"
        row: dict[str, object] = {
            "id": row_id,
            "text": text,
            "values": list(values or []),
            "parent": str(parent),
        }
        if index == "end" or not isinstance(index, int):
            self._rows.append(row)
        else:
            self._rows.insert(max(index, 0), row)
        self.configure(rows=self._rows)
        self._sync_yview()
        return row_id

    def delete(self, *items: object) -> None:
        """Delete the given rows, their descendants, and stale selections."""
        item_ids = self._normalize_item_ids(items)
        if not item_ids:
            return
        rows_by_parent: dict[str, list[str]] = {}
        existing_ids: set[str] = set()
        for row in self._rows:
            row_id = str(row.get("id", ""))
            if not row_id:
                continue
            existing_ids.add(row_id)
            parent_id = str(row.get("parent", ""))
            rows_by_parent.setdefault(parent_id, []).append(row_id)
        to_remove = {row_id for row_id in item_ids if row_id in existing_ids}
        if not to_remove:
            return
        queue = list(to_remove)
        while queue:
            current = queue.pop()
            for child_id in rows_by_parent.get(current, []):
                if child_id not in to_remove:
                    to_remove.add(child_id)
                    queue.append(child_id)
        self._rows = [
            row for row in self._rows if str(row.get("id", "")) not in to_remove
        ]
        self._selection = self._normalize_selection(
            [item for item in self._selection if item not in to_remove]
        )
        self.configure(rows=self._rows, selection=self._selection)
        self._sync_yview()

    def item(self, item: object, **kwargs: Any) -> dict[str, object] | None:
        """Return a row's data dict, update it via kwargs, or ``None`` if unknown."""
        item_id = str(item)
        for row in self._rows:
            if row.get("id") == item_id:
                if "text" in kwargs:
                    row["text"] = kwargs["text"]
                if "values" in kwargs:
                    row["values"] = list(kwargs["values"])
                if kwargs:
                    self.configure(rows=self._rows)
                return row
        return None

    def selection_set(self, items: object | Sequence[object]) -> None:
        """Replace the selection with the given item id or sequence of ids."""
        if isinstance(items, (list, tuple, set)):
            selection = [str(item) for item in items]
        else:
            selection = [str(items)]
        self._selection = self._normalize_selection(selection)
        self.configure(selection=self._selection)

    def selection(self) -> tuple[str, ...]:
        """Return the selected item ids as a tuple."""
        normalized = self._normalize_selection(self._selection)
        self._selection = normalized
        return tuple(normalized)

    def see(self, item: object) -> None:
        """Accept an item to scroll into view; currently a no-op."""
        return None

    def yview(self, *args: object) -> tuple[float, float] | None:
        """Query or adjust the vertical scroll position.

        With no arguments returns the visible ``(first, last)`` fractions;
        supports the ``moveto`` and ``scroll`` command forms.
        """
        if not args:
            return self._current_yview()
        action = str(args[0]).lower()
        if action == "moveto" and len(args) >= 2:
            fraction = self._coerce_float(args[1])
            if fraction is not None:
                self._set_yview_first(fraction)
            return None
        if action == "scroll" and len(args) >= 3:
            number = self._coerce_float(args[1])
            step_type = str(args[2]).lower()
            if number is not None:
                delta = self._resolve_scroll_delta(number, step_type)
                self._set_yview_first(self._yview_first + delta)
            return None
        self._notify_yscrollcommand()
        return None

    def _normalize_item_ids(self, items: Sequence[object]) -> list[str]:
        if len(items) == 1 and isinstance(items[0], (list, tuple, set)):
            return [str(item) for item in items[0]]
        return [str(item) for item in items]

    def _normalize_selection(self, selection: Sequence[str]) -> list[str]:
        if not selection:
            return []
        row_ids: list[str] = []
        for row in self._rows:
            row_id = row.get("id")
            if row_id is None:
                continue
            row_ids.append(str(row_id))
        if not row_ids:
            return []
        selection_set = {str(item) for item in selection}
        return [row_id for row_id in row_ids if row_id in selection_set]

    def _on_select(self, payload: dict[str, object]) -> None:
        selection: list[str] = []
        raw = payload.get("selection")
        if isinstance(raw, (list, tuple, set)):
            selection = [str(item) for item in raw]
        elif raw is not None:
            selection = [str(raw)]
        if not selection and payload.get("row_id") is not None:
            selection = [str(payload["row_id"])]
        normalized = self._normalize_selection(selection)
        if normalized != selection:
            self.configure(selection=normalized)
        self._selection = normalized

    def _current_yview(self) -> tuple[float, float]:
        span = self._resolve_yview_span()
        first = self._clamp_yview_first(self._yview_first, span)
        last = min(1.0, first + span)
        return first, last

    def _sync_yview(self) -> None:
        first, last = self._current_yview()
        if first != self._yview_first:
            self._yview_first = first
        self._notify_yscrollcommand(first, last)

    def _set_yview_first(self, fraction: float) -> None:
        span = self._resolve_yview_span()
        self._yview_first = self._clamp_yview_first(fraction, span)
        self._notify_yscrollcommand(
            self._yview_first,
            min(1.0, self._yview_first + span),
        )

    def _resolve_yview_span(self) -> float:
        total = len(self._rows)
        if total <= 0:
            return 1.0
        if self._height_rows is None:
            return 1.0
        height_value = self._height_rows
        if height_value <= 0:
            return 1.0
        return min(1.0, float(height_value) / float(total))

    @staticmethod
    def _clamp_yview_first(fraction: float, span: float) -> float:
        if span >= 1.0:
            return 0.0
        if fraction < 0.0:
            return 0.0
        max_first = 1.0 - span
        if fraction > max_first:
            return max_first
        return fraction

    def _resolve_scroll_delta(self, number: float, step_type: str) -> float:
        if step_type.startswith("page"):
            return number * self._resolve_yview_span()
        total = max(len(self._rows), 1)
        return number / float(total)

    def _notify_yscrollcommand(
        self,
        first: float | None = None,
        last: float | None = None,
    ) -> None:
        if not self._yscrollcommand:
            return
        if first is None or last is None:
            first, last = self._current_yview()
        self._yscrollcommand(first, last)

    @staticmethod
    def _coerce_float(value: object) -> float | None:
        if isinstance(value, (int, float)):
            return float(value)
        try:
            return float(str(value))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _coerce_height(value: Any) -> int | None:
        if value is None:
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None
