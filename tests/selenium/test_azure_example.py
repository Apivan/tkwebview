"""Selenium baseline test for azure_example layout."""

from __future__ import annotations

from pathlib import Path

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

BASELINE_PATH = BASELINE_DIR / "azure_example_layout.json"
ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
TARGET_SCALE_VALUE = 30.0


def _set_scale_value(driver, target_value: float) -> None:
    driver.execute_script(
        """
        const target = arguments[0];
        const scale = document.querySelector('input.tkv-scale');
        const minValue = Number(scale.dataset.tkvRangeMin ?? scale.min ?? 0);
        const maxValue = Number(scale.dataset.tkvRangeMax ?? scale.max ?? 100);
        const inverted = scale.dataset.tkvRangeInverted === 'true';
        const inputValue = inverted ? minValue + maxValue - target : target;
        scale.value = inputValue;
        scale.dispatchEvent(new Event('input', { bubbles: true }));
        """,
        target_value,
    )


def _progress_value(driver) -> float:
    progress = driver.find_element(By.CSS_SELECTOR, "progress.tkv-progressbar")
    value = progress.get_attribute("value") or 0
    return float(value)


def test_azure_example_layout(selenium_driver, run_example) -> None:
    with run_example("azure_example.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 15)
        wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//span[normalize-space()='Azure theme for ttk']")
            )
        )
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input.tkv-scale")))
        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "progress.tkv-progressbar")
            )
        )
        baseline_path = baseline_path_for_capture(BASELINE_PATH)
        prepare_layout_capture(selenium_driver, baseline_path)

        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        selenium_driver.save_screenshot(str(ARTIFACT_DIR / "azure_example.png"))

        snapshot = snapshot_layout(selenium_driver)
        baseline = load_baseline(baseline_path, snapshot)
        assert_layout_matches(snapshot, baseline)

        _set_scale_value(selenium_driver, TARGET_SCALE_VALUE)
        wait.until(
            lambda driver: abs(_progress_value(driver) - TARGET_SCALE_VALUE) <= 0.5
        )
