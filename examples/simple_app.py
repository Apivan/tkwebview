"""Simple Tk/TkWebview demo."""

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

Button = tk.Button
Checkbutton = tk.Checkbutton
Entry = tk.Entry
Frame = tk.Frame
Label = tk.Label
StringVar = tk.StringVar
Tk = tk.Tk


def main() -> None:
    app = Tk()
    app.title("TkWebview Demo")
    app.geometry("900x600")
    root = Frame(app)
    root.pack()
    Label(root, text="Name:").pack()
    name = StringVar(value="Alice", name="name_var")
    Entry(root, textvariable=name).pack()

    trace_status = StringVar(value="Trace: waiting")

    def on_name_change(var_name: str, index: str, mode: str) -> None:
        index_label = index or "-"
        trace_status.set(f"Trace: {var_name} {index_label} {mode}")

    name.trace("w", on_name_change)
    Label(root, textvariable=trace_status).pack()
    Button(root, text="Greet", command=lambda: print(f"Hi {name.get()}")).pack()
    Checkbutton(root, text="Subscribe", command=lambda: print("Toggle")).pack()
    app.mainloop()


if __name__ == "__main__":
    main()
