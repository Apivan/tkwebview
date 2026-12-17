"""ScrolledText compatibility demo."""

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
    from tkinter import scrolledtext as scrolledtext_module
else:
    import tkwebview as tk
    from tkwebview import scrolledtext as scrolledtext_module

ScrolledText = scrolledtext_module.ScrolledText


def main() -> None:
    app = tk.Tk()
    app.title("ScrolledText Demo")
    app.geometry("640x360")

    widget = ScrolledText(app, width=40, height=8, wrap="word")
    widget.pack(padx=12, pady=12, fill="both", expand=True)
    widget.insert("end", "ScrolledText is ready.\nAdd more content here.")

    app.mainloop()


if __name__ == "__main__":
    main()
