"""Selenium smoke test for canvas_example drawing updates."""

from __future__ import annotations

from collections.abc import Iterable

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def _read_pixel(
    driver,
    canvas_host,
    x: float,
    y: float,
) -> tuple[int, int, int, int] | None:
    data = driver.execute_script(
        """
        const host = arguments[0];
        const canvas = host.tagName === "CANVAS" ? host : host.querySelector("canvas");
        if (!canvas) {
          return null;
        }
        const x = Math.round(arguments[1]);
        const y = Math.round(arguments[2]);
        const ctx = canvas.getContext("2d");
        if (!ctx) {
          return null;
        }
        const pixels = ctx.getImageData(x, y, 1, 1).data;
        return [pixels[0], pixels[1], pixels[2], pixels[3]];
        """,
        canvas_host,
        x,
        y,
    )
    if not isinstance(data, list) or len(data) != 4:
        return None
    return (int(data[0]), int(data[1]), int(data[2]), int(data[3]))


def _color_close(
    actual: Iterable[int], expected: Iterable[int], tolerance: int = 8
) -> bool:
    for channel, target in zip(actual, expected):
        if abs(channel - target) > tolerance:
            return False
    return True


def _pixel_matches(
    driver, canvas, x: float, y: float, expected: tuple[int, int, int]
) -> bool:
    pixel = _read_pixel(driver, canvas, x, y)
    if pixel is None:
        return False
    red, green, blue, alpha = pixel
    if alpha < 200:
        return False
    return _color_close((red, green, blue), expected)


def _read_image_pixel(driver, canvas_host) -> tuple[int, int, int, int] | None:
    data = driver.execute_script(
        """
        const host = arguments[0];
        const canvas = host.tagName === "CANVAS" ? host : host.querySelector("canvas");
        if (!canvas || !host.tkvCanvasState) {
          return null;
        }
        const state = host.tkvCanvasState;
        const item = (state.items || []).find((entry) => entry.type === "image");
        if (!item || !Array.isArray(item.coords) || item.coords.length < 2) {
          return null;
        }
        const x = Math.round(item.coords[0] - (state.scrollX || 0) + 2);
        const y = Math.round(item.coords[1] - (state.scrollY || 0) + 2);
        const ctx = canvas.getContext("2d");
        if (!ctx) {
          return null;
        }
        const pixels = ctx.getImageData(x, y, 1, 1).data;
        return [pixels[0], pixels[1], pixels[2], pixels[3]];
        """,
        canvas_host,
    )
    if not isinstance(data, list) or len(data) != 4:
        return None
    return (int(data[0]), int(data[1]), int(data[2]), int(data[3]))


def _window_in_canvas_layer(driver, canvas_host, element) -> bool:
    return bool(
        driver.execute_script(
            """
            const host = arguments[0];
            const element = arguments[1];
            if (!host || !element) {
              return false;
            }
            return Boolean(element.closest(".tkv-canvas-layer"));
            """,
            canvas_host,
            element,
        )
    )


def test_canvas_example_swatch_toggle(selenium_driver, run_example) -> None:
    with run_example("canvas_example.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 12)
        wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//span[normalize-space()='Canvas drawing showcase']")
            )
        )

        canvas = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='canvas-surface']")
            )
        )

        def canvas_expanded(driver: WebDriver) -> bool:
            return bool(
                driver.execute_script(
                    "const rect = arguments[0].getBoundingClientRect();"
                    "return rect.width > 200 && rect.height > 200;",
                    canvas,
                )
            )

        wait.until(canvas_expanded)

        toggle = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-object-name='canvas-swatch-toggle']")
            )
        )
        label = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='canvas-swatch-label']")
            )
        )

        blue = (56, 189, 248)
        ember = (249, 115, 22)
        red_marker = (220, 38, 38)

        wait.until(lambda driver: _pixel_matches(driver, canvas, 100, 100, blue))
        toggle.click()
        wait.until(lambda driver: "Ember" in label.text)
        wait.until(lambda driver: _pixel_matches(driver, canvas, 100, 100, ember))

        bbox_label = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='canvas-bbox-label']")
            )
        )
        wait.until(lambda driver: "bbox:" in bbox_label.text)

        view_label = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='canvas-view-label']")
            )
        )
        initial_view = view_label.text

        window_label = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='canvas-window-label']")
            )
        )

        scroll_window = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-object-name='canvas-scroll-window']")
            )
        )

        def red_image_matches(driver) -> bool:
            pixel = _read_image_pixel(driver, canvas)
            if pixel is None:
                return False
            return _color_close(pixel[:3], red_marker)

        wait.until(red_image_matches)

        scroll_window.click()
        wait.until(lambda driver: _window_in_canvas_layer(driver, canvas, window_label))
        wait.until(lambda driver: view_label.text != initial_view)

        # The marker is near the origin, outside the scrolled bottom-right view.
        def marker_out_of_view(driver: WebDriver) -> bool:
            return bool(
                driver.execute_script(
                    """
                    const state = arguments[0].tkvCanvasState;
                    const image = state.items.find(item => item.type === "image");
                    return (
                      image.coords[0] + image.options.image.width < state.scrollX &&
                      image.coords[1] + image.options.image.height < state.scrollY
                    );
                    """,
                    canvas,
                )
            )

        wait.until(marker_out_of_view)
        reset_view = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-object-name='canvas-scroll-reset']")
            )
        )
        reset_view.click()
        wait.until(lambda driver: view_label.text == initial_view)

        def image_pixel_matches(driver) -> bool:
            pixel = _read_image_pixel(driver, canvas)
            if pixel is None:
                return False
            red, green, blue, alpha = pixel
            if alpha < 200:
                return False
            return _color_close((red, green, blue), red_marker)

        wait.until(image_pixel_matches)
