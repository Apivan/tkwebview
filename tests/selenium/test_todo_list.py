"""Selenium smoke test for todo_list example."""

from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def test_todo_list_crud(selenium_driver, run_example) -> None:
    with run_example("todo_list.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)
        wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//button[normalize-space()='Add']")
            )
        )

        input_field = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='text']"))
        )
        input_field.send_keys("Write selenium tests")
        selenium_driver.find_element(
            By.XPATH, "//button[normalize-space()='Add']"
        ).click()
        wait.until(
            EC.presence_of_element_located(
                (
                    By.XPATH,
                    "//label[contains(@class,'tkv-checkbutton')]"
                    "//span[normalize-space()='Write selenium tests']",
                )
            )
        )

        selenium_driver.find_element(
            By.XPATH, "//button[normalize-space()='Edit']"
        ).click()
        wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//button[normalize-space()='Save']")
            )
        )
        editors = selenium_driver.find_elements(By.CSS_SELECTOR, "input[type='text']")
        editor = editors[-1]
        editor.clear()
        editor.send_keys("Update selenium tests")
        selenium_driver.find_element(
            By.XPATH, "//button[normalize-space()='Save']"
        ).click()
        wait.until(
            EC.presence_of_element_located(
                (
                    By.XPATH,
                    "//label[contains(@class,'tkv-checkbutton')]"
                    "//span[normalize-space()='Update selenium tests']",
                )
            )
        )

        selenium_driver.find_element(
            By.XPATH, "//button[normalize-space()='Delete']"
        ).click()
        wait.until(
            EC.invisibility_of_element_located(
                (
                    By.XPATH,
                    "//label[contains(@class,'tkv-checkbutton')]"
                    "//span[normalize-space()='Update selenium tests']",
                )
            )
        )

        input_field = selenium_driver.find_elements(
            By.CSS_SELECTOR, "input[type='text']"
        )[0]
        input_field.clear()
        input_field.send_keys("Add task again")
        selenium_driver.find_element(
            By.XPATH, "//button[normalize-space()='Add']"
        ).click()
        wait.until(
            EC.presence_of_element_located(
                (
                    By.XPATH,
                    "//label[contains(@class,'tkv-checkbutton')]"
                    "//span[normalize-space()='Add task again']",
                )
            )
        )
