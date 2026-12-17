"""Frame.pack gallery for pack options."""

from __future__ import annotations

from argparse import ArgumentParser, BooleanOptionalAction

parser = ArgumentParser()
parser.add_argument(
    "--use-tkinter",
    action=BooleanOptionalAction,
    default=False,
    help="Use tkinter instead of tkwebview.",
)
args, _ = parser.parse_known_args()
USE_TKINTER = args.use_tkinter

if USE_TKINTER:
    import tkinter as tk
else:
    import tkwebview as tk

Frame = tk.Frame
Label = tk.Label
Tk = tk.Tk

CARD_MIN_WIDTH = 220
CARD_MIN_HEIGHT = 180
DEMO_BOX_SIZE = 120


def main() -> None:
    app = Tk()
    app.title("Frame.pack option gallery")
    app.geometry("1100x820")

    root = Frame(app)
    root.grid(row=0, column=0, padx=16, pady=16, sticky="nsew")
    app.rowconfigure(0, weight=1)
    app.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)
    root.columnconfigure(0, weight=1)

    Label(root, text="Frame.pack examples").grid(row=0, column=0, pady=(0, 12))
    table = Frame(root)
    table.grid(row=1, column=0, sticky="nsew")

    table.columnconfigure(index=0, weight=1, minsize=CARD_MIN_WIDTH)
    table.columnconfigure(index=1, weight=1, minsize=CARD_MIN_WIDTH)
    table.columnconfigure(index=2, weight=1, minsize=CARD_MIN_WIDTH)
    table.columnconfigure(index=3, weight=1, minsize=CARD_MIN_WIDTH)
    table.rowconfigure(index=0, weight=1, minsize=CARD_MIN_HEIGHT)
    table.rowconfigure(index=1, weight=1, minsize=CARD_MIN_HEIGHT)
    table.rowconfigure(index=2, weight=1, minsize=CARD_MIN_HEIGHT)

    side_card = Frame(table, relief="ridge", borderwidth=1, name="side_card")
    side_card.grid(row=0, column=0, padx=6, pady=6, sticky="nsew")
    Label(side_card, text="side").pack(pady=(6, 2))
    side_demo = Frame(
        side_card,
        width=DEMO_BOX_SIZE,
        height=DEMO_BOX_SIZE,
        relief="groove",
        borderwidth=1,
        name="side_demo",
    )
    side_demo.pack(padx=6, pady=6, expand=True, fill="both")
    Label(side_demo, text="top", relief="raised", borderwidth=1).pack(
        side="top", padx=2, pady=2, fill="x"
    )
    Label(side_demo, text="bottom", relief="raised", borderwidth=1).pack(
        side="bottom", padx=2, pady=2, fill="x"
    )
    Label(side_demo, text="left", relief="raised", borderwidth=1).pack(
        side="left", padx=2, pady=2, fill="y"
    )
    Label(side_demo, text="right", relief="raised", borderwidth=1).pack(
        side="right", padx=2, pady=2, fill="y"
    )

    fill_x_card = Frame(table, relief="ridge", borderwidth=1)
    fill_x_card.grid(row=0, column=1, padx=6, pady=6, sticky="nsew")
    Label(fill_x_card, text="fill=x").pack(pady=(6, 2))
    fill_x_demo = Frame(
        fill_x_card,
        width=DEMO_BOX_SIZE,
        height=DEMO_BOX_SIZE,
        relief="groove",
        borderwidth=1,
    )
    fill_x_demo.pack(padx=6, pady=6, expand=True, fill="both")
    Label(fill_x_demo, text="fill=x", relief="raised", borderwidth=1).pack(
        fill="x", expand=True, padx=4, pady=4
    )

    fill_y_card = Frame(table, relief="ridge", borderwidth=1)
    fill_y_card.grid(row=0, column=2, padx=6, pady=6, sticky="nsew")
    Label(fill_y_card, text="fill=y").pack(pady=(6, 2))
    fill_y_demo = Frame(
        fill_y_card,
        width=DEMO_BOX_SIZE,
        height=DEMO_BOX_SIZE,
        relief="groove",
        borderwidth=1,
    )
    fill_y_demo.pack(padx=6, pady=6, expand=True, fill="both")
    Label(fill_y_demo, text="fill=y", relief="raised", borderwidth=1).pack(
        fill="y", expand=True, padx=4, pady=4
    )

    fill_both_card = Frame(table, relief="ridge", borderwidth=1)
    fill_both_card.grid(row=0, column=3, padx=6, pady=6, sticky="nsew")
    Label(fill_both_card, text="fill=both").pack(pady=(6, 2))
    fill_both_demo = Frame(
        fill_both_card,
        width=DEMO_BOX_SIZE,
        height=DEMO_BOX_SIZE,
        relief="groove",
        borderwidth=1,
    )
    fill_both_demo.pack(padx=6, pady=6, expand=True, fill="both")
    Label(fill_both_demo, text="fill=both", relief="raised", borderwidth=1).pack(
        fill="both", expand=True, padx=4, pady=4
    )

    expand_card = Frame(table, relief="ridge", borderwidth=1)
    expand_card.grid(row=1, column=0, padx=6, pady=6, sticky="nsew")
    Label(expand_card, text="expand").pack(pady=(6, 2))
    expand_demo = Frame(
        expand_card,
        width=DEMO_BOX_SIZE,
        height=DEMO_BOX_SIZE,
        relief="groove",
        borderwidth=1,
    )
    expand_demo.pack(padx=6, pady=6, expand=True, fill="both")
    Label(expand_demo, text="expand", relief="raised", borderwidth=1).pack(
        expand=True, padx=4, pady=4
    )
    Label(expand_demo, text="fixed", relief="raised", borderwidth=1).pack(
        padx=4, pady=4
    )

    anchor_nw_card = Frame(table, relief="ridge", borderwidth=1)
    anchor_nw_card.grid(row=1, column=1, padx=6, pady=6, sticky="nsew")
    Label(anchor_nw_card, text="anchor=nw").pack(pady=(6, 2))
    anchor_nw_demo = Frame(
        anchor_nw_card,
        width=DEMO_BOX_SIZE,
        height=DEMO_BOX_SIZE,
        relief="groove",
        borderwidth=1,
    )
    anchor_nw_demo.pack(padx=6, pady=6, expand=True, fill="both")
    Label(anchor_nw_demo, text="nw", relief="raised", borderwidth=1).pack(
        expand=True, anchor="nw", padx=4, pady=4
    )

    anchor_center_card = Frame(table, relief="ridge", borderwidth=1)
    anchor_center_card.grid(row=1, column=2, padx=6, pady=6, sticky="nsew")
    Label(anchor_center_card, text="anchor=center").pack(pady=(6, 2))
    anchor_center_demo = Frame(
        anchor_center_card,
        width=DEMO_BOX_SIZE,
        height=DEMO_BOX_SIZE,
        relief="groove",
        borderwidth=1,
    )
    anchor_center_demo.pack(padx=6, pady=6, expand=True, fill="both")
    Label(anchor_center_demo, text="center", relief="raised", borderwidth=1).pack(
        expand=True, anchor="center", padx=4, pady=4
    )

    anchor_se_card = Frame(table, relief="ridge", borderwidth=1)
    anchor_se_card.grid(row=1, column=3, padx=6, pady=6, sticky="nsew")
    Label(anchor_se_card, text="anchor=se").pack(pady=(6, 2))
    anchor_se_demo = Frame(
        anchor_se_card,
        width=DEMO_BOX_SIZE,
        height=DEMO_BOX_SIZE,
        relief="groove",
        borderwidth=1,
    )
    anchor_se_demo.pack(padx=6, pady=6, expand=True, fill="both")
    Label(anchor_se_demo, text="se", relief="raised", borderwidth=1).pack(
        expand=True, anchor="se", padx=4, pady=4
    )

    padding_card = Frame(table, relief="ridge", borderwidth=1)
    padding_card.grid(row=2, column=0, padx=6, pady=6, sticky="nsew")
    Label(padding_card, text="padx/ipadx").pack(pady=(6, 2))
    padding_demo = Frame(
        padding_card,
        width=DEMO_BOX_SIZE,
        height=DEMO_BOX_SIZE,
        relief="groove",
        borderwidth=1,
    )
    padding_demo.pack(padx=6, pady=6, expand=True, fill="both")
    Label(padding_demo, text="padx/pady", relief="raised", borderwidth=1).pack(
        padx=(12, 4), pady=(10, 4)
    )
    Label(padding_demo, text="ipadx/ipady", relief="raised", borderwidth=1).pack(
        ipadx=10, ipady=6, padx=4, pady=4
    )

    order_card = Frame(table, relief="ridge", borderwidth=1)
    order_card.grid(row=2, column=1, padx=6, pady=6, sticky="nsew")
    Label(order_card, text="before/after").pack(pady=(6, 2))
    order_demo = Frame(
        order_card,
        width=DEMO_BOX_SIZE,
        height=DEMO_BOX_SIZE,
        relief="groove",
        borderwidth=1,
    )
    order_demo.pack(padx=6, pady=6, expand=True, fill="both")
    order_first = Label(order_demo, text="first", relief="raised", borderwidth=1)
    order_first.pack(padx=2, pady=2)
    order_second = Label(order_demo, text="second", relief="raised", borderwidth=1)
    order_second.pack(padx=2, pady=2)
    Label(order_demo, text="before", relief="raised", borderwidth=1).pack(
        before=order_second, padx=2, pady=2
    )
    Label(order_demo, text="after", relief="raised", borderwidth=1).pack(
        after=order_first, padx=2, pady=2
    )

    in_card = Frame(table, relief="ridge", borderwidth=1)
    in_card.grid(row=2, column=2, padx=6, pady=6, sticky="nsew")
    Label(in_card, text="in_=frame").pack(pady=(6, 2))
    in_demo = Frame(
        in_card,
        width=DEMO_BOX_SIZE,
        height=DEMO_BOX_SIZE,
        relief="groove",
        borderwidth=1,
    )
    in_demo.pack(padx=6, pady=6, expand=True, fill="both")
    in_left = Frame(in_demo, relief="ridge", borderwidth=1)
    in_left.pack(side="left", expand=True, fill="both", padx=2, pady=2)
    in_right = Frame(in_demo, relief="ridge", borderwidth=1)
    in_right.pack(side="right", expand=True, fill="both", padx=2, pady=2)
    Label(in_demo, text="in left", relief="raised", borderwidth=1).pack(
        in_=in_left, padx=4, pady=4
    )
    Label(in_demo, text="in right", relief="raised", borderwidth=1).pack(
        in_=in_right, padx=4, pady=4
    )

    app.mainloop()


if __name__ == "__main__":
    main()
