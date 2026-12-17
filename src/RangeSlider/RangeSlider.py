"""Range slider widgets with webview support."""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Sequence
from typing import Any, Literal, Protocol, Union

Number = Union[float, int]
ValueSideHorizontal = Literal["TOP", "BOTTOM"]
ValueSideVertical = Literal["LEFT", "RIGHT"]


class _VariableLike(Protocol):
    def get(self) -> Number: ...

    def set(self, value: Number) -> None: ...


def _resolve_backend() -> tuple[Any, Any]:
    alias = sys.modules.get("tk_alias")
    if alias is not None:
        tk_module = getattr(alias, "tk", None)
        ttk_module = getattr(alias, "ttk", None)
        if tk_module is not None and ttk_module is not None:
            return tk_module, ttk_module
    tk_module = sys.modules.get("tkwebview")
    if tk_module is not None:
        from tkwebview import ttk as ttk_module

        return tk_module, ttk_module
    return None, None


def _is_webview_module(module: object) -> bool:
    return getattr(module, "__name__", "") == "tkwebview"


def _parse_precision(format_spec: str) -> int:
    match = re.search(r"\.(\d+)", format_spec)
    if not match:
        return 0
    try:
        return max(0, int(match.group(1)))
    except ValueError:
        return 0


class _NoRenderWidget:
    widget_id = ""

    def grid(self, *args: object, **kwargs: object) -> None:
        _ = args, kwargs

    def pack(self, *args: object, **kwargs: object) -> None:
        _ = args, kwargs

    def place(self, *args: object, **kwargs: object) -> None:
        _ = args, kwargs

    def destroy(self) -> None:
        return None

    def configure(self, **kwargs: object) -> None:
        _ = kwargs

    def config(self, **kwargs: object) -> None:
        _ = kwargs

    def cget(self, option: str) -> object | None:
        _ = option
        return None

    def winfo_width(self) -> int:
        return 0

    def winfo_height(self) -> int:
        return 0

    def winfo_reqwidth(self) -> int:
        return 0

    def winfo_reqheight(self) -> int:
        return 0

    def winfo_x(self) -> int:
        return 0

    def winfo_y(self) -> int:
        return 0

    def winfo_rootx(self) -> int:
        return 0

    def winfo_rooty(self) -> int:
        return 0

    def winfo_exists(self) -> int:
        return 0

    def winfo_manager(self) -> str:
        return ""

    def winfo_geometry(self) -> str:
        return "0x0+0+0"

    def update_idletasks(self) -> None:
        return None


