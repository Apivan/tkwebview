"""ttk compatibility exports for TkWebview."""

from __future__ import annotations

from tkwebview.widgets import (
    Button,
    Checkbutton,
    Combobox,
    Entry,
    Frame,
    Label,
    LabelFrame,
    Menubutton,
    Notebook,
    OptionMenu,
    PanedWindow,
    Progressbar,
    Radiobutton,
    Scale,
    Scrollbar,
    Separator,
    Sizegrip,
    Spinbox,
    Treeview,
)


class Style:
    """Minimal ttk.Style stub for webview mode."""

    def __init__(self, master: object | None = None) -> None:
        self._master = master
        self._styles: dict[str, dict[str, object]] = {}
        self._maps: dict[str, dict[str, object]] = {}
        self._theme: str | None = None

    def configure(self, style: str, **kwargs: object) -> dict[str, object]:
        """Merge options into a style and return a copy of its current options."""
        if not style:
            return {}
        current = self._styles.setdefault(style, {})
        if kwargs:
            current.update(kwargs)
        return dict(current)

    def map(self, style: str, **kwargs: object) -> dict[str, object]:
        """Merge options into a style map and return a copy of its current values."""
        if not style:
            return {}
        current = self._maps.setdefault(style, {})
        if kwargs:
            current.update(kwargs)
        return dict(current)

    def lookup(
        self,
        style: str,
        option: str,
        state: object | None = None,
        default: object | None = None,
    ) -> object | None:
        """Return a style's option value, or ``default``; ``state`` is ignored."""
        _ = state
        if not style or not option:
            return default
        return self._styles.get(style, {}).get(option, default)

    def theme_use(self, theme_name: str | None = None) -> str | None:
        """Set or return the current theme name."""
        if theme_name is not None:
            self._theme = str(theme_name)
        return self._theme

    def theme_names(self) -> list[str]:
        """Return the current theme in a list, or an empty list when none is set."""
        return [self._theme] if self._theme else []


__all__ = [
    "Button",
    "Checkbutton",
    "Combobox",
    "Entry",
    "Frame",
    "Label",
    "LabelFrame",
    "Menubutton",
    "Notebook",
    "OptionMenu",
    "PanedWindow",
    "Progressbar",
    "Radiobutton",
    "Scale",
    "Scrollbar",
    "Separator",
    "Sizegrip",
    "Spinbox",
    "Style",
    "Treeview",
]
