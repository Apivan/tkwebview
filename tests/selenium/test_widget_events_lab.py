"""Selenium smoke test for the widget events lab example."""

from __future__ import annotations

from collections.abc import Callable

from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

SELECTOR_CSS = "[data-object-name='widget-select']"
LOG_CSS = "[data-object-name='event-log']"
AREA_CSS = "[data-object-name='test-area']"
SUBJECT_CSS = "[data-object-name='lab-subject']"
WINDOW_CSS = ".tkv-toplevel[data-object-name='lab-window']"


def _log_value(driver) -> str:
    element = driver.find_element(By.CSS_SELECTOR, LOG_CSS)
    return element.get_attribute("value") or ""


def _wait_log(driver, wait, needle: str) -> None:
    wait.until(lambda d: needle in _log_value(d))


def _scroll_into_view(driver, element) -> None:
    driver.execute_script(
        "arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});",
        element,
    )


def _dispatch_click(driver, element) -> None:
    driver.execute_script("arguments[0].click();", element)


def _subject(driver, wait):
    return wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, SUBJECT_CSS)))


def _text_button(driver, wait, label: str):
    return wait.until(
        EC.element_to_be_clickable((By.XPATH, f"//button[normalize-space()='{label}']"))
    )


def _select_widget(driver, wait, select: Select, name: str) -> None:
    area = driver.find_element(By.CSS_SELECTOR, AREA_CSS)
    current = area.find_element(By.XPATH, "./*")
    select.select_by_visible_text(name)
    wait.until(EC.staleness_of(current))
    _wait_log(driver, wait, f"Created {name}")


def _interact_button(driver, wait) -> None:
    button = _subject(driver, wait)
    _scroll_into_view(driver, button)
    button.click()
    _wait_log(driver, wait, "Button <Button-1>")
    _wait_log(driver, wait, "Button command fired")


def _interact_canvas(driver, wait) -> None:
    canvas = _subject(driver, wait)
    _scroll_into_view(driver, canvas)
    canvas.click()
    _wait_log(driver, wait, "Canvas <Button-1>")


def _interact_checkbutton(driver, wait) -> None:
    check = _subject(driver, wait)
    _scroll_into_view(driver, check)
    check.click()
    _wait_log(driver, wait, "Checkbutton toggled -> True")


def _interact_combobox(driver, wait) -> None:
    combo = _subject(driver, wait)
    Select(combo).select_by_visible_text("Beta")
    _wait_log(driver, wait, "Combobox selected -> Beta")


def _interact_entry(driver, wait) -> None:
    entry = _subject(driver, wait)
    _scroll_into_view(driver, entry)
    entry.click()
    entry.send_keys("hello")
    entry.send_keys(Keys.ENTER)
    _wait_log(driver, wait, "Entry <Return> -> hello")


def _interact_frame(driver, wait) -> None:
    frame = _subject(driver, wait)
    _scroll_into_view(driver, frame)
    ActionChains(driver).move_to_element(frame).perform()
    _wait_log(driver, wait, "Frame <Enter>")
    frame.click()
    _wait_log(driver, wait, "Frame <Button-1>")


def _interact_label(driver, wait) -> None:
    label = _subject(driver, wait)
    _scroll_into_view(driver, label)
    label.click()
    _wait_log(driver, wait, "Label <Button-1>")


def _interact_labelframe(driver, wait) -> None:
    group = _subject(driver, wait)
    _scroll_into_view(driver, group)
    group.find_element(By.XPATH, ".//button[normalize-space()='Inside group']").click()
    _wait_log(driver, wait, "LabelFrame inner button fired")


def _interact_listbox(driver, wait) -> None:
    listbox = _subject(driver, wait)
    Select(listbox).select_by_visible_text("Green")
    _wait_log(driver, wait, "Listbox selected -> ['Green']")


def _interact_matplotlib(driver, wait) -> None:
    redraw = _text_button(driver, wait, "Redraw")
    _scroll_into_view(driver, redraw)
    redraw.click()
    _wait_log(driver, wait, "Matplotlib redraw")


def _interact_menubutton(driver, wait) -> None:
    menubutton = _subject(driver, wait)
    _scroll_into_view(driver, menubutton)
    menubutton.find_element(By.TAG_NAME, "summary").click()
    menubutton.find_element(
        By.XPATH, ".//button[normalize-space()='Save file']"
    ).click()
    _wait_log(driver, wait, "Menu item chosen -> Save file")


def _interact_notebook(driver, wait) -> None:
    notebook = _subject(driver, wait)
    _scroll_into_view(driver, notebook)
    notebook.find_element(By.XPATH, ".//button[normalize-space()='Two']").click()
    _wait_log(driver, wait, "Notebook tab changed")


def _interact_optionmenu(driver, wait) -> None:
    menu = _subject(driver, wait)
    Select(menu).select_by_visible_text("Blue")
    _wait_log(driver, wait, "OptionMenu chosen -> Blue")


def _interact_panedwindow(driver, wait) -> None:
    paned = _subject(driver, wait)
    _scroll_into_view(driver, paned)
    paned.find_element(By.XPATH, ".//span[normalize-space()='Left pane']").click()
    _wait_log(driver, wait, "PanedWindow <Button-1>")


