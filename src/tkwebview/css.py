"""Custom CSS registration helpers."""

from __future__ import annotations

from pathlib import Path

from tkwebview.internal.assets import register_custom_css_file


def add_custom_css_file(path: str | Path) -> str:
    """Register a custom CSS file for the webview shell."""
    return register_custom_css_file(path)


def addCustomCssFile(path: str | Path) -> str:
    """Tk-style alias for add_custom_css_file."""
    return add_custom_css_file(path)
