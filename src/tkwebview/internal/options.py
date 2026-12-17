"""Normalize Tk option aliases without mutating caller-owned dictionaries."""

from __future__ import annotations

from collections.abc import Mapping

_OPTION_ALIASES = {"bg": "background", "bd": "borderwidth"}


def normalize_options(
    options: Mapping[str, object], *, exclude_callables: bool = False
) -> dict[str, object]:
    """Copy options, expanding aliases only when their full name is absent.

    Set ``exclude_callables`` for creation payloads sent across the JSON bridge.
    Explicit long-form options take precedence, including explicit ``None``.
    """
    normalized = {
        key: value
        for key, value in options.items()
        if not exclude_callables or not callable(value)
    }
    for alias, option in _OPTION_ALIASES.items():
        if alias in normalized and option not in normalized:
            normalized[option] = normalized.pop(alias)
    return normalized
