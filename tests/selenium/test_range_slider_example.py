"""Selenium smoke test for range_slider_example presets."""

from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def test_range_slider_example_presets(selenium_driver, run_example) -> None:
    with run_example("range_slider_example.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)

        label = wait.until(
            EC.presence_of_element_located(
                (
                    By.CSS_SELECTOR,
                    "[data-object-name='range-slider-horizontal-values']",
                )
            )
        )
        preset = wait.until(
            EC.element_to_be_clickable(
                (
                    By.CSS_SELECTOR,
                    "[data-object-name='range-slider-horizontal-preset']",
                )
            )
        )

        initial_text = label.text
        preset.click()
        wait.until(lambda driver: label.text != initial_text)
        wait.until(lambda driver: label.text.strip().endswith("25.0 - 75.0"))
