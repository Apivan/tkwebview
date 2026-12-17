"""Treeview click and double-click event demo."""

from __future__ import annotations

from argparse import ArgumentParser, BooleanOptionalAction
from typing import Any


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

    Button = ttk.Button
    Frame = ttk.Frame
    Label = ttk.Label
    LabelFrame = ttk.LabelFrame
    Treeview = ttk.Treeview
    StringVar = tk.StringVar
    Tk = tk.Tk
else:
    import tkwebview as tk

    Button = tk.Button
    Frame = tk.Frame
    Label = tk.Label
    LabelFrame = tk.LabelFrame
    Treeview = tk.Treeview
    StringVar = tk.StringVar
    Tk = tk.Tk


def _resolve_event_names() -> tuple[str, str]:
    if USE_TKINTER:
        return "<ButtonRelease-1>", "<Double-1>"
    return "click", "dblclick"


def _extract_event_data(tree: Any, event: object) -> dict[str, object]:
    if isinstance(event, dict):
        return {
            "row_id": event.get("row_id") or "",
            "column_id": event.get("column_id") or "",
            "row_index": event.get("row_index"),
            "column_index": event.get("column_index"),
            "value": event.get("value"),
            "selection": event.get("selection") or [],
        }

    row_id = ""
    column_id = ""
    row_index = None
    column_index = None
    value: object = ""
    selection: tuple[str, ...] = ()

    if hasattr(tree, "identify_row") and hasattr(event, "y"):
        row_id = tree.identify_row(event.y)
    if hasattr(tree, "identify_column") and hasattr(event, "x"):
        column_id = tree.identify_column(event.x)
    if row_id and hasattr(tree, "index"):
        try:
            row_index = tree.index(row_id)
        except Exception:
            row_index = None
    if column_id and isinstance(column_id, str) and column_id.startswith("#"):
        try:
            column_index = int(column_id[1:])
        except ValueError:
            column_index = None
    if row_id and hasattr(tree, "item"):
        if column_id == "#0":
            value = tree.item(row_id, "text")
        elif column_index is not None and column_index > 0:
            values = tree.item(row_id, "values")
            if values and column_index - 1 < len(values):
                value = values[column_index - 1]
    if hasattr(tree, "selection"):
        try:
            selection = tree.selection()
        except Exception:
            selection = ()

    return {
        "row_id": row_id,
        "column_id": column_id,
        "row_index": row_index,
        "column_index": column_index,
        "value": value,
        "selection": selection,
    }


def _format_event(source: str, data: dict[str, object]) -> str:
    row_id = data.get("row_id") or "-"
    column_id = data.get("column_id") or "-"
    value = data.get("value")
    row_index = data.get("row_index")
    column_index = data.get("column_index")
    return (
        f"{source}: row={row_id} col={column_id} value={value} "
        f"row_index={row_index} col_index={column_index}"
    )


def _format_selection(source: str, data: dict[str, object]) -> str:
    selection = data.get("selection") or []
    return f"{source} selection: {selection}"


def _seed_tree(tree: Any, rows: list[dict[str, object]]) -> list[str]:
    ids: list[str] = []
    for row in rows:
        row_id = tree.insert(
            "",
            "end",
            iid=row["id"],
            text=row["text"],
            values=row["values"],
        )
        ids.append(str(row_id))
    return ids


def _select_rows(tree: Any, row_ids: list[str]) -> None:
    if USE_TKINTER:
        if row_ids:
            tree.selection_set(*row_ids)
        elif hasattr(tree, "selection_remove"):
            tree.selection_remove(tree.selection())
        return
    tree.selection_set(row_ids)


