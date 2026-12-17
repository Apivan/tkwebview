"""Combobox event demo for Tk and TkWebview."""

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
    from tkinter import ttk
else:
    import tkwebview as tk
    import tkwebview.ttk as ttk

Combobox = ttk.Combobox
Frame = tk.Frame
Label = tk.Label
StringVar = tk.StringVar
Tk = tk.Tk


def main() -> None:
    app = Tk()
    app.title("Combobox selection event")
    app.geometry("640x260")

    root = Frame(app)
    root.grid(row=0, column=0, padx=16, pady=16, sticky="nsew")
    app.rowconfigure(0, weight=1)
    app.columnconfigure(0, weight=1)
    root.columnconfigure(1, weight=1)

    Label(root, text="Horror movie").grid(row=0, column=0, sticky="w")

    movie_options = [
        "The Shining",
        "Halloween",
        "Psycho",
        "The Exorcist",
        "Hereditary",
        "The Thing",
        "A Nightmare on Elm Street",
    ]
    movie_var = StringVar()
    movie_var.set(movie_options[0])

    combo = Combobox(
        master=root,
        state="readonly",
        textvariable=movie_var,
    )
    combo["values"] = movie_options
    combo.grid(row=0, column=1, sticky="ew")
    combo.config(state=tk.NORMAL)

    current_status = StringVar(value=f"Current value: {movie_var.get()}")
    selected_status = StringVar(value="<<ComboboxSelected>>: waiting")
    trace_status = StringVar(value="trace_add: waiting")

    Label(root, textvariable=current_status).grid(
        row=1,
        column=0,
        columnspan=2,
        sticky="w",
        pady=(10, 0),
    )
    Label(root, textvariable=selected_status).grid(
        row=2,
        column=0,
        columnspan=2,
        sticky="w",
        pady=(6, 0),
    )
    Label(root, textvariable=trace_status).grid(
        row=3,
        column=0,
        columnspan=2,
        sticky="w",
        pady=(6, 0),
    )

    def on_selected(_: object) -> None:
        value = movie_var.get()
        selected_status.set(f"<<ComboboxSelected>>: {value}")
        current_status.set(f"Current value: {value}")

    def on_trace(var_name: str, index: str, mode: str) -> None:
        value = movie_var.get()
        index_label = index or "-"
        trace_status.set(f"trace_add: {var_name} {index_label} {mode} -> {value}")
        current_status.set(f"Current value: {value}")

    combo.bind("<<ComboboxSelected>>", on_selected)
    movie_var.trace_add("write", on_trace)

    app.mainloop()


if __name__ == "__main__":
    main()
