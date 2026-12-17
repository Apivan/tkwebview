"""Frame.grid gallery for sticky and span settings."""

from __future__ import annotations

import math
from argparse import ArgumentParser, BooleanOptionalAction
from dataclasses import dataclass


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

TABLE_COLUMNS = 8
CARD_MIN_WIDTH = 150
CARD_MIN_HEIGHT = 140
DEMO_BOX_SIZE = 96
SPAN_GRID_MIN = 3


@dataclass(frozen=True)
class StickyDemo:
    label: str
    sticky: str


@dataclass(frozen=True)
class SpanDemo:
    rowspan: int
    columnspan: int


STICKY_DEMOS = [
    StickyDemo(label="center", sticky=""),
    StickyDemo(label="n", sticky="n"),
    StickyDemo(label="s", sticky="s"),
    StickyDemo(label="e", sticky="e"),
    StickyDemo(label="w", sticky="w"),
    StickyDemo(label="ne", sticky="ne"),
    StickyDemo(label="nw", sticky="nw"),
    StickyDemo(label="se", sticky="se"),
    StickyDemo(label="sw", sticky="sw"),
    StickyDemo(label="nsew", sticky="nsew"),
]

SPAN_DEMOS = [
    SpanDemo(rowspan=2, columnspan=1),
    SpanDemo(rowspan=1, columnspan=2),
    SpanDemo(rowspan=2, columnspan=2),
    SpanDemo(rowspan=3, columnspan=1),
    SpanDemo(rowspan=1, columnspan=3),
    SpanDemo(rowspan=2, columnspan=3),
    SpanDemo(rowspan=3, columnspan=2),
]


def main() -> None:
    app = Tk()
    app.title("Frame.grid sticky + span gallery")
    app.geometry("1200x900")

    root = Frame(app)
    root.grid(row=0, column=0, padx=16, pady=16, sticky="nsew")
    app.rowconfigure(0, weight=1)
    app.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)
    root.columnconfigure(0, weight=1)

    header = Label(root, text="Frame.grid sticky and span examples")
    header.grid(row=0, column=0, pady=(0, 12))

    table = Frame(root)
    table.grid(row=1, column=0, sticky="nsew")

    cards: list[tuple[str, StickyDemo | SpanDemo]] = [
        ("sticky", demo) for demo in STICKY_DEMOS
    ]
    cards.extend(("span", demo) for demo in SPAN_DEMOS)

    rows = max(8, math.ceil(len(cards) / TABLE_COLUMNS))
    for column in range(TABLE_COLUMNS):
        table.columnconfigure(index=column, weight=1, minsize=CARD_MIN_WIDTH)
    for row in range(rows):
        table.rowconfigure(index=row, weight=1, minsize=CARD_MIN_HEIGHT)

    for index, (kind, demo) in enumerate(cards):
        row = index // TABLE_COLUMNS
        column = index % TABLE_COLUMNS
        if kind == "sticky":
            card = Frame(table, relief="ridge", borderwidth=1)
            title = Label(card, text=f"sticky={demo.label}")
            title.grid(row=0, column=0, padx=6, pady=(6, 2))

            demo_box = Frame(card)
            demo_box.grid(row=1, column=0, padx=6, pady=6, sticky="nsew")
            demo_box.configure(
                width=DEMO_BOX_SIZE,
                height=DEMO_BOX_SIZE,
                relief="groove",
                borderwidth=1,
            )
            demo_box.grid_propagate(False)
            demo_box.rowconfigure(0, weight=1)
            demo_box.columnconfigure(0, weight=1)

            widget = Label(demo_box, text="widget", relief="raised", borderwidth=1)
            widget.grid(row=0, column=0, sticky=demo.sticky, padx=4, pady=4)

            card.rowconfigure(1, weight=1)
        else:
            card = Frame(table, relief="ridge", borderwidth=1)
            title = Label(
                card,
                text=f"rowspan={demo.rowspan} colspan={demo.columnspan}",
            )
            title.grid(row=0, column=0, padx=6, pady=(6, 2))

            demo_box = Frame(card)
            demo_box.grid(row=1, column=0, padx=6, pady=6, sticky="nsew")
            grid_size = max(SPAN_GRID_MIN, demo.rowspan + 1, demo.columnspan + 1)
            cell_size = max(16, DEMO_BOX_SIZE // grid_size)

            demo_box.configure(
                width=DEMO_BOX_SIZE,
                height=DEMO_BOX_SIZE,
                relief="groove",
                borderwidth=1,
            )
            demo_box.grid_propagate(False)
            for grid_row in range(grid_size):
                demo_box.rowconfigure(index=grid_row, weight=1, minsize=cell_size)
            for grid_column in range(grid_size):
                demo_box.columnconfigure(
                    index=grid_column,
                    weight=1,
                    minsize=cell_size,
                )

            for grid_row in range(grid_size):
                for grid_column in range(grid_size):
                    if grid_row < demo.rowspan and grid_column < demo.columnspan:
                        continue
                    placeholder = Label(
                        demo_box,
                        text=".",
                        width=2,
                        height=1,
                        relief="ridge",
                        borderwidth=1,
                    )
                    placeholder.grid(row=grid_row, column=grid_column, sticky="nsew")

            span_label = Label(
                demo_box,
                text=f"{demo.rowspan}x{demo.columnspan}",
                relief="raised",
                borderwidth=1,
            )
            span_label.grid(
                row=0,
                column=0,
                rowspan=demo.rowspan,
                columnspan=demo.columnspan,
                sticky="nsew",
                padx=2,
                pady=2,
            )

            card.rowconfigure(1, weight=1)
        card.grid(row=row, column=column, padx=6, pady=6, sticky="nsew")

    app.mainloop()


if __name__ == "__main__":
    main()
