"""Canvas widget."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any, Callable

from tkwebview.image import resolve_image
from tkwebview.widgets.base import MasterProvider, Widget


@dataclass
class _CanvasItem:
    item_id: int
    item_type: str
    coords: list[float]
    options: dict[str, Any]
    tags: set[str]


@dataclass
class Canvas(Widget):
    """Canvas widget with basic drawing support."""

    def __init__(
        self,
        master: MasterProvider,
        *,
        width: int | None = None,
        height: int | None = None,
        background: str | None = None,
        bg: str | None = None,
        borderwidth: int | None = None,
        bd: int | None = None,
        relief: str | None = None,
        highlightthickness: int | None = None,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        self.bridge = master.bridge
        self.widget_type = "canvas"
        self.parent_id = master.widget_id
        self.object_name = name
        self._item_counter = 0
        self._items: dict[int, _CanvasItem] = {}
        self._order: list[int] = []
        self._scrollregion: tuple[float, float, float, float] | None = None
        self._scroll_x = 0.0
        self._scroll_y = 0.0
        self._xscrollcommand: Callable[[str, str], None] | None = None
        self._yscrollcommand: Callable[[str, str], None] | None = None
        self._window_refs: dict[str, Widget] = {}
        super().__post_init__()
        props: dict[str, object] = {}
        if width is not None:
            props["width"] = width
        if height is not None:
            props["height"] = height
        resolved_bg = background if background is not None else bg
        if resolved_bg is not None:
            props["background"] = resolved_bg
        resolved_border = borderwidth if borderwidth is not None else bd
        if resolved_border is not None:
            props["borderwidth"] = resolved_border
        if relief is not None:
            props["relief"] = relief
        if highlightthickness is not None:
            props["highlightthickness"] = highlightthickness
        scrollregion = kwargs.pop("scrollregion", None)
        if scrollregion is not None:
            self._scrollregion = _parse_scrollregion(scrollregion)
            if self._scrollregion is not None:
                props["scrollregion"] = list(self._scrollregion)
        xscrollcommand = kwargs.pop("xscrollcommand", None)
        if xscrollcommand is not None:
            self._xscrollcommand = xscrollcommand
        yscrollcommand = kwargs.pop("yscrollcommand", None)
        if yscrollcommand is not None:
            self._yscrollcommand = yscrollcommand
        safe_kwargs = {
            key: value for key, value in kwargs.items() if not callable(value)
        }
        props.update(safe_kwargs)
        self._create(props)

    def create_line(self, *coords: object, **options: Any) -> int:
        """Create a line item from ``coords`` and return its item id."""
        return self._create_item("line", coords, options)

    def create_rectangle(self, *coords: object, **options: Any) -> int:
        """Create a rectangle item from ``coords`` and return its item id."""
        return self._create_item("rectangle", coords, options)

    def create_oval(self, *coords: object, **options: Any) -> int:
        """Create an oval item from ``coords`` and return its item id."""
        return self._create_item("oval", coords, options)

    def create_arc(self, *coords: object, **options: Any) -> int:
        """Create an arc item from ``coords`` and return its item id."""
        return self._create_item("arc", coords, options)

    def create_polygon(self, *coords: object, **options: Any) -> int:
        """Create a polygon item from ``coords`` and return its item id."""
        return self._create_item("polygon", coords, options)

    def create_text(self, x: object, y: object, **options: Any) -> int:
        """Create a text item at (x, y) and return its item id."""
        options = dict(options)
        text = options.pop("text", "")
        options["text"] = str(text)
        return self._create_item("text", (x, y), options)

    def create_image(
        self,
        x: object,
        y: object,
        image: object | None = None,
        **options: Any,
    ) -> int:
        """Create an image item at (x, y) and return its item id."""
        options = dict(options)
        image_value = options.pop("image", image)
        if image_value is not None:
            options["image"] = resolve_image(image_value)
        return self._create_item("image", (x, y), options)

    def create_window(
        self,
        x: object,
        y: object,
        window: object | None = None,
        **options: Any,
    ) -> int:
        """Embed ``window`` at (x, y) and return the item id."""
        options = dict(options)
        window_value = options.pop("window", window)
        if window_value is not None:
            window_id = getattr(window_value, "widget_id", None)
            if window_id is None:
                window_id = str(window_value)
            options["window_id"] = window_id
            if isinstance(window_value, Widget):
                self._window_refs[window_id] = window_value
        return self._create_item("window", (x, y), options)

    def configure(self, **kwargs: Any) -> None:
        """Update canvas options, handling scroll settings.

        Accepts Tk's ``bg``/``bd`` aliases, parses ``scrollregion``, stores
        scroll callbacks, and applies ``scroll_x``/``scroll_y`` offsets.
        """
        normalized = dict(kwargs)
        if "bg" in normalized and "background" not in normalized:
            normalized["background"] = normalized.pop("bg")
        if "bd" in normalized and "borderwidth" not in normalized:
            normalized["borderwidth"] = normalized.pop("bd")
        scrollregion_provided = "scrollregion" in normalized
        if scrollregion_provided:
            parsed = _parse_scrollregion(normalized.pop("scrollregion"))
            self._scrollregion = parsed
        xscrollcommand = normalized.pop("xscrollcommand", None)
        if xscrollcommand is not None:
            self._xscrollcommand = xscrollcommand
        yscrollcommand = normalized.pop("yscrollcommand", None)
        if yscrollcommand is not None:
            self._yscrollcommand = yscrollcommand
        scroll_x = normalized.pop("scroll_x", None)
        scroll_y = normalized.pop("scroll_y", None)
        if scroll_x is not None:
            try:
                self._scroll_x = float(scroll_x)
            except (TypeError, ValueError):
                pass
        if scroll_y is not None:
            try:
                self._scroll_y = float(scroll_y)
            except (TypeError, ValueError):
                pass
        super().configure(**normalized)
        if scrollregion_provided or scroll_x is not None or scroll_y is not None:
            self._sync_scroll_state()

    def delete(self, *tags_or_ids: object) -> None:
        """Delete the items matching each tag or id; ``"all"`` clears everything."""
        if not tags_or_ids:
            return
        if any(str(value) == "all" for value in tags_or_ids):
            self._items.clear()
            self._order.clear()
            self._sync_items()
            return
        to_remove: set[int] = set()
        for value in tags_or_ids:
            to_remove.update(self._resolve_ids(value))
        if not to_remove:
            return
        for item_id in to_remove:
            self._items.pop(item_id, None)
        self._order = [item_id for item_id in self._order if item_id not in to_remove]
        self._sync_items()

    def coords(
        self,
        tag_or_id: object,
        *new_coords: object,
    ) -> list[float] | None:
        """Return the item's coordinates, or update them when new ones are given.

        Returns None when no item matches ``tag_or_id``.
        """
        ids = self._resolve_ids(tag_or_id)
        if not ids:
            return None
        target = ids[0]
        item = self._items.get(target)
        if not item:
            return None
        if not new_coords:
            return list(item.coords)
        coords = self._flatten_coords(new_coords)
        item.coords = coords
        self._sync_items()
        return list(item.coords)

    def move(self, tag_or_id: object, dx: float, dy: float) -> None:
        """Shift the items matching ``tag_or_id`` by (dx, dy)."""
        ids = self._resolve_ids(tag_or_id)
        if not ids:
            return
        for item_id in ids:
            item = self._items.get(item_id)
            if not item:
                continue
            updated: list[float] = []
            for index, value in enumerate(item.coords):
                if index % 2 == 0:
                    updated.append(value + float(dx))
                else:
                    updated.append(value + float(dy))
            item.coords = updated
        self._sync_items()

    def itemconfigure(self, tag_or_id: object, **options: Any) -> None:
        """Update options on the items matching ``tag_or_id``."""
        ids = self._resolve_ids(tag_or_id)
        if not ids:
            return
        for item_id in ids:
            item = self._items.get(item_id)
            if not item:
                continue
            tags = self._extract_tags(options)
            if tags:
                item.tags.update(tags)
            normalized = self._normalize_item_options(options, item.item_type)
            item.options.update(normalized)
        self._sync_items()

    def itemconfig(self, tag_or_id: object, **options: Any) -> None:
        """Alias for :meth:`itemconfigure`."""
        self.itemconfigure(tag_or_id, **options)

    def itemcget(self, tag_or_id: object, option: str) -> object | None:
        """Return an option of the first matching item, or None when absent."""
        ids = self._resolve_ids(tag_or_id)
        if not ids:
            return None
        item = self._items.get(ids[0])
        if not item:
            return None
        return item.options.get(option)

    def gettags(self, tag_or_id: object) -> tuple[str, ...]:
        """Return the first matching item's tags as a sorted tuple."""
        ids = self._resolve_ids(tag_or_id)
        if not ids:
            return ()
        item = self._items.get(ids[0])
        if not item:
            return ()
        return tuple(sorted(item.tags))

    def find_withtag(self, tag_or_id: object) -> tuple[int, ...]:
        """Return the ids of items matching ``tag_or_id`` in stacking order."""
        ids = self._resolve_ids(tag_or_id)
        if not ids:
            return ()
        ordered = [item_id for item_id in self._order if item_id in ids]
        return tuple(ordered)

    def find_all(self) -> tuple[int, ...]:
        """Return the ids of all items in stacking order."""
        return tuple(self._order)

    def tag_raise(self, tag_or_id: object, above: object | None = None) -> None:
        """Raise the matching items above ``above``, or to the top by default."""
        self._reorder(tag_or_id, above, raise_item=True)

    def tag_lower(self, tag_or_id: object, below: object | None = None) -> None:
        """Lower the matching items below ``below``, or to the bottom by default."""
        self._reorder(tag_or_id, below, raise_item=False)

    def tag_bind(self, tag_or_id: object, event: str, callback: Any) -> None:
        """Bind ``callback`` to ``event`` for items with ``tag_or_id``.

        The binding is registered on the canvas as a whole, not per item.
        """
        self.bind(event, callback)

    def bbox(
        self, tag_or_id: object | None = None
    ) -> tuple[float, float, float, float] | None:
        """Return the (x0, y0, x1, y1) bounding box of the matching items, or None."""
        target = tag_or_id if tag_or_id is not None else "all"
        ids = self._resolve_ids(target)
        if not ids:
            return None
        boxes: list[tuple[float, float, float, float]] = []
        for item_id in ids:
            item = self._items.get(item_id)
            if not item:
                continue
            box = _item_bbox(item, self._window_refs)
            if box:
                boxes.append(box)
        if not boxes:
            return None
        min_x = min(box[0] for box in boxes)
        min_y = min(box[1] for box in boxes)
        max_x = max(box[2] for box in boxes)
        max_y = max(box[3] for box in boxes)
        return (min_x, min_y, max_x, max_y)

    def xview(self, *args: object) -> tuple[float, float] | None:
        """Query or set the horizontal scroll position.

        With no arguments return the (start, end) visible fractions; the
        ``"moveto"`` and ``"scroll"`` forms return None.
        """
        return self._view("x", *args)

    def yview(self, *args: object) -> tuple[float, float] | None:
        """Query or set the vertical scroll position.

        With no arguments return the (start, end) visible fractions; the
        ``"moveto"`` and ``"scroll"`` forms return None.
        """
        return self._view("y", *args)

    def xview_moveto(self, fraction: float) -> None:
        """Scroll so ``fraction`` of the scroll region is at the left edge."""
        self.xview("moveto", fraction)

    def yview_moveto(self, fraction: float) -> None:
        """Scroll so ``fraction`` of the scroll region is at the top edge."""
        self.yview("moveto", fraction)

    def xview_scroll(self, number: int, what: str) -> None:
        """Scroll the horizontal view by ``number`` units or pages."""
        self.xview("scroll", number, what)

    def yview_scroll(self, number: int, what: str) -> None:
        """Scroll the vertical view by ``number`` units or pages."""
        self.yview("scroll", number, what)

    def _view(self, axis: str, *args: object) -> tuple[float, float] | None:
        if not args:
            return self._view_fraction(axis)
        command = str(args[0]).lower()
        if command == "moveto" and len(args) >= 2:
            self._view_moveto(axis, args[1])
            return None
        if command == "scroll" and len(args) >= 3:
            self._view_scroll(axis, args[1], args[2])
            return None
        return self._view_fraction(axis)

    def _view_fraction(self, axis: str) -> tuple[float, float]:
        region = self._resolve_scrollregion()
        if axis == "x":
            start, end = region[0], region[2]
            offset = self._scroll_x
            viewport = float(self.winfo_width() or 0)
        else:
            start, end = region[1], region[3]
            offset = self._scroll_y
            viewport = float(self.winfo_height() or 0)
        span = end - start
        if span <= 0:
            return (0.0, 1.0)
        first = (offset - start) / span
        last = (offset - start + viewport) / span if viewport else first
        return (_clamp_fraction(first), _clamp_fraction(last))

    def _view_moveto(self, axis: str, fraction: Any) -> None:
        try:
            value = float(fraction)
        except (TypeError, ValueError):
            return
        value = _clamp_fraction(value)
        region = self._resolve_scrollregion()
        if axis == "x":
            start, end = region[0], region[2]
            viewport = float(self.winfo_width() or 0)
            span = max(0.0, end - start - viewport)
            self._scroll_x = start + span * value
        else:
            start, end = region[1], region[3]
            viewport = float(self.winfo_height() or 0)
            span = max(0.0, end - start - viewport)
            self._scroll_y = start + span * value
        self._sync_scroll_state()

    def _view_scroll(self, axis: str, number: Any, what: object) -> None:
        try:
            count = int(number)
        except (TypeError, ValueError):
            return
        unit = str(what).lower()
        if axis == "x":
            viewport = float(self.winfo_width() or 0)
            delta = viewport if unit.startswith("page") else 20.0
            self._scroll_x += count * delta
        else:
            viewport = float(self.winfo_height() or 0)
            delta = viewport if unit.startswith("page") else 20.0
            self._scroll_y += count * delta
        self._sync_scroll_state()

    def _resolve_scrollregion(self) -> tuple[float, float, float, float]:
        if self._scrollregion:
            return self._scrollregion
        bbox = self.bbox("all")
        if bbox:
            return bbox
        width = float(self.winfo_width() or 0)
        height = float(self.winfo_height() or 0)
        return (0.0, 0.0, width, height)

    def _sync_scroll_state(self) -> None:
        region = self._resolve_scrollregion()
        self._scroll_x = _clamp_scroll(
            self._scroll_x, region[0], region[2], self.winfo_width()
        )
        self._scroll_y = _clamp_scroll(
            self._scroll_y, region[1], region[3], self.winfo_height()
        )
        super().configure(
            scrollregion=list(region),
            scroll_x=self._scroll_x,
            scroll_y=self._scroll_y,
        )
        self._sync_scroll_commands()

    def _sync_scroll_commands(self) -> None:
        xview = self._view_fraction("x")
        yview = self._view_fraction("y")
        if self._xscrollcommand:
            self._xscrollcommand(f"{xview[0]:.6f}", f"{xview[1]:.6f}")
        if self._yscrollcommand:
            self._yscrollcommand(f"{yview[0]:.6f}", f"{yview[1]:.6f}")

    def _create_item(
        self,
        item_type: str,
        coords: Iterable[object],
        options: Any,
    ) -> int:
        flat_coords = self._flatten_coords(coords)
        options = dict(options)
        tags = self._extract_tags(options)
        normalized_options = self._normalize_item_options(options, item_type)
        item_id = self._next_item_id()
        item = _CanvasItem(
            item_id=item_id,
            item_type=item_type,
            coords=flat_coords,
            options=normalized_options,
            tags=tags,
        )
        self._items[item_id] = item
        self._order.append(item_id)
        self._sync_items()
        return item_id

    def _next_item_id(self) -> int:
        self._item_counter += 1
        return self._item_counter

    def _sync_items(self) -> None:
        self.configure(canvas_items=self._serialize_items())

    def _serialize_items(self) -> list[dict[str, Any]]:
        serialized: list[dict[str, Any]] = []
        for item_id in self._order:
            item = self._items.get(item_id)
            if not item:
                continue
            serialized.append(
                {
                    "id": item.item_id,
                    "type": item.item_type,
                    "coords": item.coords,
                    "options": item.options,
                },
            )
        return serialized

    def _resolve_ids(self, tag_or_id: object) -> list[int]:
        if tag_or_id is None:
            return []
        if tag_or_id == "all":
            return list(self._order)
        if isinstance(tag_or_id, int):
            return [tag_or_id] if tag_or_id in self._items else []
        if isinstance(tag_or_id, str) and tag_or_id.isdigit():
            numeric = int(tag_or_id)
            if numeric in self._items:
                return [numeric]
        tag = str(tag_or_id)
        return [item_id for item_id in self._order if tag in self._items[item_id].tags]

    def _reorder(
        self,
        tag_or_id: object,
        anchor: object | None,
        raise_item: bool,
    ) -> None:
        ids = self._resolve_ids(tag_or_id)
        if not ids:
            return
        anchor_ids = self._resolve_ids(anchor) if anchor is not None else []
        remaining = [item_id for item_id in self._order if item_id not in ids]
        if raise_item:
            if anchor_ids:
                anchor_index = max(
                    (
                        remaining.index(item_id)
                        for item_id in anchor_ids
                        if item_id in remaining
                    ),
                    default=len(remaining) - 1,
                )
                insert_at = anchor_index + 1
            else:
                insert_at = len(remaining)
        else:
            if anchor_ids:
                anchor_index = min(
                    (
                        remaining.index(item_id)
                        for item_id in anchor_ids
                        if item_id in remaining
                    ),
                    default=0,
                )
                insert_at = anchor_index
            else:
                insert_at = 0
        for offset, item_id in enumerate(ids):
            remaining.insert(insert_at + offset, item_id)
        self._order = remaining
        self._sync_items()

    @staticmethod
    def _flatten_coords(coords: Iterable[Any]) -> list[float]:
        flattened: list[float] = []
        for value in coords:
            if isinstance(value, (list, tuple)):
                flattened.extend(Canvas._flatten_coords(value))
                continue
            try:
                flattened.append(float(value))
            except (TypeError, ValueError):
                continue
        return flattened

    @staticmethod
    def _normalize_color(value: object) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _normalize_dash(value: object) -> list[float] | None:
        if value is None:
            return None
        tokens: Sequence[Any]
        if isinstance(value, str):
            tokens = value.replace(",", " ").split()
        elif isinstance(value, (list, tuple)):
            tokens = list(value)
        else:
            tokens = [value]
        result: list[float] = []
        for token in tokens:
            try:
                result.append(float(token))
            except (TypeError, ValueError):
                continue
        return result or None

    @staticmethod
    def _extract_tags(options: dict[str, Any]) -> set[str]:
        tags_value = options.pop("tags", None)
        if tags_value is None:
            tags_value = options.pop("tag", None)
        if tags_value is None:
            return set()
        if isinstance(tags_value, (list, tuple, set)):
            return {str(tag) for tag in tags_value if str(tag)}
        return {str(tags_value)} if str(tags_value) else set()

    @staticmethod
    def _normalize_item_options(
        options: dict[str, Any],
        item_type: str,
    ) -> dict[str, Any]:
        normalized: dict[str, Any] = {
            key: value for key, value in options.items() if not callable(value)
        }
        if "fill" in normalized:
            normalized["fill"] = Canvas._normalize_color(normalized["fill"])
        if "outline" in normalized:
            normalized["outline"] = Canvas._normalize_color(normalized["outline"])
        if "image" in normalized:
            image_value = normalized.get("image")
            if isinstance(image_value, dict) and image_value.get("src"):
                normalized["image"] = image_value
            else:
                normalized["image"] = (
                    resolve_image(image_value) if image_value is not None else None
                )
        if "anchor" in normalized and normalized["anchor"] is not None:
            normalized["anchor"] = str(normalized["anchor"])
        if "window_id" in normalized and normalized["window_id"] is not None:
            normalized["window_id"] = str(normalized["window_id"])
        if "width" in normalized:
            try:
                normalized["width"] = float(normalized["width"])
            except (TypeError, ValueError):
                normalized.pop("width")
        if "height" in normalized:
            try:
                normalized["height"] = float(normalized["height"])
            except (TypeError, ValueError):
                normalized.pop("height")
        if "dash" in normalized:
            normalized["dash"] = Canvas._normalize_dash(normalized["dash"])
        if "capstyle" in normalized:
            normalized["capstyle"] = str(normalized["capstyle"])
        if "joinstyle" in normalized:
            normalized["joinstyle"] = str(normalized["joinstyle"])
        if "start" in normalized:
            try:
                normalized["start"] = float(normalized["start"])
            except (TypeError, ValueError):
                normalized.pop("start")
        if "extent" in normalized:
            try:
                normalized["extent"] = float(normalized["extent"])
            except (TypeError, ValueError):
                normalized.pop("extent")
        if "style" in normalized:
            normalized["style"] = str(normalized["style"])
        if "state" in normalized:
            normalized["state"] = str(normalized["state"])
        if "font" in normalized:
            normalized.update(_parse_font(normalized.pop("font")))
        if item_type == "text":
            if "text" in normalized:
                normalized["text"] = str(normalized["text"])
            if "anchor" in normalized:
                normalized["anchor"] = str(normalized["anchor"])
            if "justify" in normalized:
                normalized["justify"] = str(normalized["justify"])
        return normalized


