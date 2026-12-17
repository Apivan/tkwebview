"""Matplotlib render sizes controlled by buttons."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from matplotlib.figure import Figure

import tkwebview as tk
from tkwebview.matplotlib import FigureCanvasTkAgg, NavigationToolbar2Tk


@dataclass(frozen=True)
class RenderSize:
    label: str
    width: int
    height: int


DPI = 100
SIZES = (
    RenderSize("Small 600x400", 600, 400),
    RenderSize("Medium 900x600", 900, 600),
    RenderSize("Large 1200x800", 1200, 800),
)


def main() -> None:
    root = tk.Tk()
    root.title("Matplotlib size buttons")

    container = tk.Frame(root)
    container.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
    root.rowconfigure(0, weight=1)
    root.columnconfigure(0, weight=1)
    container.columnconfigure(0, weight=1)
    container.rowconfigure(0, weight=0)
    container.rowconfigure(1, weight=0)
    container.rowconfigure(2, weight=0)
    container.rowconfigure(3, weight=1)

    header = tk.Label(container, text="Pick a render size to redraw the plot")
    header.grid(row=0, column=0, sticky="w")

    button_frame = tk.Frame(container)
    button_frame.grid(row=1, column=0, sticky="ew", pady=(8, 12))

    plot_container = tk.Frame(container, borderwidth=1, relief="sunken")

    def _disable_propagate(widget: object) -> None:
        for method_name in ("pack_propagate", "grid_propagate"):
            method = getattr(widget, method_name, None)
            if callable(method):
                method(False)
                return

    _disable_propagate(plot_container)

    default_size = SIZES[1]

    fig = Figure(
        figsize=(default_size.width / DPI, default_size.height / DPI),
        dpi=DPI,
    )
    axis = fig.add_subplot(111)

    canvas = FigureCanvasTkAgg(fig, master=plot_container)
    canvas_widget = canvas.get_tk_widget()
    plot_container.rowconfigure(0, weight=1)
    plot_container.columnconfigure(0, weight=1)
    canvas_widget.grid(row=0, column=0, sticky="nsew")

    toolbar = NavigationToolbar2Tk(canvas, container, pack_toolbar=False)
    toolbar.update()
    toolbar.grid(row=2, column=0, sticky="ew", pady=(0, 8))

    plot_container.grid(row=3, column=0, sticky="nsew")
    plot_container.configure(width=default_size.width, height=default_size.height)

    x_values = np.linspace(0, 2 * np.pi, 240)

    def render_plot(size: RenderSize) -> None:
        phase = (size.width + size.height) / 800.0
        scale = 1.0 + (size.width - 600) / 1200.0
        y_values = scale * np.sin(x_values + phase)
        y_values += 0.25 * np.cos(2 * x_values - phase)

        axis.clear()
        axis.plot(x_values, y_values, color="tab:blue", linewidth=2, label="Signal")
        axis.fill_between(x_values, 0, y_values, color="tab:blue", alpha=0.15)
        axis.set_title(f"Render size: {size.width} x {size.height}")
        axis.set_xlabel("x")
        axis.set_ylabel("y")
        axis.set_xlim(x_values[0], x_values[-1])
        axis.set_ylim(-1.8, 1.8)
        axis.grid(True, linestyle=":", alpha=0.45)
        axis.legend(loc="upper right")
        fig.tight_layout()

        canvas.drawWithResolution(width=size.width, height=size.height)

    for index, size in enumerate(SIZES):
        button = tk.Button(
            button_frame,
            text=size.label,
            command=lambda selected=size: render_plot(selected),
        )
        button.grid(row=0, column=index, padx=(0, 8), sticky="w")

    render_plot(default_size)
    root.mainloop()


if __name__ == "__main__":
    main()
