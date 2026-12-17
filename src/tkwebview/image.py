"""PhotoImage compatibility helpers."""

from __future__ import annotations

import base64
import io
import mimetypes
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from PIL import Image

_FORMAT_MIME = {
    "png": "image/png",
    "gif": "image/gif",
    "jpeg": "image/jpeg",
    "jpg": "image/jpeg",
    "svg": "image/svg+xml",
    "svg+xml": "image/svg+xml",
    "webp": "image/webp",
}

_PIL_SAVE_FORMATS = {
    "png": "PNG",
    "gif": "GIF",
    "jpeg": "JPEG",
    "jpg": "JPEG",
    "webp": "WEBP",
}


class PhotoImage:
    """Simple PhotoImage replacement backed by data URLs."""

    _counter = 0

    def __init__(
        self,
        master: object | None = None,
        name: str | None = None,
        file: str | Path | None = None,
        data: str | bytes | None = None,
        format: str | None = None,
        width: int | None = None,
        height: int | None = None,
        image: object | None = None,
    ) -> None:
        if image is None and file is None and data is None:
            pil_image = _coerce_pil_image(master)
            if pil_image is not None:
                image = pil_image
        self._name = name or self._next_name()
        self._format = format
        self._data_url: str | None = None
        self._width: int | None = width
        self._height: int | None = height
        self._load(file=file, data=data, image=image, format=format)

    def _load(
        self,
        *,
        file: str | Path | None,
        data: str | bytes | None,
        image: object | None,
        format: str | None,
    ) -> None:
        if image is not None:
            self._load_from_image(image, format)
            return
        if data is not None:
            self._load_from_data(data, format)
            return
        if file is not None:
            self._load_from_file(file, format)
            return
        self._ensure_blank()

    def _ensure_blank(self) -> None:
        width = self._width or 1
        height = self._height or 1
        self._data_url = _svg_to_data_url(_blank_svg(width, height))
        if self._width is None:
            self._width = width
        if self._height is None:
            self._height = height

    def _load_from_file(self, file: str | Path, format: str | None) -> None:
        path = Path(file)
        if not path.exists():
            raise FileNotFoundError(str(path))
        if path.is_dir():
            raise IsADirectoryError(str(path))
        suffix = path.suffix.lower().lstrip(".")
        is_svg = _is_svg(format, suffix)
        if is_svg:
            text = path.read_text(encoding="utf-8")
            self._data_url = _svg_to_data_url(text)
            parsed = _parse_svg_size(text)
        else:
            data = path.read_bytes()
            mime = _resolve_mime(format, suffix, data)
            self._data_url = _bytes_to_data_url(data, mime)
            parsed = _parse_raster_size(data, mime)
        self._apply_parsed_size(parsed)

    def _load_from_image(self, image: object, format: str | None) -> None:
        pil_image = _coerce_pil_image(image)
        if pil_image is None:
            raise TypeError("image must be a Pillow Image")
        data, format_key = _pil_image_to_bytes(pil_image, format)
        mime = _resolve_mime(format_key, None, data)
        self._data_url = _bytes_to_data_url(data, mime)
        self._apply_parsed_size(_pil_image_size(pil_image))

    def _load_from_data(self, data: str | bytes, format: str | None) -> None:
        if isinstance(data, str):
            trimmed = data.strip()
            if trimmed.startswith("data:"):
                self._data_url = trimmed
                return
            if _looks_like_svg(trimmed) or _is_svg(format, None):
                self._data_url = _svg_to_data_url(trimmed)
                parsed = _parse_svg_size(trimmed)
                self._apply_parsed_size(parsed)
                return
            mime = _resolve_mime(format, None, None)
            self._data_url = _base64_to_data_url(trimmed, mime)
            parsed = _parse_base64_size(trimmed, mime)
            self._apply_parsed_size(parsed)
            return
        mime = _resolve_mime(format, None, data)
        self._data_url = _bytes_to_data_url(data, mime)
        parsed = _parse_raster_size(data, mime)
        self._apply_parsed_size(parsed)

    def _apply_parsed_size(self, parsed: tuple[int | None, int | None]) -> None:
        if self._width is None and parsed[0] is not None:
            self._width = parsed[0]
        if self._height is None and parsed[1] is not None:
            self._height = parsed[1]

    @classmethod
    def _next_name(cls) -> str:
        cls._counter += 1
        return f"pyimage{cls._counter}"

    def to_payload(self) -> dict[str, object]:
        """Return a JSON-ready payload describing the image for the browser."""
        if not self._data_url:
            self._ensure_blank()
        payload: dict[str, object] = {"src": self._data_url or ""}
        if self._width is not None:
            payload["width"] = self._width
        if self._height is not None:
            payload["height"] = self._height
        payload["name"] = self._name
        return payload

    def cget(self, option: str) -> object | None:
        """Return an option value; "data"/"file" yield the data URL, others None."""
        option = option.lower().strip()
        if option in {"width", "height", "name", "format"}:
            value: object | None = getattr(self, f"_{option}")
            return value
        if option in {"data", "file"}:
            return self._data_url
        return None

    def configure(self, **kwargs: Any) -> None:
        """Update size or format options, reloading when file/data/image is given."""
        if not kwargs:
            return
        file = kwargs.get("file")
        data = kwargs.get("data")
        image = kwargs.get("image")
        format_value = kwargs.get("format")
        width = kwargs.get("width")
        height = kwargs.get("height")
        if width is not None:
            try:
                self._width = int(width)
            except (TypeError, ValueError):
                pass
        if height is not None:
            try:
                self._height = int(height)
            except (TypeError, ValueError):
                pass
        if format_value is not None:
            self._format = str(format_value)
        if file is not None or data is not None or image is not None:
            self._data_url = None
            self._load(
                file=file if isinstance(file, (str, Path)) else None,
                data=data,
                image=image,
                format=self._format,
            )

    def config(self, **kwargs: object) -> None:
        """Alias for :meth:`configure`."""
        self.configure(**kwargs)

    def width(self) -> int:
        """Return the image width, or 0 when not known."""
        return int(self._width or 0)

    def height(self) -> int:
        """Return the image height, or 0 when not known."""
        return int(self._height or 0)

    def copy(self) -> PhotoImage:
        """Return a new PhotoImage sharing this image's data and size."""
        return PhotoImage(
            data=self._data_url or "",
            width=self._width,
            height=self._height,
            format=self._format,
        )

    def subsample(self, x: int, y: int | None = None) -> PhotoImage:
        """Return a copy scaled down by ``x`` (and ``y``, defaulting to ``x``)."""
        if x <= 0:
            raise ValueError("subsample factor must be positive")
        y = y if y is not None else x
        if y <= 0:
            raise ValueError("subsample factor must be positive")
        width = int(self._width / x) if self._width else None
        height = int(self._height / y) if self._height else None
        return PhotoImage(
            data=self._data_url or "",
            width=width,
            height=height,
            format=self._format,
        )

    def zoom(self, x: int, y: int | None = None) -> PhotoImage:
        """Return a copy scaled up by ``x`` (and ``y``, defaulting to ``x``)."""
        if x <= 0:
            raise ValueError("zoom factor must be positive")
        y = y if y is not None else x
        if y <= 0:
            raise ValueError("zoom factor must be positive")
        width = int(self._width * x) if self._width else None
        height = int(self._height * y) if self._height else None
        return PhotoImage(
            data=self._data_url or "",
            width=width,
            height=height,
            format=self._format,
        )

    def blank(self) -> None:
        """Replace the image with a blank placeholder of the current size."""
        self._data_url = None
        self._ensure_blank()

    def __str__(self) -> str:
        return self._name


