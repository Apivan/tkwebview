"""Demo for grid_forget and pack_forget state retention."""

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

BooleanVar = tk.BooleanVar
Checkbutton = tk.Checkbutton
Frame = tk.Frame
Label = tk.Label
LabelFrame = tk.LabelFrame
Tk = tk.Tk


def _state_text(value: bool) -> str:
    return "State: checked" if value else "State: unchecked"


def main() -> None:
    app = Tk()
    app.title("grid_forget + pack_forget state demo")
    app.geometry("900x520")

    root = Frame(app)
    root.grid(row=0, column=0, padx=16, pady=16, sticky="nsew")
    app.rowconfigure(0, weight=1)
    app.columnconfigure(0, weight=1)
    root.columnconfigure(0, weight=1)
    root.columnconfigure(1, weight=1)
    root.rowconfigure(1, weight=1)

    header = Label(
        root,
        text="Toggle the checkbox, hide it, then restore to verify the state.",
    )
    header.grid(row=0, column=0, columnspan=2, pady=(0, 12))

    grid_card = LabelFrame(root, text="Grid forget")
    grid_card.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
    grid_card.columnconfigure(0, weight=1)
    grid_card.rowconfigure(1, weight=1)

    grid_controls = Frame(grid_card)
    grid_controls.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
    grid_controls.columnconfigure(1, weight=1)

    grid_visible = BooleanVar(value=True)
    grid_state = BooleanVar(value=False)
    grid_state_label = Label(grid_controls, text=_state_text(grid_state.get()))

    def _update_grid_state(*_args: object) -> None:
        grid_state_label.configure(text=_state_text(grid_state.get()))

    grid_state.trace_add("write", _update_grid_state)
    grid_state_label.grid(row=0, column=1, sticky="e")

    grid_target = Frame(grid_card, relief="groove", borderwidth=1)
    grid_layout = {
        "row": 1,
        "column": 0,
        "sticky": "nsew",
        "padx": 8,
        "pady": 8,
    }
    grid_target.grid(**grid_layout)

    grid_check = Checkbutton(
        grid_target,
        text="Remember me (grid)",
        variable=grid_state,
    )
    grid_check.pack(anchor="w", padx=8, pady=8)

    def _toggle_grid_visibility() -> None:
        if grid_visible.get():
            grid_target.grid(**grid_layout)
        else:
            grid_target.grid_forget()

    Checkbutton(
        grid_controls,
        text="Show widget",
        variable=grid_visible,
        command=_toggle_grid_visibility,
    ).grid(row=0, column=0, sticky="w")

    pack_card = LabelFrame(root, text="Pack forget")
    pack_card.grid(row=1, column=1, sticky="nsew", padx=(8, 0))

    pack_controls = Frame(pack_card)
    pack_controls.pack(fill="x", padx=8, pady=(8, 4))
    pack_controls.columnconfigure(1, weight=1)

    pack_visible = BooleanVar(value=True)
    pack_state = BooleanVar(value=True)
    pack_state_label = Label(pack_controls, text=_state_text(pack_state.get()))

    def _update_pack_state(*_args: object) -> None:
        pack_state_label.configure(text=_state_text(pack_state.get()))

    pack_state.trace_add("write", _update_pack_state)
    pack_state_label.grid(row=0, column=1, sticky="e")

    pack_target = Frame(pack_card, relief="groove", borderwidth=1)
    pack_layout = {
        "fill": "both",
        "expand": True,
        "padx": 8,
        "pady": 8,
    }
    pack_target.pack(**pack_layout)

    pack_check = Checkbutton(
        pack_target,
        text="Remember me (pack)",
        variable=pack_state,
    )
    pack_check.pack(anchor="w", padx=8, pady=8)

    def _toggle_pack_visibility() -> None:
        if pack_visible.get():
            pack_target.pack(**pack_layout)
        else:
            pack_target.pack_forget()

    Checkbutton(
        pack_controls,
        text="Show widget",
        variable=pack_visible,
        command=_toggle_pack_visibility,
    ).grid(row=0, column=0, sticky="w")

    app.mainloop()


if __name__ == "__main__":
    main()
