from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def test_constants_example_labels_and_states(selenium_driver, run_example) -> None:
    with run_example("constants_example.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)

        label_n = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='const-n']")
            )
        )
        label_nsew = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='const-nsew']")
            )
        )
        label_both = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='const-both']")
            )
        )
        label_disabled = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='const-disabled']")
            )
        )
        label_vertical = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='const-vertical']")
            )
        )

        assert label_n.text.strip() == "N=n"
        assert label_nsew.text.strip() == "NSEW=nsew"
        assert label_both.text.strip() == "BOTH=both"
        assert label_disabled.text.strip() == "DISABLED=disabled"
        assert label_vertical.text.strip() == "VERTICAL=vertical"

        disabled_entry = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='entry-disabled']")
            )
        )
        normal_entry = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='entry-normal']")
            )
        )
        assert not disabled_entry.is_enabled()
        assert disabled_entry.get_attribute("disabled") is not None
        assert normal_entry.is_enabled()
        assert normal_entry.get_attribute("disabled") is None