class _RangeSliderBase:
    def __init__(
        self,
        master: object,
        variables: Sequence[_VariableLike],
        *,
        width: int,
        height: int,
        min_val: Number,
        max_val: Number,
        value_side: str,
        orient: str,
        show_value: bool,
        digit_precision: str,
        suffix: str,
        step_size: Number,
        cross_each_other: bool,
    ) -> None:
        if len(variables) != 2:
            raise ValueError("RangeSlider expects two variables.")
        self.master = master
        self._variables = variables
        self._min_val = float(min_val)
        self._max_val = float(max_val)
        self._value_side = value_side
        self._orient = orient
        self._show_value = show_value
        self._precision = _parse_precision(digit_precision)
        self._suffix = suffix
        self._step_size = float(step_size)
        self._cross_each_other = cross_each_other
        self._syncing = False
        self._values = [float(variables[0].get()), float(variables[1].get())]
        tk_module, ttk_module = _resolve_backend()
        self._is_webview = _is_webview_module(tk_module)
        if self._is_webview:
            self._widget: Any = ttk_module.Frame(master, width=width, height=height)
            self._bridge = getattr(self._widget, "bridge", None)
            self._widget_id = getattr(self._widget, "widget_id", "")
            self._init_webview_slider()
            self._register_variable_traces()
        else:
            self._widget = _NoRenderWidget()
            self._bridge = None
            self._widget_id = ""

    @property
    def widget_id(self) -> str:
        """Return the underlying widget's id, or ``""`` without a webview backend."""
        return self._widget_id

    def grid(self, *args: object, **kwargs: object) -> None:
        """Position the slider with the grid geometry manager."""
        self._widget.grid(*args, **kwargs)

    def pack(self, *args: object, **kwargs: object) -> None:
        """Position the slider with the pack geometry manager."""
        self._widget.pack(*args, **kwargs)

    def place(self, *args: object, **kwargs: object) -> None:
        """Position the slider with the place geometry manager."""
        self._widget.place(*args, **kwargs)

    def destroy(self) -> None:
        """Destroy the underlying slider widget."""
        self._widget.destroy()

    def configure(self, **kwargs: object) -> None:
        """Configure the underlying slider widget's options."""
        self._widget.configure(**kwargs)

    def config(self, **kwargs: object) -> None:
        """Alias for ``configure``."""
        self._widget.config(**kwargs)

    def cget(self, option: str) -> object | None:
        """Return an option value from the underlying slider widget."""
        value: object | None = self._widget.cget(option)
        return value

    def __getattr__(self, name: str) -> object:
        return getattr(self._widget, name)

    def getValues(self) -> list[Number]:
        """Return the current ``[low, high]`` pair read from the variables."""
        self._values = [
            float(self._variables[0].get()),
            float(self._variables[1].get()),
        ]
        return [self._values[0], self._values[1]]

    def forceValues(self, values: Sequence[Number]) -> None:
        """Set both slider values programmatically.

        Raises ValueError unless exactly two values within the slider range
        are given.
        """
        if len(values) != 2:
            raise ValueError(
                f"forceValues expects exactly two values, got {len(values)}"
            )
        out_of_range = [
            value
            for value in values
            if not self._min_val <= float(value) <= self._max_val
        ]
        if out_of_range:
            raise ValueError(
                f"forceValues values must be within "
                f"[{self._min_val}, {self._max_val}], got {out_of_range}"
            )
        self._set_values(float(values[0]), float(values[1]), update_webview=True)

    def getPos(self) -> list[float]:
        """Return the values as ``[0, 1]`` fractions, or zeros if min equals max."""
        self.getValues()
        if self._max_val == self._min_val:
            return [0.0, 0.0]
        return [
            (self._values[0] - self._min_val) / (self._max_val - self._min_val),
            (self._values[1] - self._min_val) / (self._max_val - self._min_val),
        ]

    def forcePos(self, pos: Sequence[float]) -> None:
        """Set both values from ``[0, 1]`` range fractions.

        Raises ValueError unless exactly two fractions within ``[0, 1]`` are
        given.
        """
        if len(pos) != 2:
            raise ValueError(f"forcePos expects exactly two values, got {len(pos)}")
        out_of_range = [value for value in pos if not 0 <= float(value) <= 1]
        if out_of_range:
            raise ValueError(
                f"forcePos values must be within [0, 1], got {out_of_range}"
            )
        if self._max_val == self._min_val:
            values = [self._min_val, self._max_val]
        else:
            values = [
                self._min_val + float(pos[0]) * (self._max_val - self._min_val),
                self._min_val + float(pos[1]) * (self._max_val - self._min_val),
            ]
        self._set_values(values[0], values[1], update_webview=True)

    def _register_variable_traces(self) -> None:
        for variable in self._variables:
            if hasattr(variable, "trace_add"):
                variable.trace_add("write", self._sync_from_variables)

    def _sync_from_variables(self, *_: object) -> None:
        if self._syncing:
            return
        low = float(self._variables[0].get())
        high = float(self._variables[1].get())
        low, high = self._apply_cross_constraint(low, high, source="min")
        self._set_values(low, high, update_webview=True, update_variables=False)

    def _apply_cross_constraint(
        self, low: float, high: float, *, source: str
    ) -> tuple[float, float]:
        if self._cross_each_other:
            return low, high
        if low <= high:
            return low, high
        if source == "min":
            return high, high
        return low, low

    def _set_values(
        self,
        low: float,
        high: float,
        *,
        update_webview: bool,
        update_variables: bool = True,
    ) -> None:
        low, high = self._apply_cross_constraint(low, high, source="min")
        self._values = [low, high]
        if update_variables:
            self._syncing = True
            try:
                if float(self._variables[0].get()) != low:
                    self._variables[0].set(low)
                if float(self._variables[1].get()) != high:
                    self._variables[1].set(high)
            finally:
                self._syncing = False
        if update_webview:
            self._update_webview_values(low, high)

    def _init_webview_slider(self) -> None:
        if not self._bridge or not self._widget_id:
            return
        config = {
            "min": self._min_val,
            "max": self._max_val,
            "step": self._step_size if self._step_size > 0 else None,
            "valueMin": self._values[0],
            "valueMax": self._values[1],
            "orient": self._orient,
            "precision": self._precision,
            "suffix": self._suffix,
            "showValue": self._show_value,
            "valueSide": self._value_side,
            "cross": self._cross_each_other,
        }
        script = _build_range_slider_script(self._widget_id, config, init=True)
        self._bridge.send_command({"type": "javascript", "script": script})
        self._bridge.register_callback(
            self._widget_id,
            "range-change",
            self._handle_range_change,
            add=True,
            internal=True,
        )

    def _update_webview_values(self, low: float, high: float) -> None:
        if not self._bridge or not self._widget_id:
            return
        config = {"valueMin": low, "valueMax": high}
        script = _build_range_slider_script(self._widget_id, config, init=False)
        self._bridge.send_command({"type": "javascript", "script": script})

    def _handle_range_change(self, payload: object) -> None:
        if self._syncing:
            return
        if not isinstance(payload, dict):
            return
        low = payload.get("min")
        high = payload.get("max")
        if low is None or high is None:
            return
        try:
            low_value = float(low)
            high_value = float(high)
        except (TypeError, ValueError):
            return
        self._set_values(low_value, high_value, update_webview=False)


