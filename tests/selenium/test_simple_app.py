"""Selenium smoke test for simple_app example."""

from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def test_simple_app_interactions(selenium_driver, run_example) -> None:
    with run_example("simple_app.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)
        wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//button[normalize-space()='Greet']")
            )
        )

        entry = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='text']"))
        )
        entry.clear()
        entry.send_keys("Bob")
        assert entry.get_attribute("value") == "Bob"

        selenium_driver.find_element(
            By.XPATH, "//button[normalize-space()='Greet']"
        ).click()

        label = wait.until(
            EC.presence_of_element_located(
                (
                    By.XPATH,
                    "//label[contains(@class,'tkv-checkbutton')]"
                    "[.//span[normalize-space()='Subscribe']]",
                )
            )
        )
        checkbox = label.find_element(By.CSS_SELECTOR, "input[type='checkbox']")
        checkbox.click()
        assert checkbox.is_selected()
