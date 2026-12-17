"""Run all examples in parallel for TkWebview and Tkinter."""

from __future__ import annotations

import logging
import multiprocessing as mp
import runpy
import sys
import time
from collections.abc import Iterable, Sequence
from pathlib import Path

LOGGER = logging.getLogger(__name__)

EXAMPLE_DIR = Path(__file__).resolve().parent
REPO_ROOT = EXAMPLE_DIR.parent
MODE_ARGS = {
    "tkwebview": ["--no-use-tkinter"],
    "tkinter": ["--use-tkinter"],
}
EXAMPLE_FILES = [
    # "simple_app.py",
    # "todo_list.py",
    # "grid_frame.py",
    # "pack_frame.py",
    # "place_frame.py",
    # "control_example.py",
    # "target_example.py",
    #   "notebook_app.py",
    # "azure_example.py",
    # "grid_2x2_surprise.py",
    # "panedwindow_debug_vertical.py",
    # "matplotlib_webview_grid.py",
    # "layout_forget.py",
    # "treeview_events.py",
    # "layout_example.py",
    # "canvas_example.py",
    # "photoimage_gallery.py"
    # "highcharts_spider_grid.py"
    # "dialogs_example.py"
    # "constants_example.py"
    # "widget_features.py"
    # "matplotlib_webview_sizes.py"
    # "grid_uneven.py"
    # "listbox_example.py"
    # "combobox_event_example.py"
    # "range_slider_example.py"
    "dialogs_example.py"
]


def _ensure_repo_root() -> None:
    root = str(REPO_ROOT)
    if root not in sys.path:
        sys.path.insert(0, root)


def _discover_examples() -> list[Path]:
    examples = [EXAMPLE_DIR / name for name in EXAMPLE_FILES]
    missing = [path.name for path in examples if not path.exists()]
    if missing:
        LOGGER.warning("Missing example files: %s", ", ".join(missing))
    return [path for path in examples if path.exists()]


def _run_example(path: str, argv: Sequence[str]) -> None:
    _ensure_repo_root()
    sys.argv = [path, *argv]
    runpy.run_path(path, run_name="__main__")


def _shutdown_processes(processes: Iterable[mp.Process]) -> None:
    for process in processes:
        if process.is_alive():
            process.terminate()
    for process in processes:
        process.join(timeout=2)


def main() -> None:
    processes: list[mp.Process] = []
    for example in _discover_examples():
        for mode, argv in MODE_ARGS.items():
            name = f"{example.stem}:{mode}"
            process = mp.Process(
                target=_run_example,
                args=(str(example), argv),
                name=name,
            )
            try:
                process.start()
            except Exception:
                LOGGER.exception("Failed to start %s", name)
                continue
            processes.append(process)

    try:
        while any(process.is_alive() for process in processes):
            time.sleep(0.25)
    except KeyboardInterrupt:
        LOGGER.warning("Stopping example processes")
    finally:
        _shutdown_processes(processes)


if __name__ == "__main__":
    main()
