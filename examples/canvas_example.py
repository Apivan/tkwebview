"""Canvas drawing demo."""

from __future__ import annotations

from argparse import ArgumentParser, BooleanOptionalAction
from collections.abc import Sequence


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
    from tkinter import ttk

    Button = ttk.Button
    Canvas = tk.Canvas
    Frame = ttk.Frame
    Label = ttk.Label
    LabelFrame = ttk.LabelFrame
    StringVar = tk.StringVar
    PhotoImage = tk.PhotoImage
    Tk = tk.Tk
else:
    import tkwebview as tk

    Button = tk.Button
    Canvas = tk.Canvas
    Frame = tk.Frame
    Label = tk.Label
    LabelFrame = tk.LabelFrame
    StringVar = tk.StringVar
    PhotoImage = tk.PhotoImage
    Tk = tk.Tk


def _maybe_name(name: str) -> dict[str, str]:
    if USE_TKINTER:
        return {}
    return {"name": name}


def _format_center(coords: Sequence[float] | None) -> str:
    if not coords or len(coords) < 4:
        return "(unknown)"
    x0, y0, x1, y1 = coords[0], coords[1], coords[2], coords[3]
    return f"({(x0 + x1) / 2:.0f}, {(y0 + y1) / 2:.0f})"


RED_PNG_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAoAAAAKCAYAAACNMs+9AAAAFElEQVR4nGO4o6b2"
    "nxjMMKqQvgoBUjjXPXJqudIAAAAASUVORK5CYII="
)


