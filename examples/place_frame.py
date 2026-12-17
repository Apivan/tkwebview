"""Frame.place gallery for absolute and relative placement."""

from __future__ import annotations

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

TABLE_COLUMNS = 4
CARD_MIN_WIDTH = 220
CARD_MIN_HEIGHT = 180
DEMO_BOX_SIZE = 140


@dataclass(frozen=True)
class PlaceDemo:
    title: str
    props: dict[str, object]


def _frame(
    master: object,
    *,
    width: int | None = None,
    height: int | None = None,
    relief: str | None = None,
    borderwidth: int | None = None,
) -> object:
    options: dict[str, object] = {}
    if width is not None:
        options["width"] = width
    if height is not None:
        options["height"] = height
    if relief is not None:
        options["relief"] = relief
    if borderwidth is not None:
        options["borderwidth"] = borderwidth
    return Frame(master, **options)


def _label(
    master: object,
    text: str,
    *,
    width: int | None = None,
    height: int | None = None,
    relief: str | None = None,
    borderwidth: int | None = None,
) -> object:
    options: dict[str, object] = {}
    if width is not None:
        options["width"] = width
    if height is not None:
        options["height"] = height
    if relief is not None:
        options["relief"] = relief
    if borderwidth is not None:
        options["borderwidth"] = borderwidth
    return Label(master, text=text, **options)


def _build_card(parent: object, demo: PlaceDemo) -> object:
    card = _frame(parent, relief="ridge", borderwidth=1)
    _label(card, demo.title).pack(pady=(6, 2))
    demo_box = _frame(
        card,
        width=DEMO_BOX_SIZE,
        height=DEMO_BOX_SIZE,
        relief="groove",
        borderwidth=1,
    )
    demo_box.pack(padx=6, pady=6, expand=True, fill="both")
    widget = _label(demo_box, "widget", relief="raised", borderwidth=1)
    widget.place(**demo.props)
    return card


def main() -> None:
    app = Tk()
    app.title("Frame.place positioning gallery")
    app.geometry("1100x820")

    root = Frame(app)
    root.grid(row=0, column=0, padx=16, pady=16, sticky="nsew")
    app.rowconfigure(0, weight=1)
    app.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)
    root.columnconfigure(0, weight=1)

    _label(root, "Frame.place examples").grid(row=0, column=0, pady=(0, 12))
    table = Frame(root)
    table.grid(row=1, column=0, sticky="nsew")

    demos = [
        PlaceDemo(title="x=8 y=8", props={"x": 8, "y": 8}),
        PlaceDemo(
            title="relx=.5 rely=.5",
            props={"relx": 0.5, "rely": 0.5, "anchor": "center"},
        ),
        PlaceDemo(
            title="relx=1 anchor=ne",
            props={"relx": 1.0, "rely": 0.0, "anchor": "ne"},
        ),
        PlaceDemo(
            title="relx=0 anchor=nw",
            props={"relx": 0.0, "rely": 0.0, "anchor": "nw"},
        ),
        PlaceDemo(
            title="relx=.5 x=12",
            props={"relx": 0.5, "rely": 0.2, "x": 12, "anchor": "n"},
        ),
        PlaceDemo(
            title="relwidth=.5",
            props={"relwidth": 0.5, "relheight": 0.4, "x": 6, "y": 6},
        ),
        PlaceDemo(
            title="width=90 height=32",
            props={"x": 20, "y": 50, "width": 90, "height": 32},
        ),
        PlaceDemo(
            title="rely=1 anchor=sw",
            props={"relx": 0.0, "rely": 1.0, "anchor": "sw"},
        ),
    ]

    rows = (len(demos) + TABLE_COLUMNS - 1) // TABLE_COLUMNS
    for column in range(TABLE_COLUMNS):
        table.columnconfigure(index=column, weight=1, minsize=CARD_MIN_WIDTH)
    for row in range(rows):
        table.rowconfigure(index=row, weight=1, minsize=CARD_MIN_HEIGHT)

    for index, demo in enumerate(demos):
        row = index // TABLE_COLUMNS
        column = index % TABLE_COLUMNS
        card = _build_card(table, demo)
        card.grid(row=row, column=column, padx=6, pady=6, sticky="nsew")

    app.mainloop()


if __name__ == "__main__":
    main()
