"""Unit tests for PhotoImage parsing and scaling."""

from __future__ import annotations

from pathlib import Path

import pytest

import tkwebview as tk

IMAGE_DIR = Path(__file__).resolve().parents[2] / "examples" / "images"


def test_photoimage_svg_size_and_subsample() -> None:
    image = tk.PhotoImage(file=IMAGE_DIR / "SQLite370.svg")
    assert image.width() > 0
    assert image.height() > 0

    plume = tk.PhotoImage(file=IMAGE_DIR / "plume.png")
    subsampled = plume.subsample(2)
    assert subsampled.width() == plume.width() // 2
    assert subsampled.height() == plume.height() // 2


def test_photoimage_zoom() -> None:
    image = tk.PhotoImage(file=IMAGE_DIR / "plume.png")
    zoomed = image.zoom(2)
    assert zoomed.width() == image.width() * 2
    assert zoomed.height() == image.height() * 2


def test_photoimage_pillow_image() -> None:
    pytest.importorskip("PIL")
    from PIL import Image

    image = Image.new("RGBA", (12, 8), (12, 64, 128, 255))
    photo = tk.PhotoImage(image=image)
    assert photo.width() == 12
    assert photo.height() == 8

    pillow_photo = tk.ImageTk.PhotoImage(image)
    assert pillow_photo.width() == 12
    assert pillow_photo.height() == 8

    from tkwebview.image import resolve_image

    payload = resolve_image(image)
    assert payload is not None
    assert str(payload.get("src", "")).startswith("data:image/png")
