"""Selenium test for matplotlib_webview_grid interactions."""

from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

PLOT_CANVAS = "[data-object-name='plot-canvas']"
RECT_X_SLIDER = "[data-object-name='rect-x']"
RECT_Y_SLIDER = "[data-object-name='rect-y']"
CIRCLE_X_SLIDER = "[data-object-name='circle-x']"
CIRCLE_Y_SLIDER = "[data-object-name='circle-y']"
RECT_X_VALUE = "[data-object-name='rect-x-value']"
RECT_Y_VALUE = "[data-object-name='rect-y-value']"
CIRCLE_X_VALUE = "[data-object-name='circle-x-value']"
CIRCLE_Y_VALUE = "[data-object-name='circle-y-value']"
CROSSHAIR_X_VALUE = "[data-object-name='crosshair-x-value']"
CROSSHAIR_Y_VALUE = "[data-object-name='crosshair-y-value']"
CANVAS_AFTER_VALUE = "[data-object-name='canvas-after-value']"
DEBOUNCED_VALUE = "[data-object-name='debounced-value']"


def _parse_float(text: str) -> float | None:
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def _parse_pair(text: str) -> tuple[float, float] | None:
    if not text:
        return None
    parts = [part.strip() for part in text.split(",")]
    if len(parts) != 2:
        return None
    x_value = _parse_float(parts[0])
    y_value = _parse_float(parts[1])
    if x_value is None or y_value is None:
        return None
    return (x_value, y_value)


def _slider_value(slider: WebElement) -> float:
    return float(slider.get_attribute("value") or 0.0)


def _drag_slider_to_ratio(driver, slider, ratio: float) -> None:
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", slider)
    rect = slider.rect
    width = float(rect.get("width", 0))
    height = float(rect.get("height", 0))
    if width <= 1 or height <= 1:
        return
    safe_ratio = min(max(ratio, 0.05), 0.95)
    driver.execute_script(
        """
        const slider = arguments[0];
        const ratio = arguments[1];
        const rect = slider.getBoundingClientRect();
        if (!rect.width || !rect.height) {
          return;
        }
        const minValue = Number(slider.min || 0);
        const maxValue = Number(slider.max || 1);
        const value = minValue + (maxValue - minValue) * ratio;
        const clientX = rect.left + rect.width * ratio;
        const clientY = rect.top + rect.height / 2;
        const options = {
          bubbles: true,
          cancelable: true,
          clientX,
          clientY,
          buttons: 1,
        };
        slider.dispatchEvent(new MouseEvent("mousedown", options));
        slider.value = value;
        slider.dispatchEvent(new Event("input", { bubbles: true }));
        slider.dispatchEvent(new MouseEvent("mousemove", options));
        slider.dispatchEvent(new MouseEvent("mouseup", options));
        slider.dispatchEvent(new Event("change", { bubbles: true }));
        """,
        slider,
        safe_ratio,
    )


def _wait_for_readout_match(
    wait: WebDriverWait,
    selector: str,
    target: float,
    tolerance: float = 0.15,
) -> float:
    def _matches(driver: WebDriver) -> float | None:
        text = driver.find_element(By.CSS_SELECTOR, selector).text.strip()
        value = _parse_float(text)
        if value is None:
            return None
        if abs(value - target) <= tolerance:
            return value
        return None

    matched = wait.until(_matches)
    if matched is None:
        raise AssertionError(f"Slider readout {selector!r} never matched {target}")
    return matched


def _wait_for_crosshair_change(
    wait: WebDriverWait,
    previous: tuple[float, float] | None,
) -> tuple[float, float]:
    def _read(driver: WebDriver) -> tuple[float, float] | None:
        x_text = driver.find_element(By.CSS_SELECTOR, CROSSHAIR_X_VALUE).text.strip()
        y_text = driver.find_element(By.CSS_SELECTOR, CROSSHAIR_Y_VALUE).text.strip()
        x_value = _parse_float(x_text)
        y_value = _parse_float(y_text)
        if x_value is None or y_value is None:
            return None
        if previous is None:
            return (x_value, y_value)
        if abs(x_value - previous[0]) < 0.01 and abs(y_value - previous[1]) < 0.01:
            return None
        return (x_value, y_value)

    changed = wait.until(_read)
    if changed is None:
        raise AssertionError("Crosshair values never changed")
    return changed


def _wait_for_debounced_match(
    wait: WebDriverWait,
    tolerance: float = 0.15,
) -> tuple[float, float]:
    def _read(driver: WebDriver) -> tuple[float, float] | None:
        element = driver.find_element(By.CSS_SELECTOR, DEBOUNCED_VALUE)
        text = (element.get_attribute("textContent") or element.text or "").strip()
        parsed = _parse_pair(text)
        if parsed is None:
            return None
        target_x_text = driver.find_element(
            By.CSS_SELECTOR, CROSSHAIR_X_VALUE
        ).text.strip()
        target_y_text = driver.find_element(
            By.CSS_SELECTOR, CROSSHAIR_Y_VALUE
        ).text.strip()
        target_x = _parse_float(target_x_text)
        target_y = _parse_float(target_y_text)
        if target_x is None or target_y is None:
            return None
        if (
            abs(parsed[0] - target_x) <= tolerance
            and abs(parsed[1] - target_y) <= tolerance
        ):
            return parsed
        return None

    matched = wait.until(_read)
    if matched is None:
        raise AssertionError("Debounced readout never matched the crosshair values")
    return matched


