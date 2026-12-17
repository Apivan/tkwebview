"""RangeSlider demo."""

from __future__ import annotations

from argparse import ArgumentParser, BooleanOptionalAction

from RangeSlider import RangeSliderH, RangeSliderV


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

Button = tk.Button
DoubleVar = tk.DoubleVar
Frame = tk.Frame
Label = tk.Label
StringVar = tk.StringVar
Tk = tk.Tk


def _maybe_name(name: str) -> dict[str, str]:
    if USE_TKINTER:
        return {}
    return {"name": name}


def _format_range(label: str, low: float, high: float) -> str:
    return f"{label}: {low:.1f} - {high:.1f}"


def main() -> None:
    app = Tk()
    app.title("RangeSlider demo")
    app.geometry("900x520")

    root = Frame(app)
    root.grid(row=0, column=0, sticky="nsew", padx=24, pady=24)
    app.columnconfigure(0, weight=1)
    app.rowconfigure(0, weight=1)
    root.columnconfigure(0, weight=1)
    root.columnconfigure(1, weight=1)

    Label(root, text="RangeSlider demo").grid(
        row=0,
        column=0,
        columnspan=2,
        sticky="w",
        pady=(0, 16),
    )

    horizontal_frame = Frame(root)
    horizontal_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
    horizontal_frame.columnconfigure(0, weight=1)

    h_min = DoubleVar(value=10.0)
    h_max = DoubleVar(value=90.0)
    h_value = StringVar(value="")

    def update_horizontal(*_: object) -> None:
        h_value.set(_format_range("Horizontal range", h_min.get(), h_max.get()))

    h_min.trace("w", update_horizontal)
    h_max.trace("w", update_horizontal)
    update_horizontal()

    h_slider = RangeSliderH(
        horizontal_frame,
        [h_min, h_max],
        Width=420,
        Height=90,
        min_val=0,
        max_val=100,
        padX=12,
        font_size=12,
        digit_precision=".1f",
    )
    h_slider.grid(row=0, column=0, sticky="w")

    Label(
        horizontal_frame,
        textvariable=h_value,
        **_maybe_name("range-slider-horizontal-values"),
    ).grid(row=1, column=0, sticky="w", pady=(8, 0))

    def apply_horizontal_preset() -> None:
        h_slider.forceValues([25, 75])

    Button(
        horizontal_frame,
        text="Preset 25-75",
        command=apply_horizontal_preset,
        **_maybe_name("range-slider-horizontal-preset"),
    ).grid(row=2, column=0, sticky="w", pady=(8, 0))

    vertical_frame = Frame(root)
    vertical_frame.grid(row=1, column=1, sticky="nsew")
    vertical_frame.rowconfigure(1, weight=1)

    v_min = DoubleVar(value=15.0)
    v_max = DoubleVar(value=85.0)
    v_value = StringVar(value="")

    def update_vertical(*_: object) -> None:
        v_value.set(_format_range("Vertical range", v_min.get(), v_max.get()))

    v_min.trace("w", update_vertical)
    v_max.trace("w", update_vertical)
    update_vertical()

    v_slider = RangeSliderV(
        vertical_frame,
        [v_min, v_max],
        Height=240,
        Width=140,
        min_val=0,
        max_val=100,
        padY=12,
        valueSide="LEFT",
        font_size=12,
        digit_precision=".1f",
    )
    v_slider.grid(row=0, column=0, sticky="n")

    Label(
        vertical_frame,
        textvariable=v_value,
        **_maybe_name("range-slider-vertical-values"),
    ).grid(row=1, column=0, sticky="w", pady=(8, 0))

    def apply_vertical_preset() -> None:
        v_slider.forceValues([20, 70])

    Button(
        vertical_frame,
        text="Preset 20-70",
        command=apply_vertical_preset,
        **_maybe_name("range-slider-vertical-preset"),
    ).grid(row=2, column=0, sticky="w", pady=(8, 0))

    app.mainloop()


if __name__ == "__main__":
    main()
