"""Selenium layout baselines for frame/panedwindow demos."""

from __future__ import annotations

from pathlib import Path

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from tests.selenium.layout_utils import (
    BASELINE_DIR,
    assert_layout_matches,
    baseline_path_for_capture,
    load_baseline,
    prepare_layout_capture,
    snapshot_layout,
)

ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"

LAYOUT_CASES = [
    pytest.param(
        "grid_frame.py",
        "grid_frame_layout.json",
        (
            By.XPATH,
            "//span[normalize-space()='Frame.grid sticky and span examples']",
        ),
        "grid_frame.png",
        id="grid_frame",
    ),
    pytest.param(
        "grid_uneven.py",
        "grid_uneven_layout.json",
        (
            By.XPATH,
            "//span[normalize-space()='Frame.grid weight examples']",
        ),
        "grid_uneven.png",
        id="grid_uneven",
    ),
    pytest.param(
        "pack_frame.py",
        "pack_frame_layout.json",
        (By.XPATH, "//span[normalize-space()='Frame.pack examples']"),
        "pack_frame.png",
        id="pack_frame",
    ),
    pytest.param(
        "panedwindow_debug_vertical.py",
        "panedwindow_debug_vertical_layout.json",
        (By.XPATH, "//span[normalize-space()='Top pane']"),
        "panedwindow_debug_vertical.png",
        id="panedwindow_debug_vertical",
    ),
    pytest.param(
        "panedwindow_debug.py",
        "panedwindow_debug_layout.json",
        (By.XPATH, "//span[normalize-space()='Items']"),
        "panedwindow_debug.png",
        id="panedwindow_debug",
    ),
]


@pytest.mark.parametrize(
    ("script_name", "baseline_name", "wait_locator", "screenshot_name"),
    LAYOUT_CASES,
)
def test_layout_baseline(
    selenium_driver,
    run_example,
    script_name: str,
    baseline_name: str,
    wait_locator: tuple[str, str],
    screenshot_name: str,
) -> None:
    with run_example(script_name) as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 15)
        wait.until(EC.presence_of_element_located(wait_locator))
        baseline_path = baseline_path_for_capture(BASELINE_DIR / baseline_name)
        prepare_layout_capture(selenium_driver, baseline_path)

        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        selenium_driver.save_screenshot(str(ARTIFACT_DIR / screenshot_name))

        snapshot = snapshot_layout(selenium_driver)
        baseline = load_baseline(baseline_path, snapshot)
        assert_layout_matches(snapshot, baseline)
