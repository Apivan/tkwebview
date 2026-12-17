"""Selenium smoke test for listbox_example example."""

from __future__ import annotations

from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait


def _listbox_has_option(element, text: str) -> bool:
    try:
        options = element.find_elements(By.TAG_NAME, "option")
    except StaleElementReferenceException:
        return False
    for option in options:
        try:
            if option.text.strip() == text:
                return True
        except StaleElementReferenceException:
            return False
    return False


def test_listbox_example_selection(selenium_driver, run_example) -> None:
    with run_example("listbox_example.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)
        wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//span[normalize-space()='Listbox selection playground']")
            )
        )

        backlog = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='listbox-backlog']")
            )
        )
        selection_label = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='listbox-backlog-selection']")
            )
        )
        Select(backlog).select_by_visible_text("Onboard accounts")
        wait.until(lambda driver: "Onboard accounts" in selection_label.text)

        entry = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='listbox-new-item']")
            )
        )
        entry.clear()
        entry.send_keys("Follow up review")
        selenium_driver.find_element(
            By.XPATH, "//button[normalize-space()='Add item']"
        ).click()
        wait.until(lambda driver: _listbox_has_option(backlog, "Follow up review"))

        selenium_driver.find_element(
            By.XPATH, "//button[normalize-space()='Move to queue']"
        ).click()
        queue = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='listbox-queue']")
            )
        )
        wait.until(lambda driver: _listbox_has_option(queue, "Onboard accounts"))
        wait.until(lambda driver: not _listbox_has_option(backlog, "Onboard accounts"))
