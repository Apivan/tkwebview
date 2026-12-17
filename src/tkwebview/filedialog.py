"""File dialogs rendered in the webview."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tkwebview.app import get_default_root
from tkwebview.internal.dialogs import request_dialog, resolve_dialog_master
from tkwebview.widgets.base import MasterProvider


def _resolve_parent(options: dict[str, Any]) -> MasterProvider | None:
    return options.get("parent") or options.get("master")


def _coerce_path(value: object | None) -> str:
    if value is None:
        return ""
    if isinstance(value, Path):
        return str(value)
    return str(value)


def _normalize_file_types(filetypes: object | None) -> tuple[str, ...]:
    if not filetypes:
        return ()
    if isinstance(filetypes, (list, tuple)):
        entries: list[str] = []
        for entry in filetypes:
            if not isinstance(entry, (list, tuple)) or len(entry) < 2:
                continue
            label = str(entry[0])
            pattern = str(entry[1]).strip()
            if not pattern:
                continue
            normalized = ";".join(pattern.replace(",", " ").split())
            entries.append(f"{label} ({normalized})")
        return tuple(entries)
    return (str(filetypes),)


def _apply_default_extension(filename: str, defaultextension: str | None) -> str:
    if not defaultextension:
        return filename
    ext = str(defaultextension)
    if not ext:
        return filename
    ext = ext if ext.startswith(".") else f".{ext}"
    if filename.lower().endswith(ext.lower()):
        return filename
    if Path(filename).suffix:
        return filename
    return f"{filename}{ext}"


def _native_file_dialog(
    *,
    mode: str,
    multiple: bool,
    initialdir: object | None,
    initialfile: object | None,
    defaultextension: object | None,
    filetypes: object | None,
) -> list[str] | None:
    root = get_default_root()
    if root is None:
        return None
    window = getattr(root, "_window", None)
    webview_window = getattr(window, "webview_window", None)
    if webview_window is None:
        return None
    try:
        import webview
    except ImportError:
        return None
    dialog_mode = mode.lower().strip()
    if dialog_mode == "open":
        dialog_type = webview.OPEN_DIALOG
    elif dialog_mode == "save":
        dialog_type = webview.SAVE_DIALOG
    elif dialog_mode == "directory":
        dialog_type = webview.FOLDER_DIALOG
    else:
        return None
    directory = _coerce_path(initialdir)
    filename = _coerce_path(initialfile)
    if dialog_mode == "save" and filename:
        filename = _apply_default_extension(
            filename, str(defaultextension) if defaultextension else None
        )
    file_type_spec = _normalize_file_types(filetypes)
    try:
        selection = webview_window.create_file_dialog(
            dialog_type=dialog_type,
            directory=directory,
            allow_multiple=multiple,
            save_filename=filename,
            file_types=file_type_spec,
        )
    except Exception:
        return None
    if not selection:
        return []
    if isinstance(selection, str):
        return [selection]
    return [str(path) for path in selection]


def _file_dialog(
    *,
    mode: str,
    multiple: bool = False,
    **options: Any,
) -> list[str]:
    initialdir = options.get("initialdir")
    initialfile = options.get("initialfile")
    defaultextension = options.get("defaultextension")
    filetypes = options.get("filetypes")
    native = _native_file_dialog(
        mode=mode,
        multiple=multiple,
        initialdir=initialdir,
        initialfile=initialfile,
        defaultextension=defaultextension,
        filetypes=filetypes,
    )
    if native is not None:
        return native
    parent = resolve_dialog_master(_resolve_parent(options))
    payload = {
        "mode": mode,
        "multiple": multiple,
        "title": options.get("title"),
        "initialdir": str(initialdir) if initialdir is not None else None,
        "initialfile": str(initialfile) if initialfile is not None else None,
        "defaultextension": str(defaultextension)
        if defaultextension is not None
        else None,
        "filetypes": filetypes,
    }
    response = request_dialog(parent, "filedialog", payload)
    paths = response.get("paths")
    if not isinstance(paths, list):
        return []
    return [str(path) for path in paths if path]


def askopenfilename(**options: Any) -> str:
    """Open a file picker and return the selected path, or "" when cancelled."""
    paths = _file_dialog(mode="open", multiple=False, **options)
    return paths[0] if paths else ""


def askopenfilenames(**options: Any) -> tuple[str, ...]:
    """Open a multi-select file picker and return selected paths as a tuple."""
    paths = _file_dialog(mode="open", multiple=True, **options)
    return tuple(paths)


def asksaveasfilename(**options: Any) -> str:
    """Open a save dialog and return the chosen path, or "" when cancelled."""
    paths = _file_dialog(mode="save", multiple=False, **options)
    return paths[0] if paths else ""


def askdirectory(**options: Any) -> str:
    """Open a directory picker and return the chosen path, or "" when cancelled."""
    paths = _file_dialog(mode="directory", multiple=False, **options)
    return paths[0] if paths else ""