def _parse_font(font: object) -> dict[str, Any]:
    if isinstance(font, str):
        return {"font_family": font}
    if isinstance(font, (list, tuple)):
        tokens = list(font)
        if not tokens:
            return {}
        if isinstance(tokens[0], str) and str(tokens[0]).startswith("-"):
            result: dict[str, Any] = {}
            index = 0
            while index + 1 < len(tokens):
                key = str(tokens[index]).lstrip("-").lower()
                value = tokens[index + 1]
                if key == "size":
                    try:
                        result["font_size"] = int(value)
                    except (TypeError, ValueError):
                        pass
                elif key == "weight":
                    result["font_weight"] = str(value)
                elif key == "family":
                    result["font_family"] = str(value)
                index += 2
            return result
        result = {"font_family": str(tokens[0])}
        if len(tokens) > 1:
            try:
                result["font_size"] = int(tokens[1])
            except (TypeError, ValueError):
                pass
        return result
    return {}


def _parse_scrollregion(value: object) -> tuple[float, float, float, float] | None:
    if value is None:
        return None
    if isinstance(value, str):
        tokens = value.replace(",", " ").split()
    elif isinstance(value, (list, tuple)):
        tokens = list(value)
    else:
        return None
    if len(tokens) < 4:
        return None
    coords: list[float] = []
    for token in tokens[:4]:
        try:
            coords.append(float(token))
        except (TypeError, ValueError):
            return None
    return (coords[0], coords[1], coords[2], coords[3])


