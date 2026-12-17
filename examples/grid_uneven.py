"""Frame.grid demo for uneven row/column weights."""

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

Frame = tk.Frame
Label = tk.Label
Tk = tk.Tk

CARD_MIN_WIDTH = 260
CARD_MIN_HEIGHT = 240


def _build_card(parent: object, title: str) -> tuple[object, object]:
    card = Frame(parent, relief="ridge", borderwidth=1)
    Label(card, text=title).grid(row=0, column=0, pady=(6, 2))
    demo = Frame(card, relief="groove", borderwidth=1)
    demo.grid(row=1, column=0, padx=8, pady=8, sticky="nsew")
    card.rowconfigure(1, weight=1)
    card.columnconfigure(0, weight=1)
    return card, demo


def _cell_label(parent: object, text: str) -> object:
    return Label(parent, text=text, relief="raised", borderwidth=1)


def main() -> None:
    app = Tk()
    app.title("Frame.grid uneven weights")
    app.geometry("1100x420")

    root = Frame(app)
    root.grid(row=0, column=0, padx=16, pady=16, sticky="nsew")
    app.rowconfigure(0, weight=1)
    app.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)
    root.columnconfigure(0, weight=1)

    Label(root, text="Frame.grid weight examples").grid(
        row=0,
        column=0,
        pady=(0, 12),
    )
    table = Frame(root)
    table.grid(row=1, column=0, sticky="nsew")

    for column in range(3):
        table.columnconfigure(index=column, weight=1, minsize=CARD_MIN_WIDTH)
    table.rowconfigure(index=0, weight=1, minsize=CARD_MIN_HEIGHT)

    row_card, row_demo = _build_card(table, "Rows: weight 1 / 3")
    row_demo.columnconfigure(0, weight=1)
    row_demo.rowconfigure(0, weight=1)
    row_demo.rowconfigure(1, weight=3)
    _cell_label(row_demo, "row 0\nweight=1").grid(
        row=0,
        column=0,
        sticky="nsew",
        padx=4,
        pady=4,
    )
    _cell_label(row_demo, "row 1\nweight=3").grid(
        row=1,
        column=0,
        sticky="nsew",
        padx=4,
        pady=4,
    )
    row_card.grid(row=0, column=0, padx=6, pady=6, sticky="nsew")

    column_card, column_demo = _build_card(table, "Columns: weight 1 / 3")
    column_demo.rowconfigure(0, weight=1)
    column_demo.columnconfigure(0, weight=1)
    column_demo.columnconfigure(1, weight=3)
    _cell_label(column_demo, "col 0\nweight=1").grid(
        row=0,
        column=0,
        sticky="nsew",
        padx=4,
        pady=4,
    )
    _cell_label(column_demo, "col 1\nweight=3").grid(
        row=0,
        column=1,
        sticky="nsew",
        padx=4,
        pady=4,
    )
    column_card.grid(row=0, column=1, padx=6, pady=6, sticky="nsew")

    both_card, both_demo = _build_card(table, "Rows/cols: weight 1 / 1")
    both_demo.rowconfigure(0, weight=1)
    both_demo.rowconfigure(1, weight=1)
    both_demo.columnconfigure(0, weight=1)
    both_demo.columnconfigure(1, weight=1)
    _cell_label(both_demo, "r0 c0").grid(
        row=0,
        column=0,
        sticky="nsew",
        padx=4,
        pady=4,
    )
    _cell_label(both_demo, "r0 c1").grid(
        row=0,
        column=1,
        sticky="nsew",
        padx=4,
        pady=4,
    )
    _cell_label(both_demo, "r1 c0").grid(
        row=1,
        column=0,
        sticky="nsew",
        padx=4,
        pady=4,
    )
    _cell_label(both_demo, "r1 c1").grid(
        row=1,
        column=1,
        sticky="nsew",
        padx=4,
        pady=4,
    )
    both_card.grid(row=0, column=2, padx=6, pady=6, sticky="nsew")

    app.mainloop()


if __name__ == "__main__":
    main()