_RANGE_SLIDER_SCRIPT_HELPERS = (
    "const host = document.querySelector(`[data-widget-id='${widgetId}']`);"
    "if (!host) { return; }"
    "const toNumber = (value, fallback) => {"
    "  const parsed = Number(value);"
    "  return Number.isFinite(parsed) ? parsed : fallback;"
    "};"
    "const clamp = (value, min, max) => Math.min(Math.max(value, min), max);"
    "const formatValue = (value, precision, suffix) => {"
    "  if (!Number.isFinite(value)) { return ''; }"
    "  const digits = Number.isFinite(precision) ? Math.max(0, precision) : 0;"
    "  return value.toFixed(digits) + (suffix || '');"
    "};"
)

_RANGE_SLIDER_SCRIPT_UPDATE_STATE = (
    "const updateState = (state, values, emit) => {"
    "  const minVal = values.min;"
    "  const maxVal = values.max;"
    "  if (state.minInput) { state.minInput.value = String(minVal); }"
    "  if (state.maxInput) { state.maxInput.value = String(maxVal); }"
    "  const span = state.max - state.min;"
    "  const minPct = span ? ((minVal - state.min) / span) * 100 : 0;"
    "  const maxPct = span ? ((maxVal - state.min) / span) * 100 : 0;"
    "  host.style.setProperty('--range-start', `${minPct}%`);"
    "  host.style.setProperty('--range-end', `${maxPct}%`);"
    "  if (state.minLabel) { state.minLabel.textContent = "
    "formatValue(minVal, state.precision, state.suffix); }"
    "  if (state.maxLabel) { state.maxLabel.textContent = "
    "formatValue(maxVal, state.precision, state.suffix); }"
    "  state.currentMin = minVal;"
    "  state.currentMax = maxVal;"
    "  if (emit && window.tkvSendEvent) {"
    "    window.tkvSendEvent(widgetId, 'range-change', "
    "{ min: minVal, max: maxVal, source: emit });"
    "  }"
    "};"
)

_RANGE_SLIDER_SCRIPT_APPLY_CONFIG = (
    "const applyConfig = (state, next) => {"
    "  if (!next) { return; }"
    "  if (next.min !== undefined && next.min !== null) { "
    "state.min = toNumber(next.min, state.min); }"
    "  if (next.max !== undefined && next.max !== null) { "
    "state.max = toNumber(next.max, state.max); }"
    "  if (next.step !== undefined) { state.step = next.step; }"
    "  if (next.precision !== undefined && next.precision !== null) { "
    "state.precision = toNumber(next.precision, state.precision); }"
    "  if (next.suffix !== undefined) { state.suffix = next.suffix || ''; }"
    "  if (next.cross !== undefined && next.cross !== null) { "
    "state.cross = Boolean(next.cross); }"
    "  if (next.orient) { state.orient = String(next.orient); }"
    "  if (next.showValue !== undefined) { "
    "state.showValue = Boolean(next.showValue); }"
    "  if (next.valueSide) { state.valueSide = String(next.valueSide); }"
    "  if (state.minInput) {"
    "    state.minInput.min = String(state.min);"
    "    state.minInput.max = String(state.max);"
    "    state.minInput.step = state.step ? String(state.step) : 'any';"
    "  }"
    "  if (state.maxInput) {"
    "    state.maxInput.min = String(state.min);"
    "    state.maxInput.max = String(state.max);"
    "    state.maxInput.step = state.step ? String(state.step) : 'any';"
    "  }"
    "  host.classList.toggle('tkv-range-slider--vertical', "
    "state.orient === 'vertical');"
    "  host.classList.toggle('tkv-range-slider--horizontal', "
    "state.orient !== 'vertical');"
    "  host.classList.remove('tkv-range-slider--value-top', "
    "'tkv-range-slider--value-bottom', 'tkv-range-slider--value-left', "
    "'tkv-range-slider--value-right');"
    "  const side = String(state.valueSide || '').toLowerCase();"
    "  if (side === 'top') { host.classList.add('tkv-range-slider--value-top'); }"
    "  else if (side === 'bottom') { "
    "host.classList.add('tkv-range-slider--value-bottom'); }"
    "  else if (side === 'right') { "
    "host.classList.add('tkv-range-slider--value-right'); }"
    "  else { host.classList.add('tkv-range-slider--value-left'); }"
    "  host.dataset.tkvRangeShowValue = state.showValue ? 'true' : 'false';"
    "};"
)

