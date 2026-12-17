"""Selenium checks for widget compatibility helpers."""

from __future__ import annotations

import re
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def test_widget_features(selenium_driver, run_example) -> None:
    with run_example("widget_features.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)

        after_label = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='after-status']")
            )
        )
        wait.until(lambda driver: after_label.text.strip() == "after fired")

        cancel_label = selenium_driver.find_element(
            By.CSS_SELECTOR,
            "[data-object-name='after-cancel-status']",
        )
        wait.until(lambda driver: cancel_label.text.strip() == "cancelled")
        time.sleep(0.3)
        assert cancel_label.text.strip() == "cancelled"

        bind_button = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-object-name='bind-button']")
            )
        )
        bind_status = selenium_driver.find_element(
            By.CSS_SELECTOR,
            "[data-object-name='bind-status']",
        )

        bind_button.click()
        wait.until(
            lambda driver: "primary=1" in bind_status.text
            and "extra=1" in bind_status.text
        )

        bind_button.click()
        wait.until(
            lambda driver: "primary=2" in bind_status.text
            and "extra=1" in bind_status.text
        )

        grid_info = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='grid-info']")
            )
        )
        wait.until(lambda driver: "removed" in grid_info.text)
        assert "row=None" in grid_info.text
        assert "column=None" in grid_info.text
        assert "sticky=None" in grid_info.text

        winfo_status = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='winfo-status']")
            )
        )
        wait.until(lambda driver: "width=" in winfo_status.text)
        match = re.search(r"width=(\d+)\s+height=(\d+)", winfo_status.text)
        assert match is not None
        width = int(match.group(1))
        height = int(match.group(2))
        assert width > 0
        assert height > 0

        focus_status = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='focus-status']")
            )
        )
        wait.until(lambda driver: focus_status.text.strip() == "focus in")

        text_widget = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='text-widget']")
            )
        )
        wait.until(
            lambda driver: text_widget.get_attribute("value")
            == "First line\nSecond line\nThird line"
        )
        assert text_widget.get_property("disabled") is True
