"""Matplotlib inside TkWebview example."""

from __future__ import annotations

from argparse import ArgumentParser, BooleanOptionalAction

import numpy as np
from matplotlib.figure import Figure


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


def main() -> None:
    root = tk.Tk()
    root.title("Matplotlib inside TkWebview")
    root.geometry("640x520")

    x_values = np.linspace(0, 10, 100)
    y_values = np.sin(x_values)

    fig = Figure(figsize=(5, 4), dpi=100)
    axis = fig.add_subplot(111)
    axis.plot(x_values, y_values, label="Sine Wave", color="blue")
    axis.set_title("Simple Plot")
    axis.legend()

    canvas = FigureCanvasTkAgg(fig, master=root)
    canvas.draw()

    toolbar = NavigationToolbar2Tk(canvas, root, pack_toolbar=False)
    toolbar.update()
    toolbar.pack(side="top", fill="x")
    canvas.get_tk_widget().pack(side="top", fill="both", expand=True)

    root.mainloop()


if __name__ == "__main__":
    main()