def main() -> None:
    app = Tk()
    app.title("Canvas drawing showcase")
    app.geometry("980x640")

    root = Frame(app)
    root.grid(row=0, column=0, padx=16, pady=16, sticky="nsew")
    app.rowconfigure(0, weight=1)
    app.columnconfigure(0, weight=1)

    root.rowconfigure(1, weight=1)
    root.columnconfigure(0, weight=1)
    root.columnconfigure(1, weight=0)

    Label(root, text="Canvas drawing showcase").grid(
        row=0,
        column=0,
        columnspan=2,
        sticky="w",
        pady=(0, 12),
    )

    canvas_frame = LabelFrame(root, text="Drawing surface")
    canvas_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
    canvas_frame.rowconfigure(0, weight=1)
    canvas_frame.columnconfigure(0, weight=1)

    controls = LabelFrame(root, text="Controls")
    controls.grid(row=1, column=1, sticky="n")
    controls.columnconfigure(0, weight=1)

    canvas = Canvas(
        canvas_frame,
        width=680,
        height=420,
        background="#f8fafc",
        highlightthickness=1,
        **_maybe_name("canvas-surface"),
    )
    canvas.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

    canvas.create_rectangle(
        24,
        24,
        656,
        396,
        outline="#e2e8f0",
        width=2,
        tags=("border",),
    )

    swatch_id = canvas.create_rectangle(
        60,
        60,
        220,
        160,
        fill="#38bdf8",
        outline="#0ea5e9",
        width=2,
        tags=("swatch",),
    )

    canvas.create_oval(
        260,
        60,
        420,
        180,
        fill="#f472b6",
        outline="#db2777",
        width=2,
        tags=("orb",),
    )

    canvas.create_polygon(
        520,
        170,
        600,
        60,
        660,
        190,
        fill="#34d399",
        outline="#059669",
        width=2,
        tags=("triangle",),
    )

    canvas.create_line(
        60,
        210,
        620,
        210,
        fill="#0f172a",
        width=3,
        dash=(8, 4),
        tags=("divider",),
    )

    canvas.create_arc(
        60,
        240,
        180,
        360,
        start=30,
        extent=300,
        style="pieslice",
        fill="#fbbf24",
        outline="#d97706",
        width=2,
        tags=("arc",),
    )

    canvas.create_text(
        440,
        300,
        text="Canvas demo",
        font=("Georgia", 16, "bold"),
        fill="#0f172a",
        tags=("label",),
    )

    dot_positions = [
        (500, 250, 540, 290),
        (560, 230, 600, 270),
        (520, 310, 560, 350),
    ]
    dot_index = 0
    dot_id = canvas.create_oval(
        *dot_positions[dot_index],
        fill="#22c55e",
        outline="#15803d",
        width=2,
        tags=("dot",),
    )

    red_image = PhotoImage(data=RED_PNG_BASE64)
    canvas.create_image(
        140,
        90,
        image=red_image,
        anchor="nw",
        tags=("marker",),
    )

    window_frame = Frame(
        canvas,
        padding=6,
        relief="ridge",
        borderwidth=1,
        **_maybe_name("canvas-window"),
    )
    Label(
        window_frame,
        text="Embedded panel",
        **_maybe_name("canvas-window-label"),
    ).pack(pady=(0, 4))
    Button(window_frame, text="Ping").pack()
    canvas.create_window(
        720,
        260,
        window=window_frame,
        anchor="nw",
        width=180,
        height=90,
    )

    swatch_label = StringVar(value="Swatch fill: Lagoon")
    dot_label = StringVar(
        value=f"Dot center: {_format_center(dot_positions[0])}",
    )
    bbox_label = StringVar(value="bbox: pending")
    view_label = StringVar(value="view: pending")

    Label(controls, text="Swatch").grid(
        row=0,
        column=0,
        sticky="w",
        padx=8,
        pady=8,
    )
    Label(
        controls,
        textvariable=swatch_label,
        **_maybe_name("canvas-swatch-label"),
    ).grid(row=1, column=0, sticky="w", padx=8, pady=(0, 8))

    swatch_is_warm = False

    def toggle_swatch() -> None:
        nonlocal swatch_is_warm
        swatch_is_warm = not swatch_is_warm
        if swatch_is_warm:
            swatch_label.set("Swatch fill: Ember")
            canvas.itemconfigure(swatch_id, fill="#f97316")
        else:
            swatch_label.set("Swatch fill: Lagoon")
            canvas.itemconfigure(swatch_id, fill="#38bdf8")

    Button(
        controls,
        text="Swap swatch",
        command=toggle_swatch,
        **_maybe_name("canvas-swatch-toggle"),
    ).grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 16))

    Label(controls, text="Dot").grid(
        row=3,
        column=0,
        sticky="w",
        padx=8,
    )
    Label(
        controls,
        textvariable=dot_label,
        **_maybe_name("canvas-dot-label"),
    ).grid(row=4, column=0, sticky="w", padx=8, pady=(0, 8))

    def nudge_dot() -> None:
        nonlocal dot_index
        dot_index = (dot_index + 1) % len(dot_positions)
        canvas.coords(dot_id, *dot_positions[dot_index])
        dot_label.set(f"Dot center: {_format_center(dot_positions[dot_index])}")

    Button(
        controls,
        text="Nudge dot",
        command=nudge_dot,
        **_maybe_name("canvas-dot-nudge"),
    ).grid(row=5, column=0, sticky="ew", padx=8, pady=(0, 8))

    Label(controls, text="Scroll + window").grid(
        row=6,
        column=0,
        sticky="w",
        padx=8,
    )
    Label(
        controls,
        textvariable=bbox_label,
        **_maybe_name("canvas-bbox-label"),
    ).grid(row=7, column=0, sticky="w", padx=8, pady=(0, 8))
    Label(
        controls,
        textvariable=view_label,
        **_maybe_name("canvas-view-label"),
    ).grid(row=8, column=0, sticky="w", padx=8, pady=(0, 8))

    def update_bbox() -> None:
        bbox = canvas.bbox("all")
        if bbox is None:
            bbox = (0.0, 0.0, 900.0, 600.0)
            canvas.configure(scrollregion=bbox)
            bbox_label.set("bbox: (none)")
            update_view_label()
            return
        x0, y0, x1, y1 = bbox
        min_width = 900.0
        min_height = 600.0
        if x1 - x0 < min_width:
            x1 = x0 + min_width
        if y1 - y0 < min_height:
            y1 = y0 + min_height
        bbox = (x0, y0, x1, y1)
        canvas.configure(scrollregion=bbox)
        bbox_label.set(
            f"bbox: ({bbox[0]:.0f}, {bbox[1]:.0f}, {bbox[2]:.0f}, {bbox[3]:.0f})"
        )
        update_view_label()

    def update_view_label() -> None:
        x_view = canvas.xview()
        y_view = canvas.yview()
        if x_view is None or y_view is None:
            view_label.set("view: (none)")
            return
        view_label.set(
            "view: "
            f"({x_view[0]:.2f}, {x_view[1]:.2f}) / ({y_view[0]:.2f}, {y_view[1]:.2f})"
        )

    def scroll_to_fraction(x_fraction: float, y_fraction: float) -> None:
        canvas.xview_moveto(x_fraction)
        canvas.yview_moveto(y_fraction)
        update_view_label()

    def scroll_to_image() -> None:
        scroll_to_fraction(1.0, 0.0)

    def scroll_to_window() -> None:
        scroll_to_fraction(1.0, 1.0)

    def reset_view() -> None:
        scroll_to_fraction(0.0, 0.0)

    Button(
        controls,
        text="Scroll to image",
        command=scroll_to_image,
        **_maybe_name("canvas-scroll-image"),
    ).grid(row=9, column=0, sticky="ew", padx=8, pady=(0, 6))

    Button(
        controls,
        text="Scroll to window",
        command=scroll_to_window,
        **_maybe_name("canvas-scroll-window"),
    ).grid(row=10, column=0, sticky="ew", padx=8, pady=(0, 6))

    Button(
        controls,
        text="Reset view",
        command=reset_view,
        **_maybe_name("canvas-scroll-reset"),
    ).grid(row=11, column=0, sticky="ew", padx=8, pady=(0, 8))

    canvas.after(60, update_bbox)

    app.mainloop()


if __name__ == "__main__":
    main()
