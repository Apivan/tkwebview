"""Listbox selection demo."""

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
    Entry = ttk.Entry
    Frame = ttk.Frame
    Label = ttk.Label
    LabelFrame = ttk.LabelFrame
    Listbox = tk.Listbox
    StringVar = tk.StringVar
    Tk = tk.Tk
    END = tk.END
else:
    import tkwebview as tk

    Button = tk.Button
    Entry = tk.Entry
    Frame = tk.Frame
    Label = tk.Label
    LabelFrame = tk.LabelFrame
    Listbox = tk.Listbox
    StringVar = tk.StringVar
    Tk = tk.Tk
    END = tk.END


def _maybe_name(name: str) -> dict[str, str]:
    if USE_TKINTER:
        return {}
    return {"name": name}


def _resolve_indices(listbox: Any) -> list[int]:
    indices = listbox.curselection()
    return [int(index) for index in indices]


def _selection_values(listbox: Any) -> list[str]:
    return [str(listbox.get(index)) for index in _resolve_indices(listbox)]


def _format_selection(label: str, items: list[str]) -> str:
    if not items:
        return f"{label} selection: None"
    return f"{label} selection: {', '.join(items)}"


def main() -> None:
    app = Tk()
    app.title("Listbox selection playground")
    app.geometry("960x540")

    root = Frame(app)
    root.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
    app.rowconfigure(0, weight=1)
    app.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)
    root.columnconfigure(0, weight=1)
    root.columnconfigure(2, weight=1)

    Label(root, text="Listbox selection playground").grid(
        row=0,
        column=0,
        columnspan=3,
        sticky="w",
        pady=(0, 12),
    )

    backlog_frame = LabelFrame(root, text="Backlog")
    backlog_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
    backlog_frame.rowconfigure(0, weight=1)
    backlog_frame.columnconfigure(0, weight=1)

    queue_frame = LabelFrame(root, text="Queue")
    queue_frame.grid(row=1, column=2, sticky="nsew", padx=(12, 0))
    queue_frame.rowconfigure(0, weight=1)
    queue_frame.columnconfigure(0, weight=1)

    backlog_box = Listbox(
        backlog_frame,
        height=8,
        selectmode="extended",
        **_maybe_name("listbox-backlog"),
    )
    backlog_box.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

    queue_box = Listbox(
        queue_frame,
        height=8,
        selectmode="browse",
        **_maybe_name("listbox-queue"),
    )
    queue_box.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

    control_frame = Frame(root)
    control_frame.grid(row=1, column=1, sticky="n", padx=12)

    new_item_var = StringVar(value="")
    Entry(
        control_frame,
        textvariable=new_item_var,
        **_maybe_name("listbox-new-item"),
    ).pack(
        fill="x",
        padx=6,
        pady=(0, 8),
    )

    def add_item() -> None:
        text = new_item_var.get().strip()
        if not text:
            return
        backlog_box.insert(END, text)
        new_item_var.set("")
        update_selection_labels()

    def move_to_queue() -> None:
        indices = _resolve_indices(backlog_box)
        if not indices:
            return
        items = [backlog_box.get(index) for index in indices]
        for item in items:
            queue_box.insert(END, item)
        for index in reversed(indices):
            backlog_box.delete(index)
        update_selection_labels()

    def remove_from_queue() -> None:
        indices = _resolve_indices(queue_box)
        if not indices:
            return
        for index in reversed(indices):
            queue_box.delete(index)
        update_selection_labels()

    Button(control_frame, text="Add item", command=add_item).pack(
        fill="x",
        padx=6,
        pady=(0, 6),
    )
    Button(control_frame, text="Move to queue", command=move_to_queue).pack(
        fill="x",
        padx=6,
        pady=(0, 6),
    )
    Button(control_frame, text="Remove from queue", command=remove_from_queue).pack(
        fill="x",
        padx=6,
        pady=(0, 6),
    )

    backlog_selection = StringVar(value=_format_selection("Backlog", []))
    queue_selection = StringVar(value=_format_selection("Queue", []))

    Label(
        root,
        textvariable=backlog_selection,
        **_maybe_name("listbox-backlog-selection"),
    ).grid(row=2, column=0, sticky="w", pady=(12, 0))
    Label(
        root,
        textvariable=queue_selection,
        **_maybe_name("listbox-queue-selection"),
    ).grid(row=2, column=2, sticky="w", pady=(12, 0))

    def update_selection_labels() -> None:
        backlog_items = _selection_values(backlog_box)
        queue_items = _selection_values(queue_box)
        backlog_selection.set(_format_selection("Backlog", backlog_items))
        queue_selection.set(_format_selection("Queue", queue_items))

    def handle_select(event: object) -> None:
        _ = event
        update_selection_labels()

    backlog_box.bind("<<ListboxSelect>>", handle_select)
    queue_box.bind("<<ListboxSelect>>", handle_select)

    for item in [
        "Onboard accounts",
        "Triaged inbound",
        "Schedule rollout",
        "Resolve refund",
        "Update documentation",
        "Post-mortem review",
    ]:
        backlog_box.insert(END, item)

    update_selection_labels()
    app.mainloop()


if __name__ == "__main__":
    main()
