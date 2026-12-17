"""Matplotlib patches controlled by Tk sliders using grid layout."""

from __future__ import annotations

from argparse import ArgumentParser, BooleanOptionalAction
from typing import Callable

from matplotlib.backend_bases import MouseEvent
from matplotlib.figure import Figure
from matplotlib.patches import Circle, Rectangle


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

    from matplotlib.backends.backend_tkagg import (
        FigureCanvasTkAgg,
        NavigationToolbar2Tk,
    )
else:
    import tkwebview as tk
    from tkwebview.matplotlib import FigureCanvasTkAgg, NavigationToolbar2Tk

DoubleVar = tk.DoubleVar
Frame = tk.Frame
Label = tk.Label
LabelFrame = tk.LabelFrame
Scale = tk.Scale
StringVar = tk.StringVar
Tk = tk.Tk

PLOT_MIN = 0.0
PLOT_MAX = 10.0
RECT_WIDTH = 3.0
RECT_HEIGHT = 2.0
CIRCLE_RADIUS = 1.25


def _maybe_name(name: str) -> dict[str, str]:
    if USE_TKINTER:
        return {}
    return {"name": name}


def _add_slider(
    parent: object,
    row: int,
    text: str,
    variable: DoubleVar,
    *,
    name: str,
    from_: float,
    to: float,
    command: Callable[[float], None],
) -> None:
    Label(parent, text=text, **_maybe_name(f"{name}-label")).grid(
        row=row, column=0, sticky="w", padx=8, pady=6
    )
    scale = Scale(
        parent,
        from_=from_,
        to=to,
        orient="horizontal",
        variable=variable,
        command=command,
        **_maybe_name(name),
    )
    scale.grid(row=row, column=1, sticky="ew", padx=8, pady=6)