_RANGE_SLIDER_SCRIPT_ENSURE_STATE = (
    "const ensureState = () => {"
    "  if (host.tkvRangeSlider) { return host.tkvRangeSlider; }"
    "  host.classList.add('tkv-range-slider-host');"
    "  host.innerHTML = "
    "    \"<div class='tkv-range-slider__rail'></div>\" +"
    "    \"<div class='tkv-range-slider__fill'></div>\" +"
    "    \"<input class='tkv-range-slider__input "
    "tkv-range-slider__input--min' type='range' />\" +"
    "    \"<input class='tkv-range-slider__input "
    "tkv-range-slider__input--max' type='range' />\" +"
    "    \"<div class='tkv-range-slider__values'>\" +"
    "      \"<span class='tkv-range-slider__value "
    "tkv-range-slider__value--min'></span>\" +"
    "      \"<span class='tkv-range-slider__value "
    "tkv-range-slider__value--max'></span>\" +"
    '    "</div>";'
    "  const state = {"
    "    minInput: host.querySelector('.tkv-range-slider__input--min'),"
    "    maxInput: host.querySelector('.tkv-range-slider__input--max'),"
    "    minLabel: host.querySelector('.tkv-range-slider__value--min'),"
    "    maxLabel: host.querySelector('.tkv-range-slider__value--max'),"
    "    min: 0, max: 1, step: null, precision: 0, suffix: '',"
    "    currentMin: 0, currentMax: 1, orient: 'horizontal',"
    "    showValue: true, valueSide: 'top', cross: false,"
    "  };"
    "  const handleInput = (source) => {"
    "    let minVal = toNumber(state.minInput?.value, state.currentMin);"
    "    let maxVal = toNumber(state.maxInput?.value, state.currentMax);"
    "    minVal = clamp(minVal, state.min, state.max);"
    "    maxVal = clamp(maxVal, state.min, state.max);"
    "    if (!state.cross && minVal > maxVal) {"
    "      if (source === 'min') { minVal = maxVal; } else { maxVal = minVal; }"
    "    }"
    "    updateState(state, { min: minVal, max: maxVal }, source);"
    "  };"
    "  state.minInput?.addEventListener('input', () => handleInput('min'));"
    "  state.maxInput?.addEventListener('input', () => handleInput('max'));"
    "  host.tkvRangeSlider = {"
    "    state,"
    "    applyConfig: (next) => applyConfig(state, next),"
    "    setValues: (minVal, maxVal) => "
    "updateState(state, { min: minVal, max: maxVal }, false),"
    "  };"
    "  return host.tkvRangeSlider;"
    "};"
)

_RANGE_SLIDER_SCRIPT_APPLY_VALUES = (
    "const slider = ensureState();"
    "applyConfig(slider.state, config);"
    "if (config.valueMin !== undefined || config.valueMax !== undefined) {"
    "  const minVal = toNumber(config.valueMin, slider.state.currentMin);"
    "  const maxVal = toNumber(config.valueMax, slider.state.currentMax);"
    "  slider.setValues(minVal, maxVal);"
    "}"
)


