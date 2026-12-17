from __future__ import annotations

from argparse import ArgumentParser, BooleanOptionalAction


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

Entry = tk.Entry
Frame = tk.Frame
Label = tk.Label
LabelFrame = tk.LabelFrame
Scale = tk.Scale
Tk = tk.Tk


def _maybe_name(name: str) -> dict[str, str]:
    if USE_TKINTER:
        return {}
    return {"name": name}


def _add_constant_rows(parent: object) -> None:
    constants = [
        ("N", tk.N),
        ("S", tk.S),
        ("E", tk.E),
        ("W", tk.W),
        ("NSEW", tk.NSEW),
        ("BOTH", tk.BOTH),
        ("X", tk.X),
        ("Y", tk.Y),
        ("CENTER", tk.CENTER),
        ("NORMAL", tk.NORMAL),
        ("DISABLED", tk.DISABLED),
        ("VERTICAL", tk.VERTICAL),
        ("HORIZONTAL", tk.HORIZONTAL),
    ]
    for row, (label, value) in enumerate(constants):
        Label(
            parent,
            text=f"{label}={value}",
            **_maybe_name(f"const-{label.lower()}"),
        ).grid(row=row, column=0, sticky=tk.W, padx=6, pady=2)


def main() -> None:
    app = Tk()
    app.title("Tk constants showcase")
    app.geometry("900x600")

    root = Frame(app, relief=tk.GROOVE, borderwidth=1, **_maybe_name("const-root"))
    root.pack(expand=True, fill=tk.BOTH, padx=16, pady=16)
    root.columnconfigure(0, weight=1)
    root.columnconfigure(1, weight=1)
    root.rowconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)

    const_frame = LabelFrame(
        root,
        text="Constant values",
        relief=tk.RIDGE,
        borderwidth=1,
        **_maybe_name("const-values"),
    )
    const_frame.grid(row=0, column=0, sticky=tk.NSEW, padx=12, pady=12)
    const_frame.columnconfigure(0, weight=1)
    _add_constant_rows(const_frame)

    state_frame = LabelFrame(
        root,
        text="State constants",
        relief=tk.RIDGE,
        borderwidth=1,
        **_maybe_name("const-state"),
    )
    state_frame.grid(row=1, column=0, sticky=tk.NSEW, padx=12, pady=12)
    state_frame.columnconfigure(0, weight=1)

    Label(
        state_frame,
        text="Entry state=normal",
        **_maybe_name("state-normal-label"),
    ).grid(row=0, column=0, sticky=tk.W, padx=6, pady=(6, 2))
    Entry(state_frame, state=tk.NORMAL, **_maybe_name("entry-normal")).grid(
        row=1,
        column=0,
        sticky=tk.EW,
        padx=6,
        pady=(0, 8),
    )

    Label(
        state_frame,
        text="Entry state=disabled",
        **_maybe_name("state-disabled-label"),
    ).grid(row=2, column=0, sticky=tk.W, padx=6, pady=(6, 2))
    Entry(state_frame, state=tk.DISABLED, **_maybe_name("entry-disabled")).grid(
        row=3,
        column=0,
        sticky=tk.EW,
        padx=6,
        pady=(0, 8),
    )

    orient_frame = LabelFrame(
        root,
        text="Orientation constants",
        relief=tk.RIDGE,
        borderwidth=1,
        **_maybe_name("const-orient"),
    )
    orient_frame.grid(row=0, column=1, rowspan=2, sticky=tk.NSEW, padx=12, pady=12)
    orient_frame.columnconfigure(0, weight=1)
    orient_frame.columnconfigure(1, weight=1)
    orient_frame.rowconfigure(1, weight=1)

    Label(
        orient_frame,
        text="Vertical",
        **_maybe_name("orient-vertical-label"),
    ).grid(row=0, column=0, sticky=tk.W, padx=6, pady=(6, 2))
    Label(
        orient_frame,
        text="Horizontal",
        **_maybe_name("orient-horizontal-label"),
    ).grid(row=0, column=1, sticky=tk.W, padx=6, pady=(6, 2))

    Scale(
        orient_frame,
        from_=0,
        to=10,
        orient=tk.VERTICAL,
        **_maybe_name("scale-vertical"),
    ).grid(row=1, column=0, sticky=tk.NS, padx=8, pady=(0, 8))
    Scale(
        orient_frame,
        from_=0,
        to=10,
        orient=tk.HORIZONTAL,
        **_maybe_name("scale-horizontal"),
    ).grid(row=1, column=1, sticky=tk.EW, padx=8, pady=(0, 8))

    app.mainloop()


if __name__ == "__main__":
    main()