def _interact_progressbar(driver, wait) -> None:
    _subject(driver, wait)
    advance = _text_button(driver, wait, "Advance")
    _scroll_into_view(driver, advance)
    advance.click()
    advance.click()
    _wait_log(driver, wait, "Progressbar value -> 50")
    _wait_log(driver, wait, "Progressbar value -> 75")


def _interact_radiobutton(driver, wait) -> None:
    green = wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, "[data-object-name='lab-radio-green']")
        )
    )
    _scroll_into_view(driver, green)
    green.click()
    _wait_log(driver, wait, "Radiobutton chosen -> Green")


def _interact_scale(driver, wait) -> None:
    scale = _subject(driver, wait)
    _scroll_into_view(driver, scale)
    scale.click()
    _wait_log(driver, wait, "Scale value -> ")


def _interact_scrollbar(driver, wait) -> None:
    _subject(driver, wait)
    button = _text_button(driver, wait, "Scroll down")
    _scroll_into_view(driver, button)
    button.click()
    _wait_log(driver, wait, "Scrollbar sync -> (")


def _interact_separator(driver, wait) -> None:
    separator = _subject(driver, wait)
    _scroll_into_view(driver, separator)
    _dispatch_click(driver, separator)
    _wait_log(driver, wait, "Separator <Button-1>")


def _interact_sizegrip(driver, wait) -> None:
    grip = _subject(driver, wait)
    _scroll_into_view(driver, grip)
    _dispatch_click(driver, grip)
    _wait_log(driver, wait, "Sizegrip <Button-1>")


def _interact_spinbox(driver, wait) -> None:
    spin = _subject(driver, wait)
    _scroll_into_view(driver, spin)
    spin.click()
    spin.send_keys("25")
    _wait_log(driver, wait, "Spinbox value -> ")


def _interact_text(driver, wait) -> None:
    text = _subject(driver, wait)
    _scroll_into_view(driver, text)
    text.click()
    _wait_log(driver, wait, "Text <Button-1>")
    text.send_keys("abc")
    _wait_log(driver, wait, "Text <Key>")


def _interact_toplevel(driver, wait) -> None:
    open_button = _subject(driver, wait)
    _scroll_into_view(driver, open_button)
    open_button.click()
    window = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, WINDOW_CSS)))
    _wait_log(driver, wait, "Toplevel opened")
    window.find_element(By.XPATH, ".//button[normalize-space()='Close window']").click()
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, WINDOW_CSS)))
    _wait_log(driver, wait, "Toplevel closed")


def _interact_treeview(driver, wait) -> None:
    tree = _subject(driver, wait)
    _scroll_into_view(driver, tree)
    cell = tree.find_element(
        By.XPATH,
        ".//table[contains(@class,'tkv-treeview-table')]"
        "//tbody//tr[td[1][normalize-space()='T-1002']]//td[1]",
    )
    cell.click()
    _wait_log(driver, wait, "Treeview selected ->")
    _wait_log(driver, wait, "T-1002")


INTERACTIONS: dict[str, Callable[..., None]] = {
    "Button": _interact_button,
    "Canvas": _interact_canvas,
    "Checkbutton": _interact_checkbutton,
    "Combobox": _interact_combobox,
    "Entry": _interact_entry,
    "Frame": _interact_frame,
    "Label": _interact_label,
    "LabelFrame": _interact_labelframe,
    "Listbox": _interact_listbox,
    "Matplotlib": _interact_matplotlib,
    "Menubutton": _interact_menubutton,
    "Notebook": _interact_notebook,
    "OptionMenu": _interact_optionmenu,
    "PanedWindow": _interact_panedwindow,
    "Progressbar": _interact_progressbar,
    "Radiobutton": _interact_radiobutton,
    "Scale": _interact_scale,
    "Scrollbar": _interact_scrollbar,
    "Separator": _interact_separator,
    "Sizegrip": _interact_sizegrip,
    "Spinbox": _interact_spinbox,
    "Text": _interact_text,
    "Toplevel": _interact_toplevel,
    "Treeview": _interact_treeview,
}


def test_widget_events_lab(selenium_driver, run_example) -> None:
    with run_example("widget_events_lab.py") as url:
        driver = selenium_driver
        driver.get(url)
        wait = WebDriverWait(driver, 20)

        selector = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, SELECTOR_CSS))
        )
        _wait_log(driver, wait, "Created Button")

        select = Select(selector)
        names = [option.text for option in select.options]
        assert len(names) >= 20, f"unexpected option list: {names}"

        # "Button" is created at startup and already selected; re-selecting it
        # would fire no change event, so interact with it directly instead.
        first_handler = INTERACTIONS.get(names[0])
        if first_handler is not None:
            first_handler(driver, wait)
        previous = names[0]
        for name in names[1:]:
            _select_widget(driver, wait, select, name)
            _wait_log(driver, wait, f"Removed {previous}")
            handler = INTERACTIONS.get(name)
            if handler is not None:
                handler(driver, wait)
            previous = name
