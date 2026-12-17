"""Highcharts spider chart synced with Tk sliders using grid layout."""

from __future__ import annotations

import json
from argparse import ArgumentParser, BooleanOptionalAction
from dataclasses import dataclass


def _parse_use_tkinter(default: bool) -> bool:
    parser = ArgumentParser()
    parser.add_argument(
        "--use-tkinter",
        action=BooleanOptionalAction,
        default=default,
        help="Use tkinter instead of tkwebview.",
    )
    args, _ = parser.parse_known_args()
    return args.use_tkinter


USE_TKINTER = _parse_use_tkinter(default=False)

if USE_TKINTER:
    import tkinter as tk
else:
    import tkwebview as tk

DoubleVar = tk.DoubleVar
Frame = tk.Frame
Label = tk.Label
LabelFrame = tk.LabelFrame
Scale = tk.Scale
StringVar = tk.StringVar
Tk = tk.Tk


@dataclass(frozen=True)
class Metric:
    key: str
    label: str
    min: float
    max: float
    step: float
    unit: str
    initial: float


METRICS = [
    Metric(
        key="loc",
        label="Line of code count",
        min=50_000,
        max=500_000,
        step=5_000,
        unit="lines",
        initial=180_000,
    ),
    Metric(
        key="prs",
        label="Pull request count",
        min=0,
        max=400,
        step=1,
        unit="PRs",
        initial=120,
    ),
    Metric(
        key="ai_pct",
        label="AI write code percentage",
        min=0,
        max=100,
        step=1,
        unit="%",
        initial=42,
    ),
    Metric(
        key="ai_run",
        label="Longest run AI task (min)",
        min=0,
        max=240,
        step=1,
        unit="min",
        initial=75,
    ),
    Metric(
        key="tokens",
        label="Token usage",
        min=1_000_000,
        max=1_000_000_000,
        step=1_000_000,
        unit="tokens",
        initial=250_000_000,
    ),
    Metric(
        key="junior",
        label="Number of junior layoffs",
        min=0,
        max=120,
        step=1,
        unit="people",
        initial=18,
    ),
]


def _format_metric(metric: Metric, value: float) -> str:
    if metric.unit == "%":
        return f"{value:.0f}%"
    if metric.unit == "min":
        return f"{value:.0f} min"
    if metric.unit:
        return f"{value:,.0f} {metric.unit}"
    return f"{value:,.0f}"


def _build_chart_config(values: dict[str, float]) -> dict[str, object]:
    return {
        "title": "Spider chart sync",
        "subtitle": "Drag points to update the sliders",
        "seriesName": "2026 quality matrix",
        "metrics": [
            {
                "key": metric.key,
                "label": metric.label,
                "min": metric.min,
                "max": metric.max,
                "step": metric.step,
                "unit": metric.unit,
            }
            for metric in METRICS
        ],
        "values": values,
    }