def main() -> None:
    root = Tk()
    root.title("Matplotlib patches with grid + sliders")
    root.geometry("980x640")

    container = Frame(root)
    container.grid(row=0, column=0, padx=16, pady=16, sticky="nsew")
    root.rowconfigure(0, weight=1)
    root.columnconfigure(0, weight=1)

    container.rowconfigure(1, weight=1)
    container.columnconfigure(0, weight=3)
    container.columnconfigure(1, weight=2)

    header = Label(container, text="Grid layout with Tk-controlled Matplotlib patches")
    header.grid(row=0, column=0, columnspan=2, pady=(0, 12))

    plot_frame = Frame(container)
    plot_frame.grid(row=1, column=0, sticky="nsew")
    plot_frame.rowconfigure(1, weight=1)
    plot_frame.columnconfigure(0, weight=1)

    fig = Figure(figsize=(5, 4), dpi=100)
    axis = fig.add_subplot(111)
    axis.set_xlim(PLOT_MIN, PLOT_MAX)
    axis.set_ylim(PLOT_MIN, PLOT_MAX)
    axis.set_aspect("equal", adjustable="box")
    axis.grid(True, linestyle=":", alpha=0.5)
    axis.set_title("Move the rectangle and circle (click to place crosshair)")

    rect_x = DoubleVar(value=2.0)
    rect_y = DoubleVar(value=2.0)
    circle_x = DoubleVar(value=7.0)
    circle_y = DoubleVar(value=7.0)

    def _format_value(value: float) -> str:
        return f"{value:.2f}"

    rect_x_value = StringVar(value=_format_value(rect_x.get()))
    rect_y_value = StringVar(value=_format_value(rect_y.get()))
    circle_x_value = StringVar(value=_format_value(circle_x.get()))
    circle_y_value = StringVar(value=_format_value(circle_y.get()))
    crosshair_x_value = StringVar(value="n/a")
    crosshair_y_value = StringVar(value="n/a")
    canvas_after_status = StringVar(value="after pending")
    debounced_value = StringVar(value="n/a")

    rectangle = Rectangle(
        (rect_x.get(), rect_y.get()),
        RECT_WIDTH,
        RECT_HEIGHT,
        facecolor="tab:blue",
        edgecolor="tab:blue",
        alpha=0.4,
    )
    circle = Circle(
        (circle_x.get(), circle_y.get()),
        CIRCLE_RADIUS,
        facecolor="tab:orange",
        edgecolor="tab:orange",
        alpha=0.4,
    )
    axis.add_patch(rectangle)
    axis.add_patch(circle)
    crosshair_v = axis.axvline(
        PLOT_MIN,
        color="yellow",
        linewidth=1.5,
        alpha=0.85,
        zorder=5,
        visible=False,
    )
    crosshair_h = axis.axhline(
        PLOT_MIN,
        color="yellow",
        linewidth=1.5,
        alpha=0.85,
        zorder=5,
        visible=False,
    )

    canvas = FigureCanvasTkAgg(fig, master=plot_frame)
    if not USE_TKINTER:
        canvas.get_tk_widget().configure(object_name="plot-canvas")
    canvas.draw()

    def set_canvas_after_status(value: str) -> None:
        canvas_after_status.set(value)

    canvas.get_tk_widget().after(220, set_canvas_after_status, "after fired")

    def update_readout() -> None:
        rect_x_value.set(_format_value(rect_x.get()))
        rect_y_value.set(_format_value(rect_y.get()))
        circle_x_value.set(_format_value(circle_x.get()))
        circle_y_value.set(_format_value(circle_y.get()))

    def handle_plot_click(event: MouseEvent) -> None:
        if event.inaxes is not axis or event.xdata is None or event.ydata is None:
            return
        crosshair_v.set_xdata([event.xdata, event.xdata])
        crosshair_h.set_ydata([event.ydata, event.ydata])
        crosshair_v.set_visible(True)
        crosshair_h.set_visible(True)
        crosshair_x_value.set(_format_value(event.xdata))
        crosshair_y_value.set(_format_value(event.ydata))
        canvas.draw_idle()
        _schedule_debounced_readout(float(event.xdata), float(event.ydata))

    debounce_token: str | None = None

    def _schedule_debounced_readout(x: float, y: float) -> None:
        nonlocal debounce_token
        widget = canvas.get_tk_widget()
        if debounce_token is not None:
            try:
                widget.after_cancel(debounce_token)
            except Exception:
                pass

        def _update() -> None:
            nonlocal debounce_token
            debounce_token = None
            debounced_value.set(f"{_format_value(x)},{_format_value(y)}")

        debounce_token = widget.after(220, _update)

    canvas.mpl_connect("button_press_event", handle_plot_click)

    toolbar = NavigationToolbar2Tk(canvas, plot_frame, pack_toolbar=False)
    toolbar.update()
    toolbar.grid(row=0, column=0, sticky="ew", padx=4, pady=(0, 6))
    canvas.get_tk_widget().grid(row=1, column=0, sticky="nsew")

    controls = Frame(container)
    controls.grid(row=1, column=1, sticky="nsew", padx=(12, 0))
    controls.columnconfigure(0, weight=1)

    def update_shapes() -> None:
        rectangle.set_xy((rect_x.get(), rect_y.get()))
        circle.center = (circle_x.get(), circle_y.get())
        update_readout()
        canvas.draw_idle()

    def handle_slider(_value: float) -> None:
        update_shapes()

    rect_group = LabelFrame(controls, text="Rectangle position")
    rect_group.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
    rect_group.columnconfigure(1, weight=1)

    _add_slider(
        rect_group,
        row=0,
        text="X",
        variable=rect_x,
        name="rect-x",
        from_=PLOT_MIN,
        to=PLOT_MAX - RECT_WIDTH,
        command=handle_slider,
    )
    _add_slider(
        rect_group,
        row=1,
        text="Y",
        variable=rect_y,
        name="rect-y",
        from_=PLOT_MIN,
        to=PLOT_MAX - RECT_HEIGHT,
        command=handle_slider,
    )

    circle_group = LabelFrame(controls, text="Circle position")
    circle_group.grid(row=1, column=0, sticky="nsew")
    circle_group.columnconfigure(1, weight=1)

    _add_slider(
        circle_group,
        row=0,
        text="X",
        variable=circle_x,
        name="circle-x",
        from_=PLOT_MIN + CIRCLE_RADIUS,
        to=PLOT_MAX - CIRCLE_RADIUS,
        command=handle_slider,
    )
    _add_slider(
        circle_group,
        row=1,
        text="Y",
        variable=circle_y,
        name="circle-y",
        from_=PLOT_MIN + CIRCLE_RADIUS,
        to=PLOT_MAX - CIRCLE_RADIUS,
        command=handle_slider,
    )

    readout = LabelFrame(controls, text="Plot data")
    readout.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
    readout.columnconfigure(1, weight=1)

    Label(readout, text="Rectangle X", **_maybe_name("rect-x-readout")).grid(
        row=0, column=0, sticky="w", padx=8, pady=4
    )
    Label(readout, textvariable=rect_x_value, **_maybe_name("rect-x-value")).grid(
        row=0, column=1, sticky="w", padx=8, pady=4
    )
    Label(readout, text="Rectangle Y", **_maybe_name("rect-y-readout")).grid(
        row=1, column=0, sticky="w", padx=8, pady=4
    )
    Label(readout, textvariable=rect_y_value, **_maybe_name("rect-y-value")).grid(
        row=1, column=1, sticky="w", padx=8, pady=4
    )
    Label(readout, text="Circle X", **_maybe_name("circle-x-readout")).grid(
        row=2, column=0, sticky="w", padx=8, pady=4
    )
    Label(readout, textvariable=circle_x_value, **_maybe_name("circle-x-value")).grid(
        row=2, column=1, sticky="w", padx=8, pady=4
    )
    Label(readout, text="Circle Y", **_maybe_name("circle-y-readout")).grid(
        row=3, column=0, sticky="w", padx=8, pady=4
    )
    Label(readout, textvariable=circle_y_value, **_maybe_name("circle-y-value")).grid(
        row=3, column=1, sticky="w", padx=8, pady=4
    )
    Label(readout, text="Crosshair X", **_maybe_name("crosshair-x-readout")).grid(
        row=4, column=0, sticky="w", padx=8, pady=4
    )
    Label(
        readout, textvariable=crosshair_x_value, **_maybe_name("crosshair-x-value")
    ).grid(row=4, column=1, sticky="w", padx=8, pady=4)
    Label(readout, text="Crosshair Y", **_maybe_name("crosshair-y-readout")).grid(
        row=5, column=0, sticky="w", padx=8, pady=4
    )
    Label(
        readout, textvariable=crosshair_y_value, **_maybe_name("crosshair-y-value")
    ).grid(row=5, column=1, sticky="w", padx=8, pady=4)
    Label(readout, text="Canvas after", **_maybe_name("canvas-after-readout")).grid(
        row=6, column=0, sticky="w", padx=8, pady=4
    )
    Label(
        readout, textvariable=canvas_after_status, **_maybe_name("canvas-after-value")
    ).grid(row=6, column=1, sticky="w", padx=8, pady=4)
    Label(readout, text="Debounced", **_maybe_name("debounced-readout")).grid(
        row=7, column=0, sticky="w", padx=8, pady=4
    )
    Label(readout, textvariable=debounced_value, **_maybe_name("debounced-value")).grid(
        row=7, column=1, sticky="w", padx=8, pady=4
    )

    update_shapes()
    root.mainloop()


if __name__ == "__main__":
    main()
