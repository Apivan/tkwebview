"""Selenium smoke test for PhotoImage gallery example."""

from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

try:
    import PIL  # noqa: F401

    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False


def _image_src(element: WebElement) -> str:
    image = element.find_element(By.CSS_SELECTOR, "img.tkv-image")
    return str(image.get_attribute("src") or "")


def test_photoimage_example_renders_icons(selenium_driver, run_example) -> None:
    with run_example("photoimage_gallery.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)

        button = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='photo-ttk-button-icon']")
            )
        )
        label = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='photo-label-swatch']")
            )
        )
        check = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='photo-checkbutton-swatch']")
            )
        )
        toggle = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='photo-toggle-button']")
            )
        )

        button_src = _image_src(button)
        assert button_src.startswith("data:image/svg+xml")

        label_src = _image_src(label)
        assert label_src.startswith("data:image/png")

        check_src = _image_src(check)
        assert check_src.startswith("data:image/png")

        toggle_src = _image_src(toggle)
        assert toggle_src.startswith("data:image/svg+xml")

        small_button = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='photo-ttk-button-subsample']")
            )
        )
        large_img = label.find_element(By.CSS_SELECTOR, "img.tkv-image")
        small_img = small_button.find_element(By.CSS_SELECTOR, "img.tkv-image")
        assert int(small_img.get_attribute("width") or 0) < int(
            large_img.get_attribute("width") or 0
        )

        label_top = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "[data-object-name='photo-label-top']")
            )
        )
        label_top_src = _image_src(label_top)
        assert label_top_src.startswith("data:image/gif")
        content = label_top.find_element(By.CSS_SELECTOR, ".tkv-content")
        assert "tkv-compound-top" in (content.get_attribute("class") or "")

        if PIL_AVAILABLE:
            pillow_label = wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "[data-object-name='photo-label-pillow']")
                )
            )
            pillow_src = _image_src(pillow_label)
            assert pillow_src.startswith("data:image/png")


def test_photoimage_toggle_updates_icon(selenium_driver, run_example) -> None:
    with run_example("photoimage_gallery.py") as url:
        selenium_driver.get(url)
        wait = WebDriverWait(selenium_driver, 10)

        toggle = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-object-name='photo-toggle-button']")
            )
        )
        img = toggle.find_element(By.CSS_SELECTOR, "img.tkv-image")
        initial_src = img.get_attribute("src")
        toggle.click()
        wait.until(lambda driver: img.get_attribute("src") != initial_src)