def resolve_image(value: object) -> dict[str, object] | None:
    """Convert a value into an image payload dict for the browser.

    Accepts PhotoImage, bytes, data URLs, SVG text, existing file paths, or
    Pillow images; None or empty input returns None, other types raise
    TypeError.
    """
    if value is None:
        return None
    if isinstance(value, PhotoImage):
        return value.to_payload()
    if isinstance(value, bytes):
        return PhotoImage(data=value).to_payload()
    if isinstance(value, str):
        trimmed = value.strip()
        if not trimmed:
            return None
        if trimmed.startswith("data:") or _looks_like_svg(trimmed):
            return PhotoImage(data=trimmed).to_payload()
        path = Path(trimmed)
        if path.exists() and path.is_file():
            return PhotoImage(file=path).to_payload()
        return PhotoImage(data=trimmed).to_payload()
    pil_image = _coerce_pil_image(value)
    if pil_image is not None:
        return PhotoImage(image=pil_image).to_payload()
    raise TypeError("image must be PhotoImage, str, bytes, or Pillow Image")


def normalize_widget_props(props: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of widget props normalized for the bridge.

    The ``image`` value is resolved to a payload dict and ``compound`` is
    converted to a string.
    """
    normalized = dict(props)
    if "image" in normalized:
        image_value = normalized.get("image")
        normalized["image"] = (
            resolve_image(image_value) if image_value is not None else None
        )
    if "compound" in normalized and normalized.get("compound") is not None:
        normalized["compound"] = str(normalized["compound"])
    return normalized


def _is_svg(format_value: str | None, suffix: str | None) -> bool:
    if format_value and "svg" in str(format_value).lower():
        return True
    return suffix == "svg"


def _resolve_mime(
    format_value: str | None,
    suffix: str | None,
    data: bytes | None,
) -> str:
    if format_value:
        key = str(format_value).lower().strip().lstrip(".")
        if key in _FORMAT_MIME:
            return _FORMAT_MIME[key]
    if suffix:
        mime, _ = mimetypes.guess_type(f"image.{suffix}")
        if mime:
            return mime
    detected = _detect_mime_from_bytes(data)
    if detected:
        return detected
    return "image/png"


def _detect_mime_from_bytes(data: bytes | None) -> str | None:
    if not data:
        return None
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:6] in {b"GIF87a", b"GIF89a"}:
        return "image/gif"
    if data.startswith(b"\xff\xd8"):
        return "image/jpeg"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _bytes_to_data_url(data: bytes, mime: str) -> str:
    encoded = base64.b64encode(data).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _base64_to_data_url(data: str, mime: str) -> str:
    sanitized = "".join(data.split())
    return f"data:{mime};base64,{sanitized}"


def _svg_to_data_url(text: str) -> str:
    encoded = base64.b64encode(text.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def _blank_svg(width: int, height: int) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}"></svg>'
    )


def _looks_like_svg(text: str) -> bool:
    return "<svg" in text.lower()


def _parse_svg_size(text: str) -> tuple[int | None, int | None]:
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return None, None
    width = _parse_dimension(root.attrib.get("width"))
    height = _parse_dimension(root.attrib.get("height"))
    if width is not None and height is not None:
        return width, height
    viewbox = root.attrib.get("viewBox") or root.attrib.get("viewbox")
    if not viewbox:
        return width, height
    tokens = re.split(r"[ ,]+", viewbox.strip())
    if len(tokens) != 4:
        return width, height
    vb_width = _parse_dimension(tokens[2])
    vb_height = _parse_dimension(tokens[3])
    return width or vb_width, height or vb_height


def _parse_dimension(value: str | None) -> int | None:
    if not value:
        return None
    match = re.search(r"-?\d+(?:\.\d+)?", value)
    if not match:
        return None
    try:
        numeric = float(match.group(0))
    except ValueError:
        return None
    if numeric <= 0:
        return None
    return int(round(numeric))


def _parse_base64_size(data: str, mime: str) -> tuple[int | None, int | None]:
    sanitized = "".join(data.split())
    try:
        decoded = base64.b64decode(sanitized, validate=True)
    except Exception:
        return None, None
    return _parse_raster_size(decoded, mime)


def _parse_raster_size(data: bytes, mime: str) -> tuple[int | None, int | None]:
    if not data:
        return None, None
    if mime == "image/png":
        return _parse_png_size(data)
    if mime == "image/gif":
        return _parse_gif_size(data)
    if mime == "image/jpeg":
        return _parse_jpeg_size(data)
    return None, None


def _parse_png_size(data: bytes) -> tuple[int | None, int | None]:
    if len(data) < 24 or not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return None, None
    if data[12:16] != b"IHDR":
        return None, None
    width = int.from_bytes(data[16:20], "big", signed=False)
    height = int.from_bytes(data[20:24], "big", signed=False)
    return width, height


def _parse_gif_size(data: bytes) -> tuple[int | None, int | None]:
    if len(data) < 10 or data[:6] not in {b"GIF87a", b"GIF89a"}:
        return None, None
    width = int.from_bytes(data[6:8], "little", signed=False)
    height = int.from_bytes(data[8:10], "little", signed=False)
    return width, height


def _parse_jpeg_size(data: bytes) -> tuple[int | None, int | None]:
    if len(data) < 4 or not data.startswith(b"\xff\xd8"):
        return None, None
    index = 2
    length = len(data)
    while index < length:
        if data[index] != 0xFF:
            index += 1
            continue
        marker = data[index + 1] if index + 1 < length else None
        if marker is None:
            break
        if marker in {
            0xC0,
            0xC1,
            0xC2,
            0xC3,
            0xC5,
            0xC6,
            0xC7,
            0xC9,
            0xCA,
            0xCB,
            0xCD,
            0xCE,
            0xCF,
        }:
            if index + 8 >= length:
                break
            height = int.from_bytes(data[index + 5 : index + 7], "big", signed=False)
            width = int.from_bytes(data[index + 7 : index + 9], "big", signed=False)
            return width, height
        if marker == 0xDA:
            break
        if index + 4 >= length:
            break
        segment_length = int.from_bytes(
            data[index + 2 : index + 4], "big", signed=False
        )
        if segment_length <= 0:
            break
        index += 2 + segment_length
    return None, None


def _coerce_pil_image(value: object | None) -> Image.Image | None:
    if value is None:
        return None
    try:
        from PIL import Image
    except (ImportError, ModuleNotFoundError, OSError):
        return None
    if isinstance(value, Image.Image):
        return value
    try:
        from PIL import ImageTk
    except (ImportError, ModuleNotFoundError, OSError):
        return None
    getimage = getattr(ImageTk, "getimage", None)
    if getimage is None:
        return None
    candidates = [value]
    photo_image = getattr(value, "_PhotoImage__photo", None)
    if photo_image is not None:
        candidates.append(photo_image)
    for candidate in candidates:
        try:
            image = getimage(candidate)
        except Exception:
            continue
        if isinstance(image, Image.Image):
            return image
    return None


def _pil_image_to_bytes(
    image: Image.Image, format_value: str | None
) -> tuple[bytes, str]:
    format_key = _normalize_pil_format(format_value)
    if format_key is None:
        format_key = _normalize_pil_format(getattr(image, "format", None))
    if format_key is None:
        format_key = "png"
    save_format = _PIL_SAVE_FORMATS.get(format_key, "PNG")
    buffer = io.BytesIO()
    image_to_save = image
    if save_format == "JPEG" and getattr(image, "mode", "") in {
        "RGBA",
        "LA",
        "P",
    }:
        image_to_save = image.convert("RGB")
    try:
        image_to_save.save(buffer, format=save_format)
    except Exception:
        if save_format != "PNG":
            buffer = io.BytesIO()
            image_to_save = image
            if getattr(image, "mode", "") == "P":
                image_to_save = image.convert("RGBA")
            image_to_save.save(buffer, format="PNG")
            format_key = "png"
        else:
            raise
    return buffer.getvalue(), format_key


def _normalize_pil_format(format_value: object | None) -> str | None:
    if format_value is None:
        return None
    key = str(format_value).lower().strip().lstrip(".")
    if key in _PIL_SAVE_FORMATS:
        return key
    return None


def _pil_image_size(image: Image.Image) -> tuple[int | None, int | None]:
    width = image.width if image.width > 0 else None
    height = image.height if image.height > 0 else None
    return width, height