def _build_range_slider_script(
    widget_id: str,
    config: dict[str, Any],
    *,
    init: bool,
) -> str:
    """Build the JavaScript that mounts or updates one range slider."""
    payload = json.dumps(config)
    widget_literal = json.dumps(widget_id)
    mode = "init" if init else "update"
    return (
        "(() => {"
        f"const widgetId = {widget_literal};"
        f"const config = {payload};"
        + _RANGE_SLIDER_SCRIPT_HELPERS
        + _RANGE_SLIDER_SCRIPT_UPDATE_STATE
        + _RANGE_SLIDER_SCRIPT_APPLY_CONFIG
        + _RANGE_SLIDER_SCRIPT_ENSURE_STATE
        + _RANGE_SLIDER_SCRIPT_APPLY_VALUES
        + f"if ('{mode}' === 'init') {{"
        "  const initMin = toNumber(config.valueMin, slider.state.currentMin);"
        "  const initMax = toNumber(config.valueMax, slider.state.currentMax);"
        "  slider.setValues(initMin, initMax);"
        "}"
        "})();"
    )


class RangeSliderH(_RangeSliderBase):
    """Horizontal range slider driven by two linked variables."""

    def __init__(
        self,
        master: object,
        variables: Sequence[_VariableLike],
        Width: int = 400,
        Height: int = 80,
        min_val: Number = 0,
        max_val: Number = 1,
        padX: int = 3,
        image_anchorR: object | None = None,
        image_anchorL: object | None = None,
        imageL: object | None = None,
        imageR: object | None = None,
        auto: bool = True,
        line_width: int = 3,
        bar_radius: int = 10,
        bar_color_inner: str = "#5c8a8a",
        line_s_color: str = "#0a50ff",
        bar_color_outer: str = "#c2d6d6",
        line_color: str = "#476b6b",
        bgColor: str = "#ffffff",
        step_marker_color: str = "#ffffff",
        font_color: str = "#000000",
        show_value: bool = True,
        digit_precision: str = ".1f",
        valueSide: ValueSideHorizontal = "TOP",
        font_family: str = "Times",
        font_size: int = 16,
        suffix: str = "",
        step_size: Number = 0,
        step_marker: bool = False,
        cross_each_other: bool = False,
    ) -> None:
        _ = (
            padX,
            image_anchorR,
            image_anchorL,
            imageL,
            imageR,
            auto,
            line_width,
            bar_radius,
            bar_color_inner,
            line_s_color,
            bar_color_outer,
            line_color,
            bgColor,
            step_marker_color,
            font_color,
            font_family,
            font_size,
            step_marker,
        )
        super().__init__(
            master,
            variables,
            width=Width,
            height=Height,
            min_val=min_val,
            max_val=max_val,
            value_side=valueSide,
            orient="horizontal",
            show_value=show_value,
            digit_precision=digit_precision,
            suffix=suffix,
            step_size=step_size,
            cross_each_other=cross_each_other,
        )


class RangeSliderV(_RangeSliderBase):
    """Vertical range slider driven by two linked variables."""

    def __init__(
        self,
        master: object,
        variables: Sequence[_VariableLike],
        Width: int = 80,
        Height: int = 400,
        min_val: Number = 0,
        max_val: Number = 1,
        padY: int = 3,
        image_anchorU: object | None = None,
        image_anchorL: object | None = None,
        imageL: object | None = None,
        imageU: object | None = None,
        auto: bool = True,
        line_width: int = 3,
        bar_radius: int = 10,
        bar_color_inner: str = "#5c8a8a",
        line_s_color: str = "#0a50ff",
        bar_color_outer: str = "#c2d6d6",
        line_color: str = "#476b6b",
        bgColor: str = "#ffffff",
        step_marker_color: str = "#ffffff",
        font_color: str = "#000000",
        show_value: bool = True,
        digit_precision: str = ".1f",
        valueSide: ValueSideVertical = "LEFT",
        font_family: str = "Times",
        font_size: int = 16,
        suffix: str = "",
        step_size: Number = 0,
        step_marker: bool = False,
        cross_each_other: bool = False,
    ) -> None:
        _ = (
            padY,
            image_anchorU,
            image_anchorL,
            imageL,
            imageU,
            auto,
            line_width,
            bar_radius,
            bar_color_inner,
            line_s_color,
            bar_color_outer,
            line_color,
            bgColor,
            step_marker_color,
            font_color,
            font_family,
            font_size,
            step_marker,
        )
        super().__init__(
            master,
            variables,
            width=Width,
            height=Height,
            min_val=min_val,
            max_val=max_val,
            value_side=valueSide,
            orient="vertical",
            show_value=show_value,
            digit_precision=digit_precision,
            suffix=suffix,
            step_size=step_size,
            cross_each_other=cross_each_other,
        )
