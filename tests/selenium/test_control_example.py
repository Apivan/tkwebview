"""Selenium smoke test for control_example event bindings."""

from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def _log_contains(driver, text: str) -> bool:
    lines = driver.find_elements(
        By.CSS_SELECTOR,
        "[data-object-name^='event-log-line-']",
    )
    return any(text in line.text for line in lines)


def _dispatch_mouse_event(
    driver,
    element,
    event_type: str,
    options: dict[str, object] | None = None,
) -> None:
    driver.execute_script(
        """
        const element = arguments[0];
        const type = arguments[1];
        const options = arguments[2] || {};
        const rect = element.getBoundingClientRect();
        const baseX = rect.left + rect.width / 2;
        const baseY = rect.top + rect.height / 2;
        const event = new MouseEvent(type, Object.assign({
          bubbles: true,
          cancelable: true,
          clientX: baseX,
          clientY: baseY,
        }, options));
        element.dispatchEvent(event);
        """,
        element,
        event_type,
        options or {},
    )


def test_control_example_events(selenium_driver, run_example) -> None:
    with run_example("control_example.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)

        target = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='event-target']")
            )
        )
        label_target = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='event-target-label']")
            )
        )
        button_target = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='event-target-button']")
            )
        )
        entry = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='event-entry']")
            )
        )

        _dispatch_mouse_event(selenium_driver, target, "mouseenter")
        wait.until(lambda driver: _log_contains(driver, "<Enter>"))

        _dispatch_mouse_event(selenium_driver, target, "mousemove")
        wait.until(lambda driver: _log_contains(driver, "<Motion>"))

        _dispatch_mouse_event(selenium_driver, target, "mouseleave")
        wait.until(lambda driver: _log_contains(driver, "<Leave>"))

        target.click()
        wait.until(lambda driver: _log_contains(driver, "<Button-1>"))

        _dispatch_mouse_event(
            selenium_driver,
            label_target,
            "mousedown",
            {"button": 1},
        )
        wait.until(lambda driver: _log_contains(driver, "<Button-2>"))

        _dispatch_mouse_event(
            selenium_driver, label_target, "contextmenu", {"button": 2}
        )
        wait.until(lambda driver: _log_contains(driver, "<Button-3>"))

        _dispatch_mouse_event(
            selenium_driver,
            button_target,
            "dblclick",
            {"button": 0},
        )
        wait.until(lambda driver: _log_contains(driver, "<Double-Button-1>"))

        entry.click()
        wait.until(lambda driver: _log_contains(driver, "<FocusIn>"))
        entry.send_keys("H")
        wait.until(lambda driver: _log_contains(driver, "<Key>"))
        entry.send_keys("i", Keys.ENTER)
        wait.until(lambda driver: _log_contains(driver, "<Return>"))

        target.click()
        wait.until(lambda driver: _log_contains(driver, "<FocusOut>"))

        selenium_driver.execute_script(
            "arguments[0].style.width = '320px'; arguments[0].style.height = '100px';",
            target,
        )
        wait.until(lambda driver: _log_contains(driver, "<Configure>"))


def test_control_example_custom_event(selenium_driver, run_example) -> None:
    with run_example("control_example.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)

        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='event-custom-status']")
            )
        )
        custom_button = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//button[normalize-space()='Fire custom event']")
            )
        )

        custom_button.click()

        wait.until(
            EC.text_to_be_present_in_element(
                (By.CSS_SELECTOR, "[data-object-name='event-custom-status']"),
                "<<CustomEvent>>",
            )
        )
        wait.until(
            EC.text_to_be_present_in_element(
                (By.CSS_SELECTOR, "[data-object-name='event-custom-status']"),
                "data=Ping 1",
            )
        )
        wait.until(lambda driver: _log_contains(driver, "<<CustomEvent>>"))
        wait.until(lambda driver: _log_contains(driver, "data=Ping 1"))


def test_control_example_optionmenu_menu_mutation(selenium_driver, run_example) -> None:
    with run_example("control_example.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)

        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='dynamic-optionmenu']")
            )
        )
        swap_button = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-object-name='dynamic-optionmenu-swap']")
            )
        )
        status = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='dynamic-optionmenu-status']")
            )
        )

        def option_labels() -> list[str]:
            return [
                str(label)
                for label in selenium_driver.execute_script(
                    """
                    const select = document.querySelector(
                      "[data-object-name='dynamic-optionmenu']",
                    );
                    if (!select) {
                  return [];
                }
                return Array.from(select.options).map(
                  (option) => option.textContent || "",
                );
                """
                )
            ]

        wait.until(lambda driver: option_labels() == ["Alpha", "Beta", "Gamma"])

        swap_button.click()

        wait.until(lambda driver: option_labels() == ["Delta", "Epsilon", "Zeta"])

        selenium_driver.execute_script(
            """
            const select = document.querySelector(
              "[data-object-name='dynamic-optionmenu']",
            );
            if (!select) {
              return;
            }
            select.value = "Zeta";
            select.dispatchEvent(new Event("change", { bubbles: true }));
            """
        )

        wait.until(lambda driver: status.text.strip().endswith("Zeta"))


def test_control_example_context_menu(selenium_driver, run_example) -> None:
    with run_example("control_example.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)

        target = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='event-target']")
            )
        )
        status = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='context-menu-status']")
            )
        )

        _dispatch_mouse_event(selenium_driver, target, "contextmenu", {"button": 2})

        menu_item = wait.until(
            EC.element_to_be_clickable(
                (
                    By.XPATH,
                    "//div[contains(@class, 'tkv-menu-popup')]"
                    "//button[normalize-space()='Open details']",
                )
            )
        )
        menu_item.click()

        wait.until(lambda driver: "Context menu: Open details" in status.text)
