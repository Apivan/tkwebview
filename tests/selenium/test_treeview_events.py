"""Selenium smoke test for treeview_events example."""

from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BACKLOG_FIELDSET = "//fieldset[.//legend[normalize-space()='Backlog']]"
INVENTORY_FIELDSET = "//fieldset[.//legend[normalize-space()='Inventory']]"
EVENT_FIELDSET = "//fieldset[.//legend[normalize-space()='Event Monitor']]"


def _treeview_cell_xpath(fieldset: str, row_text: str, column_index: int) -> str:
    return (
        f"{fieldset}"
        "//table[contains(@class,'tkv-treeview-table')]"
        f"//tbody//tr[td[1][normalize-space()='{row_text}']]"
        f"//td[{column_index}]"
    )


def _event_value_xpath(label: str) -> str:
    return (
        f"{EVENT_FIELDSET}"
        f"//span[normalize-space()='{label}']/following-sibling::span[1]"
    )


def _scroll_into_view(driver, element) -> None:
    driver.execute_script(
        "arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});",
        element,
    )


def _dispatch_click(driver, element, event_type: str) -> None:
    driver.execute_script(
        """
        const element = arguments[0];
        const eventType = arguments[1];
        if (eventType === "click") {
          element.click();
          return;
        }
        const rect = element.getBoundingClientRect();
        const eventInit = {
          bubbles: true,
          cancelable: true,
          view: window,
          button: 0,
          buttons: 1,
          clientX: rect.left + rect.width / 2,
          clientY: rect.top + rect.height / 2,
        };
        element.dispatchEvent(new MouseEvent(eventType, eventInit));
        """,
        element,
        event_type,
    )


def test_treeview_events_clicks(selenium_driver, run_example) -> None:
    with run_example("treeview_events.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 12)
        wait.until(
            EC.presence_of_element_located(
                (
                    By.XPATH,
                    "//span[normalize-space()='Treeview click + double-click events']",
                )
            )
        )

        click_label = (By.XPATH, _event_value_xpath("Last click"))
        selection_label = (By.XPATH, _event_value_xpath("Selection"))
        dblclick_label = (By.XPATH, _event_value_xpath("Last double-click"))

        backlog_row = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, _treeview_cell_xpath(BACKLOG_FIELDSET, "Order Intake", 1))
            )
        )
        _scroll_into_view(selenium_driver, backlog_row)
        _dispatch_click(selenium_driver, backlog_row, "click")
        wait.until(EC.text_to_be_present_in_element(click_label, "row=T-1001"))
        wait.until(EC.text_to_be_present_in_element(click_label, "value=Order Intake"))
        wait.until(EC.text_to_be_present_in_element(selection_label, "T-1001"))

        backlog_owner = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, _treeview_cell_xpath(BACKLOG_FIELDSET, "Order Intake", 3))
            )
        )
        _scroll_into_view(selenium_driver, backlog_owner)
        _dispatch_click(selenium_driver, backlog_owner, "click")
        wait.until(EC.text_to_be_present_in_element(click_label, "col=owner"))
        wait.until(EC.text_to_be_present_in_element(click_label, "value=Kim"))

        inventory_row = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, _treeview_cell_xpath(INVENTORY_FIELDSET, "Mesh Router", 1))
            )
        )
        _scroll_into_view(selenium_driver, inventory_row)
        _dispatch_click(selenium_driver, inventory_row, "dblclick")
        wait.until(EC.text_to_be_present_in_element(dblclick_label, "row=SKU-201"))
        wait.until(
            EC.text_to_be_present_in_element(dblclick_label, "value=Mesh Router")
        )
