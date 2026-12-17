"""Static HTML/JS assets for the webview UI."""

from __future__ import annotations

import hashlib
import threading
from pathlib import Path

ASSET_DIR = Path(__file__).resolve().parent / "assets"
STYLE_NAME = "tkwebview.css"
CUSTOM_CSS_ROUTE = "/custom-css"
SCRIPT_TAGS = '    <script type="module" src="/assets/tkwebview.js"></script>'

_CUSTOM_CSS_LOCK = threading.Lock()
_CUSTOM_CSS_FILES: dict[str, Path] = {}
_CUSTOM_CSS_BY_PATH: dict[Path, str] = {}


def register_custom_css_file(path: str | Path) -> str:
    """Register a custom stylesheet and return the name it is served under.

    Raises FileNotFoundError for missing files and ValueError for non-CSS
    extensions; registering the same path again returns the existing name.
    """
    resolved = Path(path).expanduser().resolve()
    if not resolved.exists() or not resolved.is_file():
        raise FileNotFoundError(f"Custom CSS file not found: {resolved}")
    if resolved.suffix.lower() != ".css":
        raise ValueError("Custom CSS file must have a .css extension.")
    with _CUSTOM_CSS_LOCK:
        existing = _CUSTOM_CSS_BY_PATH.get(resolved)
        if existing:
            return existing
        digest = hashlib.sha256(str(resolved).encode("utf-8")).hexdigest()[:12]
        name = f"custom-{digest}.css"
        counter = 1
        while name in _CUSTOM_CSS_FILES and _CUSTOM_CSS_FILES[name] != resolved:
            name = f"custom-{digest}-{counter}.css"
            counter += 1
        _CUSTOM_CSS_FILES[name] = resolved
        _CUSTOM_CSS_BY_PATH[resolved] = name
        return name


def resolve_custom_css_file(name: str) -> Path | None:
    """Return the registered file path for a custom CSS name, or None."""
    with _CUSTOM_CSS_LOCK:
        return _CUSTOM_CSS_FILES.get(name)


def _render_custom_css_links() -> str:
    with _CUSTOM_CSS_LOCK:
        names = list(_CUSTOM_CSS_FILES.keys())
    if not names:
        return ""
    return "\n".join(
        f'    <link rel="stylesheet" href="{CUSTOM_CSS_ROUTE}/{name}" />'
        for name in names
    )


def build_html_shell() -> str:
    """Return the app's HTML shell, including registered custom CSS links."""
    custom_links = _render_custom_css_links()
    if custom_links:
        custom_links = f"{custom_links}\n"
    return f"""
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <link rel="stylesheet" href="/assets/{STYLE_NAME}" />
{custom_links}  </head>
  <body class="default">
    <div id="root"></div>
{SCRIPT_TAGS}
  </body>
</html>
"""