def main() -> None:
    root = Tk()
    root.title("Highcharts spider chart + Tk sliders")
    root.geometry("1200x720")

    container = Frame(root)
    container.grid(row=0, column=0, padx=16, pady=16, sticky="nsew")
    root.rowconfigure(0, weight=1)
    root.columnconfigure(0, weight=1)

    container.columnconfigure(0, weight=2)
    container.columnconfigure(1, weight=3)
    container.rowconfigure(1, weight=1)

    header_var = StringVar(value="2026 Software quality matric according to X")
    header = Label(container, textvariable=header_var)
    header.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

    controls = LabelFrame(container, text="Inputs")
    controls.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
    controls.columnconfigure(1, weight=1)
    controls.columnconfigure(2, minsize=140)

    chart_frame = LabelFrame(container, text="Spider chart")
    chart_frame.grid(row=1, column=1, sticky="nsew")
    chart_frame.rowconfigure(0, weight=1)
    chart_frame.columnconfigure(0, weight=1)

    chart_host = Frame(chart_frame)
    chart_host.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

    status_var = StringVar(
        value="Drag the spider chart to sync values back into Tk.",
    )
    status_label = Label(container, textvariable=status_var)
    status_label.grid(row=2, column=0, columnspan=2, sticky="w", pady=(12, 0))

    metric_vars: dict[str, DoubleVar] = {}
    metric_readouts: dict[str, StringVar] = {}

    def update_readouts() -> None:
        for metric in METRICS:
            value = metric_vars[metric.key].get()
            metric_readouts[metric.key].set(_format_metric(metric, value))

    def collect_values() -> dict[str, float]:
        return {metric.key: metric_vars[metric.key].get() for metric in METRICS}

    def call_spider(script: str) -> None:
        if USE_TKINTER:
            return
        root.dojavascript(
            "window.tkvSpiderModule = window.tkvSpiderModule || "
            "import('/assets/spider_chart.js');"
            f"window.tkvSpiderModule.then((mod) => {{ {script} }});",
        )

    def update_chart_from_sliders() -> None:
        if USE_TKINTER:
            return
        values = collect_values()
        call_spider(
            "mod.updateSpider("
            f"{json.dumps(chart_host.widget_id)}, {json.dumps(values)}, "
            "{ silent: true }"
            ");",
        )

    def handle_slider(_value: object) -> None:
        update_readouts()
        update_chart_from_sliders()

    def handle_spider_event(payload: dict[str, object]) -> None:
        raw_values = payload.get("values")
        if not isinstance(raw_values, dict):
            return
        updated: dict[str, float] = {}
        for metric in METRICS:
            if metric.key not in raw_values:
                continue
            try:
                value = float(raw_values[metric.key])
            except (TypeError, ValueError):
                continue
            metric_vars[metric.key].set(value)
            updated[metric.key] = value
        if updated:
            update_readouts()
            summary = "; ".join(
                f"{metric.label}: {_format_metric(metric, updated[metric.key])}"
                for metric in METRICS
                if metric.key in updated
            )
            status_var.set(f"Chart synced: {summary}")

    def handle_spider_hello(payload: dict[str, object]) -> None:
        message = payload.get("data")
        resolved = str(message) if message else "hello"
        header_var.set(resolved)
        status_var.set(resolved)

    for row, metric in enumerate(METRICS):
        variable = DoubleVar(value=metric.initial)
        metric_vars[metric.key] = variable
        metric_readouts[metric.key] = StringVar(
            value=_format_metric(metric, metric.initial),
        )

        Label(controls, text=metric.label).grid(
            row=row, column=0, sticky="w", padx=6, pady=6
        )
        if USE_TKINTER:
            scale = Scale(
                controls,
                from_=metric.min,
                to=metric.max,
                orient="horizontal",
                variable=variable,
                command=handle_slider,
                resolution=metric.step,
            )
        else:
            scale = Scale(
                controls,
                from_=metric.min,
                to=metric.max,
                orient="horizontal",
                variable=variable,
                command=handle_slider,
                name=metric.key,
            )
            scale.configure(step=metric.step)
        scale.grid(row=row, column=1, sticky="ew", padx=6, pady=6)
        Label(controls, textvariable=metric_readouts[metric.key]).grid(
            row=row, column=2, sticky="e", padx=6, pady=6
        )

    update_readouts()

    if USE_TKINTER:
        status_var.set(
            "Spider chart is available only in tkwebview mode (--no-use-tkinter)."
        )
    else:
        chart_host.bind("spider-change", handle_spider_event)
        chart_host.bind("spider-hello", handle_spider_hello)
        chart_options = _build_chart_config(collect_values())
        call_spider(
            "mod.mountSpider("
            f"{json.dumps(chart_host.widget_id)}, {json.dumps(chart_options)}"
            ");",
        )

    root.mainloop()


if __name__ == "__main__":
    main()