def _clamp_fraction(value: float) -> float:
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value


def _clamp_scroll(
    offset: float,
    start: float,
    end: float,
    viewport: int,
) -> float:
    span = end - start
    if span <= 0:
        return start
    max_offset = end - max(0.0, float(viewport))
    if max_offset < start:
        return start
    if offset < start:
        return start
    if offset > max_offset:
        return max_offset
    return offset


def _item_bbox(
    item: _CanvasItem,
    window_refs: dict[str, Widget],
) -> tuple[float, float, float, float] | None:
    coords = item.coords
    if not coords:
        return None
    item_type = item.item_type
    width: float | None
    height: float | None
    if item_type in {"line", "polygon"}:
        if len(coords) < 2:
            return None
        xs = coords[0::2]
        ys = coords[1::2]
        if not xs or not ys:
            return None
        return (min(xs), min(ys), max(xs), max(ys))
    if item_type in {"rectangle", "oval", "arc"}:
        if len(coords) < 4:
            return None
        x0, y0, x1, y1 = coords[0], coords[1], coords[2], coords[3]
        return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    if item_type == "text":
        if len(coords) < 2:
            return None
        options = item.options
        text = str(options.get("text", ""))
        lines = text.splitlines() or [""]
        font_size = _coerce_float(options.get("font_size")) or 12.0
        line_height = font_size * 1.2
        max_line = max(len(line) for line in lines)
        width = max_line * font_size * 0.6
        height = line_height * len(lines)
        return _anchor_bbox(coords[0], coords[1], width, height, options.get("anchor"))
    if item_type == "image":
        if len(coords) < 2:
            return None
        options = item.options
        image_payload = options.get("image")
        width = None
        height = None
        if isinstance(image_payload, dict):
            width = _coerce_float(image_payload.get("width"))
            height = _coerce_float(image_payload.get("height"))
        if width is None or height is None:
            return None
        return _anchor_bbox(coords[0], coords[1], width, height, options.get("anchor"))
    if item_type == "window":
        if len(coords) < 2:
            return None
        options = item.options
        width = _coerce_float(options.get("width"))
        height = _coerce_float(options.get("height"))
        if (width is None or height is None) and options.get("window_id"):
            widget = window_refs.get(str(options.get("window_id")))
            if widget:
                width = width or float(widget.winfo_width() or widget.winfo_reqwidth())
                height = height or float(
                    widget.winfo_height() or widget.winfo_reqheight()
                )
        if width is None or height is None:
            return None
        return _anchor_bbox(coords[0], coords[1], width, height, options.get("anchor"))
    return None


def _anchor_bbox(
    x: float,
    y: float,
    width: float,
    height: float,
    anchor: object | None,
) -> tuple[float, float, float, float]:
    key = str(anchor or "center").lower()
    if key in {"n", "north"}:
        x0 = x - width / 2
        y0 = y
    elif key in {"ne", "northeast"}:
        x0 = x - width
        y0 = y
    elif key in {"e", "east"}:
        x0 = x - width
        y0 = y - height / 2
    elif key in {"se", "southeast"}:
        x0 = x - width
        y0 = y - height
    elif key in {"s", "south"}:
        x0 = x - width / 2
        y0 = y - height
    elif key in {"sw", "southwest"}:
        x0 = x
        y0 = y - height
    elif key in {"w", "west"}:
        x0 = x
        y0 = y - height / 2
    elif key in {"nw", "northwest"}:
        x0 = x
        y0 = y
    else:
        x0 = x - width / 2
        y0 = y - height / 2
    return (x0, y0, x0 + width, y0 + height)


def _coerce_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