def main() -> None:
    click_event, dblclick_event = _resolve_event_names()

    app = Tk()
    app.title("Treeview event playground")
    app.geometry("1200x720")

    root = Frame(app)
    root.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
    app.rowconfigure(0, weight=1)
    app.columnconfigure(0, weight=1)
    root.columnconfigure(0, weight=1)
    root.columnconfigure(1, weight=1)
    root.rowconfigure(1, weight=1)

    Label(root, text="Treeview click + double-click events").grid(
        row=0, column=0, columnspan=2, sticky="w", pady=(0, 12)
    )

    left_frame = LabelFrame(root, text="Backlog")
    left_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
    left_frame.rowconfigure(0, weight=1)
    left_frame.columnconfigure(0, weight=1)

    right_frame = LabelFrame(root, text="Inventory")
    right_frame.grid(row=1, column=1, sticky="nsew")
    right_frame.rowconfigure(0, weight=1)
    right_frame.columnconfigure(0, weight=1)

    tree_left = Treeview(
        left_frame,
        columns=("status", "owner", "eta"),
        height=8,
        selectmode="extended",
    )
    tree_left.grid(
        row=0,
        column=0,
        columnspan=2,
        sticky="nsew",
        padx=8,
        pady=8,
    )
    tree_left.heading("#0", text="Ticket")
    tree_left.heading("status", text="Status")
    tree_left.heading("owner", text="Owner")
    tree_left.heading("eta", text="ETA")
    tree_left.column("#0", width=160)
    tree_left.column("status", width=110)
    tree_left.column("owner", width=120)
    tree_left.column("eta", width=100)

    backlog_rows = [
        {
            "id": "T-1001",
            "text": "Order Intake",
            "values": ("Open", "Kim", "2d"),
        },
        {
            "id": "T-1002",
            "text": "Fraud Review",
            "values": ("Blocked", "Lee", "1d"),
        },
        {
            "id": "T-1003",
            "text": "Webhook Retry",
            "values": ("Queued", "Ari", "4h"),
        },
        {
            "id": "T-1004",
            "text": "Vendor Sync",
            "values": ("Open", "Rao", "6h"),
        },
        {
            "id": "T-1005",
            "text": "Account Merge",
            "values": ("In QA", "Sam", "1d"),
        },
        {
            "id": "T-1006",
            "text": "Invoice Split",
            "values": ("Open", "Zoe", "3d"),
        },
        {
            "id": "T-1007",
            "text": "Rate Limit",
            "values": ("Open", "Max", "2h"),
        },
        {
            "id": "T-1008",
            "text": "New Partner",
            "values": ("Review", "Noa", "5d"),
        },
        {
            "id": "T-1009",
            "text": "Cache Warm",
            "values": ("Done", "Ivy", "-"),
        },
        {
            "id": "T-1010",
            "text": "Schema Drift",
            "values": ("Open", "Eli", "8h"),
        },
        {
            "id": "T-1011",
            "text": "Edge Rollout",
            "values": ("Staged", "Bo", "3d"),
        },
        {
            "id": "T-1012",
            "text": "Audit Export",
            "values": ("Open", "Kai", "2d"),
        },
    ]
    left_ids = _seed_tree(tree_left, backlog_rows)

    Button(
        left_frame,
        text="Select first",
        command=lambda: _select_rows(tree_left, left_ids[:1]),
    ).grid(row=1, column=0, sticky="w", padx=8, pady=(0, 8))
    Button(
        left_frame,
        text="Select 3 rows",
        command=lambda: _select_rows(tree_left, left_ids[2:5]),
    ).grid(row=1, column=1, sticky="e", padx=8, pady=(0, 8))

    tree_right = Treeview(
        right_frame,
        columns=("location", "stock", "risk"),
        # height=8,
        selectmode="browse",
    )
    tree_right.grid(
        row=0,
        column=0,
        columnspan=2,
        sticky="nsew",
        padx=8,
        pady=8,
    )
    tree_right.heading("#0", text="SKU")
    tree_right.heading("location", text="Location")
    tree_right.heading("stock", text="Stock")
    tree_right.heading("risk", text="Risk")
    tree_right.column("#0", width=140)
    tree_right.column("location", width=120)
    tree_right.column("stock", width=90)
    tree_right.column("risk", width=90)

    inventory_rows = [
        {
            "id": "SKU-044",
            "text": "Cordless Fan",
            "values": ("SEA", 18, "Low"),
        },
        {
            "id": "SKU-107",
            "text": "Travel Dock",
            "values": ("LAX", 6, "Med"),
        },
        {
            "id": "SKU-112",
            "text": "Smart Plug",
            "values": ("DFW", 41, "Low"),
        },
        {
            "id": "SKU-201",
            "text": "Mesh Router",
            "values": ("AMS", 3, "High"),
        },
        {
            "id": "SKU-255",
            "text": "Desk Light",
            "values": ("JFK", 29, "Low"),
        },
        {
            "id": "SKU-301",
            "text": "Keyboard",
            "values": ("SFO", 12, "Med"),
        },
        {
            "id": "SKU-365",
            "text": "USB-C Hub",
            "values": ("MIA", 24, "Low"),
        },
        {
            "id": "SKU-410",
            "text": "Thermal Pad",
            "values": ("CDG", 7, "Med"),
        },
        {
            "id": "SKU-488",
            "text": "Wall Mount",
            "values": ("ORD", 9, "Low"),
        },
        {
            "id": "SKU-502",
            "text": "Cable Kit",
            "values": ("YYZ", 14, "Low"),
        },
        {
            "id": "SKU-550",
            "text": "Ethernet",
            "values": ("PHX", 5, "High"),
        },
    ]
    right_ids = _seed_tree(tree_right, inventory_rows)

    Button(
        right_frame,
        text="Select last",
        command=lambda: _select_rows(tree_right, right_ids[-1:]),
    ).grid(row=1, column=0, sticky="w", padx=8, pady=(0, 8))
    Button(
        right_frame,
        text="Clear selection",
        command=lambda: _select_rows(tree_right, []),
    ).grid(row=1, column=1, sticky="e", padx=8, pady=(0, 8))

    click_var = StringVar(value="Click a row to see the event payload.")
    dblclick_var = StringVar(value="Double-click a row to compare payloads.")
    selection_var = StringVar(value="Selection: []")

    event_frame = LabelFrame(root, text="Event Monitor")
    event_frame.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(12, 0))
    event_frame.columnconfigure(1, weight=1)

    Label(event_frame, text="Last click").grid(
        row=0, column=0, sticky="w", padx=8, pady=6
    )
    Label(event_frame, textvariable=click_var).grid(
        row=0, column=1, sticky="w", padx=8, pady=6
    )
    Label(event_frame, text="Last double-click").grid(
        row=1, column=0, sticky="w", padx=8, pady=6
    )
    Label(event_frame, textvariable=dblclick_var).grid(
        row=1, column=1, sticky="w", padx=8, pady=6
    )
    Label(event_frame, text="Selection").grid(
        row=2, column=0, sticky="w", padx=8, pady=6
    )
    Label(event_frame, textvariable=selection_var).grid(
        row=2, column=1, sticky="w", padx=8, pady=6
    )

    def handle_click(source: str, tree: Any, event: object) -> None:
        data = _extract_event_data(tree, event)
        click_var.set(_format_event(source, data))
        selection_var.set(_format_selection(source, data))

    def handle_dblclick(source: str, tree: Any, event: object) -> None:
        data = _extract_event_data(tree, event)
        dblclick_var.set(_format_event(source, data))

    tree_left.bind(
        click_event,
        lambda event, tree=tree_left: handle_click("Backlog", tree, event),
    )
    tree_left.bind(
        dblclick_event,
        lambda event, tree=tree_left: handle_dblclick("Backlog", tree, event),
    )
    tree_right.bind(
        click_event,
        lambda event, tree=tree_right: handle_click("Inventory", tree, event),
    )
    tree_right.bind(
        dblclick_event,
        lambda event, tree=tree_right: handle_dblclick("Inventory", tree, event),
    )

    app.mainloop()


if __name__ == "__main__":
    main()
