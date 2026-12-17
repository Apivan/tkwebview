"""Selenium smoke test for scrolledtext_example example."""

from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def test_scrolledtext_example(selenium_driver, run_example) -> None:
    with run_example("scrolledtext_example.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)

        text_area = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "textarea.tkv-text"))
        )
        wait.until(
            lambda driver: "ScrolledText is ready."
            in (text_area.get_attribute("value") or "")
        )

        text_area.click()
        text_area.send_keys(
            "\nExtra line 1\nExtra line 2\nExtra line 3\nExtra line 4\nExtra line 5"
            "\nExtra line 6\nExtra line 7\nExtra line 8\nExtra line 9\nExtra line 10"
        )
        wait.until(
            lambda driver: "Extra line 10" in (text_area.get_attribute("value") or "")
        )

        assert text_area.get_attribute("value")
