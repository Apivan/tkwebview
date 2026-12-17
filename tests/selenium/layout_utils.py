"""Shared helpers for layout baseline Selenium tests."""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Any, cast

import pytest
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait

BASELINE_DIR = Path(__file__).resolve().parent / "baselines"
FONT_PATH = Path(__file__).resolve().parent / "fonts" / "NotoSans-Regular.ttf"


def prepare_layout_capture(driver: WebDriver, baseline_path: Path) -> None:
    """Match the recorded CSS viewport and load an offline, deterministic font.

    Chrome's window size includes browser/OS decorations, so it cannot determine
    a layout baseline's content size. Device metrics pin CSS pixels directly.
    """
    if baseline_path.exists():
        viewport = json.loads(baseline_path.read_text(encoding="utf-8"))["viewport"]
    else:
        viewport = {"width": 1258, "height": 750}
    driver.execute_cdp_cmd(
        "Emulation.setDeviceMetricsOverride",
        {**viewport, "deviceScaleFactor": 1, "mobile": False},
    )
    encoded_font = base64.b64encode(FONT_PATH.read_bytes()).decode("ascii")
    error = cast(
        "str | None",
        driver.execute_async_script(
            """
            const done = arguments[arguments.length - 1];
            const source = `url(data:font/ttf;base64,${arguments[0]})`;
            const font = new FontFace("TKV Baseline Sans", source);
            font.load().then((loaded) => {
              document.fonts.add(loaded);
              document.body.style.fontFamily = '"TKV Baseline Sans", sans-serif';
              return document.fonts.ready;
            }).then(() => done(null), (error) => done(String(error)));
            """,
            encoded_font,
        ),
    )
    assert error is None, f"Failed to load the layout test font: {error}"

    previous: dict[str, object] | None = None
    stable_samples = 0

    def layout_is_stable(_: WebDriver) -> bool:
        nonlocal previous, stable_samples
        current = snapshot_layout(driver)
        stable_samples = stable_samples + 1 if current == previous else 0
        previous = current
        return stable_samples >= 3

    WebDriverWait(driver, 10, poll_frequency=0.1).until(
        layout_is_stable, "Widget geometry did not stabilize before capture."
    )


def baseline_path_for_capture(path: Path) -> Path:
    """Use the recorded headless geometry in either Chrome launch mode.

    Captures pin the same CSS viewport and font, so browser decorations cannot
    affect layout. The older headed snapshots predate current layout behavior.
    Keep the reference filenames to avoid rewriting existing expected geometry.
    """
    return path.with_name(f"{path.stem}.headless{path.suffix}")


def _collect_layout(driver: WebDriver) -> list[dict[str, object]]:
    script = """
        const widgets = Array.from(document.querySelectorAll('.tkv-widget'));
        return widgets.map((element) => {
          const rect = element.getBoundingClientRect();
          return {
            id: element.dataset.widgetId,
            type: element.dataset.widgetType,
            rect: {
              x: rect.x,
              y: rect.y,
              width: rect.width,
              height: rect.height,
            },
          };
        });
    """
    return cast("list[dict[str, object]]", driver.execute_script(script))


def _normalize_layout(
    raw: list[dict[str, object]],
) -> dict[str, dict[str, object]]:
    normalized: dict[str, dict[str, object]] = {}
    for item in raw:
        widget_id = item.get("id")
        if not widget_id:
            continue
        rect_value = item.get("rect")
        rect: dict[str, Any] = rect_value if isinstance(rect_value, dict) else {}
        normalized[str(widget_id)] = {
            "type": str(item.get("type") or ""),
            "x": round(float(rect.get("x", 0.0)), 2),
            "y": round(float(rect.get("y", 0.0)), 2),
            "width": round(float(rect.get("width", 0.0)), 2),
            "height": round(float(rect.get("height", 0.0)), 2),
        }
    return normalized


def snapshot_layout(driver: WebDriver) -> dict[str, object]:
    viewport = driver.execute_script(
        "return {width: window.innerWidth, height: window.innerHeight};"
    )
    raw_layout = _collect_layout(driver)
    return {
        "viewport": {
            "width": int(viewport.get("width", 0)),
            "height": int(viewport.get("height", 0)),
        },
        "widgets": _normalize_layout(raw_layout),
    }


def load_baseline(path: Path, snapshot: dict[str, object]) -> dict[str, object]:
    if os.getenv("TKWEBVIEW_UPDATE_BASELINE") == "1":
        save_baseline(path, snapshot)
    if not path.exists():
        raise AssertionError(
            "Missing baseline layout. Run with TKWEBVIEW_UPDATE_BASELINE=1."
        )
    return cast("dict[str, object]", json.loads(path.read_text(encoding="utf-8")))


def save_baseline(path: Path, snapshot: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snapshot, indent=2, sort_keys=True), encoding="utf-8")


def assert_layout_matches(
    actual: dict[str, object],
    expected: dict[str, object],
) -> None:
    assert actual["viewport"] == expected["viewport"], "Layout viewport mismatch"
    actual_widgets_value = actual.get("widgets", {})
    expected_widgets_value = expected.get("widgets", {})
    actual_widgets: dict[str, dict[str, object]] = (
        actual_widgets_value if isinstance(actual_widgets_value, dict) else {}
    )
    expected_widgets: dict[str, dict[str, object]] = (
        expected_widgets_value if isinstance(expected_widgets_value, dict) else {}
    )
    assert set(actual_widgets) == set(expected_widgets)
    for widget_id, expected_entry in expected_widgets.items():
        actual_entry = actual_widgets[widget_id]
        assert actual_entry["type"] == expected_entry["type"]
        for key in ("x", "y", "width", "height"):
            assert actual_entry[key] == pytest.approx(expected_entry[key], abs=1.0), (
                f"{widget_id} {key}: {actual_entry[key]} != {expected_entry[key]}"
            )
