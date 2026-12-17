"""Selenium state test for layout_forget example."""

from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

GRID_FIELDSET = "//fieldset[.//legend[normalize-space()='Grid forget']]"
PACK_FIELDSET = "//fieldset[.//legend[normalize-space()='Pack forget']]"


def _checkbox_xpath(fieldset: str, label: str) -> str:
    return (
        f"{fieldset}"
        "//label[contains(@class,'tkv-checkbutton')]"
        f"[.//span[normalize-space()='{label}']]"
        "//input[@type='checkbox']"
    )


def _state_xpath(fieldset: str) -> str:
    return f"{fieldset}//span[starts-with(normalize-space(),'State:')]"


def test_layout_forget_state_retention(selenium_driver, run_example) -> None:
    with run_example("layout_forget.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 12)
        wait.until(
            EC.presence_of_element_located(
                (
                    By.XPATH,
                    "//legend[normalize-space()='Grid forget']",
                )
            )
        )

        grid_show = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, _checkbox_xpath(GRID_FIELDSET, "Show widget"))
            )
        )
        grid_remember_locator = (
            By.XPATH,
            _checkbox_xpath(GRID_FIELDSET, "Remember me (grid)"),
        )
        grid_remember = wait.until(
            EC.presence_of_element_located(grid_remember_locator)
        )
        assert not grid_remember.is_selected()

        grid_remember.click()
        wait.until(
            EC.element_located_selection_state_to_be(grid_remember_locator, True)
        )
        wait.until(
            EC.text_to_be_present_in_element(
                (By.XPATH, _state_xpath(GRID_FIELDSET)),
                "State: checked",
            )
        )

        grid_show.click()
        wait.until(EC.invisibility_of_element_located(grid_remember_locator))
        grid_show.click()
        grid_remember = wait.until(
            EC.presence_of_element_located(grid_remember_locator)
        )
        assert grid_remember.is_selected()

        pack_show = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, _checkbox_xpath(PACK_FIELDSET, "Show widget"))
            )
        )
        pack_remember_locator = (
            By.XPATH,
            _checkbox_xpath(PACK_FIELDSET, "Remember me (pack)"),
        )
        pack_remember = wait.until(
            EC.presence_of_element_located(pack_remember_locator)
        )
        assert pack_remember.is_selected()

        pack_remember.click()
        wait.until(
            EC.element_located_selection_state_to_be(pack_remember_locator, False)
        )
        wait.until(
            EC.text_to_be_present_in_element(
                (By.XPATH, _state_xpath(PACK_FIELDSET)),
                "State: unchecked",
            )
        )

        pack_show.click()
        wait.until(EC.invisibility_of_element_located(pack_remember_locator))
        pack_show.click()
        pack_remember = wait.until(
            EC.presence_of_element_located(pack_remember_locator)
        )
        assert not pack_remember.is_selected()
