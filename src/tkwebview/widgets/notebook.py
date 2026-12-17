"""Notebook widget."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tkwebview.constants import END
from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class Notebook(Widget):
    """Notebook widget with tab management."""

    _tabs: list[dict[str, object]] = field(default_factory=list)
    _hidden_tabs: dict[str, dict[str, object]] = field(default_factory=dict)
    _hidden_indices: dict[str, int] = field(default_factory=dict)
    _active: str | None = None

    def __init__(
        self,
        master: MasterProvider,
        *,
        padding: int | tuple[int, int] | tuple[int, int, int, int] | None = None,
        name: str | None = None,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "notebook"
        self.parent_id = master.widget_id
        self._tabs = []
        self._hidden_tabs = {}
        self._hidden_indices = {}
        self._active = None
        self.object_name = name
        super().__post_init__()
        props: dict[str, object] = {}
        if padding is not None:
            props["padding"] = padding
        self._create(props)
        self._register_binding(
            "<<NotebookTabChanged>>",
            self._handle_tab_changed,
            add=True,
            internal=True,
        )

    def add(self, child: MasterProvider, text: str = "", **kwargs: Any) -> None:
        """Add a widget as a tab, update an existing tab, or restore a hidden tab."""
        tab_id = str(child.widget_id)
        entry = self._build_tab_entry(tab_id, text=text, **kwargs)
        existing = self._find_tab_entry(tab_id)
        if existing is not None:
            existing.update(entry)
        else:
            hidden_entry = self._hidden_tabs.pop(tab_id, None)
            hidden_index = self._hidden_indices.pop(tab_id, None)
            if hidden_entry is not None:
                hidden_entry.update(entry)
                if hidden_index is None or hidden_index >= len(self._tabs):
                    self._tabs.append(hidden_entry)
                else:
                    self._tabs.insert(hidden_index, hidden_entry)
            else:
                self._tabs.append(entry)
        self._sync_tabs()

    def hide(self, tab: MasterProvider | str | int) -> None:
        """Hide a tab, remembering its position so ``add`` can restore it."""
        tab_id = self._resolve_tab_id(tab)
        if tab_id is None:
            return
        entry = self._find_tab_entry(tab_id)
        if entry is None:
            return
        removed_index = self._resolve_tab_index(tab_id)
        self._tabs = [item for item in self._tabs if str(item.get("id")) != tab_id]
        self._hidden_tabs[tab_id] = entry
        if removed_index is not None:
            self._hidden_indices[tab_id] = removed_index
        if self._active == tab_id:
            self._active = self._tab_id_from_index(0)
        self._sync_tabs()

    def forget(self, tab: MasterProvider | str | int) -> None:
        """Remove a tab permanently and forget any hidden state for it."""
        tab_id = self._resolve_tab_id(tab)
        if tab_id is None:
            tab_key = str(getattr(tab, "widget_id", None) or tab)
            if tab_key in self._hidden_tabs:
                self._hidden_tabs.pop(tab_key, None)
                self._hidden_indices.pop(tab_key, None)
            return
        removed_index = self._resolve_tab_index(tab_id)
        self._tabs = [item for item in self._tabs if str(item.get("id")) != tab_id]
        self._hidden_tabs.pop(tab_id, None)
        self._hidden_indices.pop(tab_id, None)
        if self._active == tab_id:
            if self._tabs:
                if removed_index is None:
                    self._active = self._tab_id_from_index(0)
                else:
                    new_index = min(removed_index, len(self._tabs) - 1)
                    self._active = self._tab_id_from_index(new_index)
            else:
                self._active = None
        self._sync_tabs()

    def select(self, tab: MasterProvider | str | int | None = None) -> str | None:
        """Select the given tab, or return the selected tab id if none given."""
        if tab is None:
            return self._active
        tab_id = self._resolve_tab_id(tab)
        if tab_id:
            self._active = tab_id
            self._sync_tabs()
        return self._active

    def index(self, tab: MasterProvider | str | int) -> int:
        """Return the zero-based index of a tab, or the tab count for ``END``.

        Raises ValueError for an unknown tab or an out-of-range index.
        """
        if isinstance(tab, str) and tab == END:
            return len(self._tabs)
        resolved = self._resolve_tab_index(tab)
        if resolved is None or not (0 <= resolved < len(self._tabs)):
            raise ValueError(f"Unknown tab identifier: {tab}")
        return resolved

    def tabs(self) -> tuple[str, ...]:
        """Return the ids of all visible tabs in order."""
        return tuple(
            str(entry.get("id")) for entry in self._tabs if entry.get("id") is not None
        )

    def tab(
        self,
        tab: MasterProvider | str | int,
        option: str | None = None,
        **kwargs: Any,
    ) -> dict[str, object] | object | None:
        """Query or update a tab's options.

        Returns a dict of options when ``option`` is omitted, the value of
        ``option`` otherwise, and ``{}`` (or ``None`` with ``option``) for an
        unknown tab.
        """
        tab_id = self._resolve_tab_id(tab)
        if tab_id is None:
            return None if option is not None else {}
        entry = self._find_tab_entry(tab_id)
        if entry is None:
            return None if option is not None else {}
        updates = self._normalize_tab_updates(kwargs)
        if updates:
            entry.update(updates)
            self._sync_tabs()
        if option is None:
            return {key: value for key, value in entry.items() if key != "id"}
        return entry.get(option)

    def _sync_tabs(self) -> None:
        if self._active is not None and self._find_tab_entry(self._active) is None:
            self._active = None
        if self._active is None:
            self._active = self._tab_id_from_index(0)
        self.configure(tabs=self._tabs, active=self._active)

    def _handle_tab_changed(self, payload: dict[str, object]) -> None:
        tab_id = payload.get("id")
        if tab_id is None and payload.get("index") is not None:
            tab_id = self._tab_id_from_index(payload.get("index"))
        if tab_id is None:
            return
        tab_id_str = str(tab_id)
        if self._find_tab_entry(tab_id_str) is None:
            return
        self._active = tab_id_str

    def _build_tab_entry(self, tab_id: object, **kwargs: Any) -> dict[str, object]:
        entry: dict[str, object] = {"id": str(tab_id)}
        updates = self._normalize_tab_updates(kwargs)
        entry.update(updates)
        if "text" not in entry:
            entry["text"] = ""
        return entry

    @staticmethod
    def _normalize_tab_updates(kwargs: dict[str, Any]) -> dict[str, object]:
        updates: dict[str, object] = {}
        for key, value in kwargs.items():
            if value is None:
                continue
            if key == "id":
                continue
            if key == "text":
                updates["text"] = str(value)
            else:
                updates[key] = value
        return updates

    def _resolve_tab_id(self, tab: MasterProvider | str | int) -> str | None:
        index = self._coerce_tab_index(tab)
        if index is not None:
            return self._tab_id_from_index(index)
        tab_id = getattr(tab, "widget_id", None) or str(tab)
        if not tab_id:
            return None
        if self._find_tab_entry(tab_id) is None:
            return None
        return str(tab_id)

    def _resolve_tab_index(self, tab: MasterProvider | str | int) -> int | None:
        index = self._coerce_tab_index(tab)
        if index is not None:
            return index
        tab_id = getattr(tab, "widget_id", None) or str(tab)
        for idx, entry in enumerate(self._tabs):
            if str(entry.get("id")) == str(tab_id):
                return idx
        return None

    def _tab_id_from_index(self, index: object) -> str | None:
        resolved = self._coerce_tab_index(index)
        if resolved is None:
            return None
        if 0 <= resolved < len(self._tabs):
            entry_id = self._tabs[resolved].get("id")
            if entry_id is not None:
                return str(entry_id)
        return None

    @staticmethod
    def _coerce_tab_index(value: object) -> int | None:
        if isinstance(value, int):
            return value
        if isinstance(value, str) and value.isdigit():
            return int(value)
        return None

    def _find_tab_entry(self, tab_id: object) -> dict[str, object] | None:
        tab_id_str = str(tab_id)
        for entry in self._tabs:
            if str(entry.get("id")) == tab_id_str:
                return entry
        return None
