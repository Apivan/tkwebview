"""Pillow ImageTk compatibility for tkwebview."""

from __future__ import annotations

from typing import Any

from tkwebview.image import PhotoImage as BasePhotoImage
from tkwebview.image import _coerce_pil_image


class PhotoImage(BasePhotoImage):
    """PhotoImage wrapper that accepts Pillow images."""

    def __init__(
        self,
        image: object | None = None,
        size: tuple[int, int] | None = None,
        **kwargs: Any,
    ) -> None:
        pil_image = _coerce_pil_image(image) if image is not None else None
        if image is not None and pil_image is None:
            raise TypeError("ImageTk.PhotoImage requires a Pillow Image")
        width = kwargs.pop("width", None)
        height = kwargs.pop("height", None)
        normalized_size = _normalize_size(size)
        if normalized_size is not None:
            if width is None:
                width = normalized_size[0]
            if height is None:
                height = normalized_size[1]
        if pil_image is None:
            super().__init__(width=width, height=height, **kwargs)
            return
        if normalized_size is not None:
            try:
                pil_image = pil_image.resize(normalized_size)
            except Exception:
                pass
        super().__init__(image=pil_image, width=width, height=height, **kwargs)


def _normalize_size(size: tuple[int, int] | None) -> tuple[int, int] | None:
    if size is None:
        return None
    try:
        width = int(size[0])
        height = int(size[1])
    except (TypeError, ValueError, IndexError):
        return None
    if width <= 0 or height <= 0:
        return None
    return (width, height)
