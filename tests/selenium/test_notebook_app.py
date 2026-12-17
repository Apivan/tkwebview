"""Selenium smoke test for notebook_app example."""

from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

TARGET_SCALE_VALUE = 80.0


def _visible_element(elements):
    for element in elements:
        if element.is_displayed():
            return element
    raise AssertionError("No visible element found.")


def _set_scale_value(driver, scale, target_value: float) -> None:
    driver.execute_script(
        """
        const scale = arguments[0];
        const target = arguments[1];
        const minValue = Number(scale.dataset.tkvRangeMin ?? scale.min ?? 0);
        const maxValue = Number(scale.dataset.tkvRangeMax ?? scale.max ?? 100);
        const inverted = scale.dataset.tkvRangeInverted === 'true';
        const inputValue = inverted ? minValue + maxValue - target : target;
        scale.value = inputValue;
        scale.dispatchEvent(new Event('input', { bubbles: true }));
        """,
        scale,
        target_value,
    )


def _visible_label_text(driver: WebDriver) -> str:
    labels = driver.find_elements(By.CSS_SELECTOR, "span.tkv-label")
    for label in labels:
        if label.is_displayed() and "Scale:" in label.text:
            return label.text
    return ""


def _progress_value(driver) -> float:
    progress = _visible_element(
        driver.find_elements(By.CSS_SELECTOR, "progress.tkv-progressbar")
    )
    value = progress.get_attribute("value") or 0
    return float(value)


def _status_label_text(driver: WebDriver) -> str:
    labels = driver.find_elements(By.CSS_SELECTOR, "span.tkv-label")
    for label in labels:
        if label.is_displayed() and label.text.startswith("Notebook tabs:"):
            return label.text
    return ""


def _click_tab(driver, label: str) -> None:
    tab_button = driver.find_element(
        By.XPATH,
        "//div[contains(@class,'tkv-notebook-tabs')]"
        f"//button[normalize-space()='{label}']",
    )
    tab_button.click()


def test_notebook_app_interactions(selenium_driver, run_example) -> None:
    with run_example("notebook_app.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 12)
        wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//button[normalize-space()='Add Tab']")
            )
        )

        selenium_driver.find_element(
            By.XPATH, "//button[normalize-space()='Add Tab']"
        ).click()
        wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//button[normalize-space()='Added Tab 3']")
            )
        )
        wait.until(lambda driver: "Notebook tabs: 3" in _status_label_text(driver))

        scale = _visible_element(
            selenium_driver.find_elements(By.CSS_SELECTOR, "input.tkv-scale")
        )
        _set_scale_value(selenium_driver, scale, TARGET_SCALE_VALUE)

        wait.until(
            lambda driver: abs(_progress_value(driver) - TARGET_SCALE_VALUE) <= 0.5
        )
        wait.until(
            lambda driver: f"Scale: {TARGET_SCALE_VALUE:.0f}"
            in _visible_label_text(driver)
        )

        _click_tab(selenium_driver, "Checkboxes")
        wait.until(lambda driver: "Tab 2 Scale" in _visible_label_text(driver))
        wait.until(
            lambda driver: "Active: 1 (Checkboxes)" in _status_label_text(driver)
        )

        _click_tab(selenium_driver, "Button")
        wait.until(
            lambda driver: f"Tab 1 Scale: {TARGET_SCALE_VALUE:.0f}"
            in _visible_label_text(driver)
        )
        wait.until(lambda driver: "Active: 0 (Button)" in _status_label_text(driver))
        wait.until(
            lambda driver: abs(_progress_value(driver) - TARGET_SCALE_VALUE) <= 0.5
        )
