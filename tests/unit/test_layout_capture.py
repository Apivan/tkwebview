"""Verify deterministic capture setup without starting Chrome."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from tests.selenium import layout_utils


def test_capture_pins_recorded_viewport_and_waits_for_stable_layout(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / "layout.headless.json"
    path.write_text(
        json.dumps({"viewport": {"width": 900, "height": 600}}), encoding="utf-8"
    )
    driver = MagicMock()
    driver.execute_async_script.return_value = None
    snapshots = iter([{"x": 1}, {"x": 2}, {"x": 2}, {"x": 2}, {"x": 2}])
    snapshot = MagicMock(side_effect=lambda _: next(snapshots))
    monkeypatch.setattr(layout_utils, "snapshot_layout", snapshot)

    def wait_until(condition, message: str) -> None:
        for expected in [False, False, False, False, True]:
            assert condition(driver) is expected

    wait = MagicMock()
    wait.return_value.until.side_effect = wait_until
    monkeypatch.setattr(layout_utils, "WebDriverWait", wait)
    layout_utils.prepare_layout_capture(driver, path)

    driver.execute_cdp_cmd.assert_called_once_with(
        "Emulation.setDeviceMetricsOverride",
        {"width": 900, "height": 600, "deviceScaleFactor": 1, "mobile": False},
    )
    assert snapshot.call_count == 5
    font_argument = driver.execute_async_script.call_args.args[1]
    assert base64.b64decode(font_argument) == layout_utils.FONT_PATH.read_bytes()


def test_capture_reports_font_loading_failure(tmp_path: Path) -> None:
    driver = MagicMock()
    driver.execute_async_script.return_value = "Invalid font"
    with pytest.raises(AssertionError, match="Failed to load.*Invalid font"):
        layout_utils.prepare_layout_capture(driver, tmp_path / "new.headless.json")
    assert driver.execute_cdp_cmd.call_args.args[1]["width"] == 1258


def test_capture_uses_one_reference_for_both_browser_modes() -> None:
    assert layout_utils.baseline_path_for_capture(Path("grid_layout.json")) == Path(
        "grid_layout.headless.json"
    )


def test_layout_comparison_rejects_viewport_mismatch() -> None:
    with pytest.raises(AssertionError, match="Layout viewport mismatch"):
        layout_utils.assert_layout_matches(
            {"viewport": {"width": 900, "height": 600}, "widgets": {}},
            {"viewport": {"width": 901, "height": 600}, "widgets": {}},
        )


def test_bundled_font_matches_baseline_fixture() -> None:
    assert hashlib.sha256(layout_utils.FONT_PATH.read_bytes()).hexdigest() == (
        "380104e448c8550b836d42e5f287312c8835d87234370c7cb0eff4408324a3ac"
    )