def _click_canvas(driver, canvas, x_ratio: float, y_ratio: float) -> None:
    safe_x = min(max(x_ratio, 0.1), 0.9)
    safe_y = min(max(y_ratio, 0.1), 0.9)
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", canvas)
    driver.execute_script(
        """
        const canvas = arguments[0];
        const xRatio = arguments[1];
        const yRatio = arguments[2];
        const rect = canvas.getBoundingClientRect();
        if (!rect.width || !rect.height) {
          return;
        }
        const clientX = rect.left + rect.width * xRatio;
        const clientY = rect.top + rect.height * yRatio;
        const options = {
          bubbles: true,
          cancelable: true,
          clientX,
          clientY,
          button: 0,
          buttons: 1,
        };
        canvas.dispatchEvent(new MouseEvent("mousemove", options));
        canvas.dispatchEvent(new MouseEvent("mousedown", options));
        canvas.dispatchEvent(new MouseEvent("mouseup", options));
        canvas.dispatchEvent(new MouseEvent("click", options));
        """,
        canvas,
        safe_x,
        safe_y,
    )


def test_matplotlib_webview_grid_interactions(selenium_driver, run_example) -> None:
    with run_example("matplotlib_webview_grid.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 15)
        wait.until(
            EC.presence_of_element_located(
                (
                    By.XPATH,
                    "//span[normalize-space()='Grid layout with Tk-controlled "
                    "Matplotlib patches']",
                )
            )
        )

        after_value = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, CANVAS_AFTER_VALUE))
        )
        wait.until(lambda driver: after_value.text.strip() == "after fired")

        rect_x_slider = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, RECT_X_SLIDER))
        )
        rect_y_slider = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, RECT_Y_SLIDER))
        )
        circle_x_slider = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, CIRCLE_X_SLIDER))
        )
        circle_y_slider = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, CIRCLE_Y_SLIDER))
        )

        rect_x_start = _slider_value(rect_x_slider)
        _drag_slider_to_ratio(selenium_driver, rect_x_slider, 0.8)
        wait.until(lambda d: abs(_slider_value(rect_x_slider) - rect_x_start) > 0.05)
        rect_x_value = _slider_value(rect_x_slider)
        _wait_for_readout_match(wait, RECT_X_VALUE, rect_x_value)

        rect_y_start = _slider_value(rect_y_slider)
        _drag_slider_to_ratio(selenium_driver, rect_y_slider, 0.35)
        wait.until(lambda d: abs(_slider_value(rect_y_slider) - rect_y_start) > 0.05)
        rect_y_value = _slider_value(rect_y_slider)
        _wait_for_readout_match(wait, RECT_Y_VALUE, rect_y_value)

        circle_x_start = _slider_value(circle_x_slider)
        _drag_slider_to_ratio(selenium_driver, circle_x_slider, 0.65)
        wait.until(
            lambda d: abs(_slider_value(circle_x_slider) - circle_x_start) > 0.05
        )
        circle_x_value = _slider_value(circle_x_slider)
        _wait_for_readout_match(wait, CIRCLE_X_VALUE, circle_x_value)

        circle_y_start = _slider_value(circle_y_slider)
        _drag_slider_to_ratio(selenium_driver, circle_y_slider, 0.45)
        wait.until(
            lambda d: abs(_slider_value(circle_y_slider) - circle_y_start) > 0.05
        )
        circle_y_value = _slider_value(circle_y_slider)
        _wait_for_readout_match(wait, CIRCLE_Y_VALUE, circle_y_value)

        canvas = wait.until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, PLOT_CANVAS))
        )

        def canvas_visible(d: WebDriver) -> bool:
            return bool(
                d.execute_script(
                    "const rect = arguments[0].getBoundingClientRect();"
                    "return rect.width > 20 && rect.height > 20;",
                    canvas,
                )
            )

        wait.until(canvas_visible)
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, CROSSHAIR_X_VALUE)))
        _click_canvas(selenium_driver, canvas, 0.35, 0.65)
        first_crosshair = _wait_for_crosshair_change(wait, None)
        _click_canvas(selenium_driver, canvas, 0.7, 0.35)
        second_crosshair = _wait_for_crosshair_change(wait, first_crosshair)
        _wait_for_debounced_match(wait)

        assert (
            abs(second_crosshair[0] - first_crosshair[0]) > 0.01
            or abs(second_crosshair[1] - first_crosshair[1]) > 0.01
        )
        for value in (*first_crosshair, *second_crosshair):
            assert 0.0 <= value <= 10.0
