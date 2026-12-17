"""Selenium test for dialogs_example."""

from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def test_dialogs_example_interactions(selenium_driver, run_example) -> None:
    with run_example("dialogs_example.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)

        open_button = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-object-name='open-dialog']")
            )
        )
        open_button.click()

        dialog = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, ".tkv-toplevel[data-object-name='demo-toplevel']")
            )
        )
        close_button = dialog.find_element(
            By.CSS_SELECTOR, "[data-object-name='dialog-close']"
        )
        close_button.click()
        wait.until(
            EC.invisibility_of_element_located(
                (By.CSS_SELECTOR, ".tkv-toplevel[data-object-name='demo-toplevel']")
            )
        )

        complex_button = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-object-name='open-complex-dialog']")
            )
        )
        complex_button.click()

        complex_dialog = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, ".tkv-toplevel[data-object-name='complex-dialog']")
            )
        )
        dialog_height = int(complex_dialog.size["height"])
        dialog_width = int(complex_dialog.size["width"])
        listbox_selector = "[data-object-name='complex-list']"
        notes_selector = "[data-object-name='complex-text']"
        items_frame_selector = "[data-object-name='complex-items']"
        notes_frame_selector = "[data-object-name='complex-notes']"
        wait.until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, listbox_selector))
        )
        wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, notes_selector)))
        items_frame = wait.until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, items_frame_selector))
        )
        notes_frame = wait.until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, notes_frame_selector))
        )

        def element_height(driver: WebDriver, selector: str) -> int:
            return int(driver.find_element(By.CSS_SELECTOR, selector).size["height"])

        wait.until(lambda driver: element_height(driver, items_frame_selector) > 160)
        wait.until(lambda driver: element_height(driver, notes_frame_selector) > 140)
        items_height = items_frame.size["height"]
        notes_height = notes_frame.size["height"]

        enlarge_button = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//button[normalize-space()='Enlarge']")
            )
        )
        selenium_driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});",
            enlarge_button,
        )
        enlarge_button.click()
        wait.until(
            EC.text_to_be_present_in_element(
                (By.CSS_SELECTOR, "[data-object-name='status-label']"),
                "Complex dialog enlarged",
            )
        )

        def dialog_height_grew(driver: WebDriver) -> bool:
            dialog = driver.find_element(
                By.CSS_SELECTOR,
                ".tkv-toplevel[data-object-name='complex-dialog']",
            )
            return int(dialog.size["height"]) > dialog_height

        def dialog_width_grew(driver: WebDriver) -> bool:
            dialog = driver.find_element(
                By.CSS_SELECTOR,
                ".tkv-toplevel[data-object-name='complex-dialog']",
            )
            return int(dialog.size["width"]) > dialog_width

        wait.until(dialog_height_grew)
        wait.until(dialog_width_grew)

        wait.until(
            lambda driver: element_height(driver, items_frame_selector) > items_height
        )
        wait.until(
            lambda driver: element_height(driver, notes_frame_selector) > notes_height
        )

        complex_dialog.find_element(By.CSS_SELECTOR, ".tkv-toplevel-close").click()
        wait.until(
            EC.invisibility_of_element_located(
                (By.CSS_SELECTOR, ".tkv-toplevel[data-object-name='complex-dialog']")
            )
        )

        info_button = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-object-name='show-info']")
            )
        )
        info_button.click()

        messagebox = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".tkv-dialog"))
        )
        ok_button = messagebox.find_element(
            By.XPATH, ".//button[normalize-space()='OK']"
        )
        ok_button.click()

        wait.until(
            EC.text_to_be_present_in_element(
                (By.CSS_SELECTOR, "[data-object-name='status-label']"),
                "Messagebox result",
            )
        )
