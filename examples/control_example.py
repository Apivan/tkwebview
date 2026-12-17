"""Showcase core controls supported by TkWebview."""

from __future__ import annotations

import time
from argparse import ArgumentParser, BooleanOptionalAction
from functools import partial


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
    Checkbutton = ttk.Checkbutton
    Combobox = ttk.Combobox
    Entry = ttk.Entry
    Frame = ttk.Frame
    Label = ttk.Label
    LabelFrame = ttk.LabelFrame
    Menubutton = ttk.Menubutton
    OptionMenu = ttk.OptionMenu
    Progressbar = ttk.Progressbar
    Radiobutton = ttk.Radiobutton
    Scale = ttk.Scale
    Scrollbar = ttk.Scrollbar
    Separator = ttk.Separator
    Sizegrip = ttk.Sizegrip
    Spinbox = ttk.Spinbox
    Treeview = ttk.Treeview
    BooleanVar = tk.BooleanVar
    DoubleVar = tk.DoubleVar
    IntVar = tk.IntVar
    StringVar = tk.StringVar
    Menu = tk.Menu
    Tk = tk.Tk
else:
    import tkwebview as tk

    Button = tk.Button
    Checkbutton = tk.Checkbutton
    Combobox = tk.Combobox
    Entry = tk.Entry
    Frame = tk.Frame
    Label = tk.Label
    LabelFrame = tk.LabelFrame
    Menubutton = tk.Menubutton
    OptionMenu = tk.OptionMenu
    Progressbar = tk.Progressbar
    Radiobutton = tk.Radiobutton
    Scale = tk.Scale
    Scrollbar = tk.Scrollbar
    Separator = tk.Separator
    Sizegrip = tk.Sizegrip
    Spinbox = tk.Spinbox
    Treeview = tk.Treeview
    BooleanVar = tk.BooleanVar
    DoubleVar = tk.DoubleVar
    IntVar = tk.IntVar
    StringVar = tk.StringVar
    Menu = tk.Menu
    Tk = tk.Tk


def _configure_grid(container: object, rows: int, columns: int) -> None:
    for row in range(rows):
        container.rowconfigure(index=row, weight=1)
    for column in range(columns):
        container.columnconfigure(index=column, weight=1)


CUSTOM_EVENT = "<<CustomEvent>>"
UNIVERSAL_EVENTS = (
    "<Button-1>",
    "<Button-2>",
    "<Button-3>",
    "<Double-Button-1>",
    "<Enter>",
    "<Leave>",
    "<Motion>",
    "<FocusIn>",
    "<FocusOut>",
    "<Key>",
    "<Return>",
    "<Configure>",
    CUSTOM_EVENT,
)
MAX_EVENT_LINES = 8
MOTION_THROTTLE_SECONDS = 0.2
LOG_FRAME_WIDTH = 520
MAX_EVENT_TEXT = 80


def _maybe_name(name: str) -> dict[str, str]:
    if USE_TKINTER:
        return {}
    return {"name": name}


def _format_event_details(event: object) -> str:
    parts: list[str] = []
    if isinstance(event, dict) and not hasattr(event, "widget"):
        event_type = event.get("type")
        if event_type:
            parts.append(f"type={event_type}")
        if event.get("x") is not None and event.get("y") is not None:
            parts.append(f"xy=({int(event['x'])},{int(event['y'])})")
        if event.get("button") is not None:
            parts.append(f"button={event['button']}")
        if event.get("key"):
            parts.append(f"key={event['key']}")
        if event.get("width") is not None and event.get("height") is not None:
            parts.append(f"size={int(event['width'])}x{int(event['height'])}")
        data = event.get("data")
        if data is not None:
            parts.append(f"data={data}")
        return " ".join(parts)
    event_type = getattr(event, "type", None)
    if event_type is not None:
        parts.append(f"type={event_type}")
    if hasattr(event, "x") and hasattr(event, "y"):
        if not isinstance(event, dict) or ("x" in event and "y" in event):
            parts.append(f"xy=({event.x},{event.y})")
    if hasattr(event, "num") and event.num:
        parts.append(f"button={event.num}")
    if hasattr(event, "keysym") and event.keysym:
        parts.append(f"key={event.keysym}")
    if hasattr(event, "width") and hasattr(event, "height"):
        if event.width and event.height:
            parts.append(f"size={event.width}x{event.height}")
    data = getattr(event, "data", None)
    if data is not None:
        parts.append(f"data={data}")
    widget = getattr(event, "widget", None)
    if widget is not None:
        name = getattr(widget, "object_name", None)
        if not name:
            name = getattr(widget, "widget_id", None)
        if name:
            parts.append(f"widget={name}")
    return " ".join(parts)


def _format_event_line(source: str, event_name: str, event: object) -> str:
    details = _format_event_details(event)
    if details:
        text = f"{source} {event_name} {details}"
    else:
        text = f"{source} {event_name}"
    return _clamp_text(text, MAX_EVENT_TEXT)


def _resolve_context_coords(event: object) -> tuple[int, int]:
    if isinstance(event, dict):
        x_root = event.get("x_root")
        y_root = event.get("y_root")
        if x_root is None or y_root is None:
            x_root = event.get("x", 0)
            y_root = event.get("y", 0)
    else:
        x_root = getattr(event, "x_root", None)
        y_root = getattr(event, "y_root", None)
        if x_root is None or y_root is None:
            x_root = getattr(event, "x", 0)
            y_root = getattr(event, "y", 0)
    try:
        return int(x_root), int(y_root)
    except (TypeError, ValueError):
        return 0, 0


def _clamp_text(text: str, max_length: int) -> str:
    if len(text) <= max_length:
        return text
    if max_length <= 3:
        return text[:max_length]
    return f"{text[: max_length - 3]}..."


def main() -> None:
    app = Tk()
    app.title("TkWebview control gallery")
    app.geometry("1200x820")

    root = Frame(app)
    root.grid(row=0, column=0, padx=16, pady=16, sticky="nsew")
    app.rowconfigure(0, weight=1)
    app.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)
    root.rowconfigure(2, weight=0)
    root.columnconfigure(0, weight=1)

    Label(root, text="Control gallery (tkwebview/tkinter)").grid(
        row=0, column=0, pady=(0, 12)
    )

    content = Frame(root)
    content.grid(row=1, column=0, sticky="nsew")
    _configure_grid(content, rows=4, columns=3)

    # Checkbuttons
    check_frame = LabelFrame(content, text="Checkbutton")
    check_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
    check_a = BooleanVar(value=False)
    check_b = BooleanVar(value=True)
    Checkbutton(check_frame, text="Unchecked", variable=check_a).pack(padx=8, pady=6)
    Checkbutton(check_frame, text="Checked", variable=check_b).pack(padx=8, pady=6)

    # Radiobuttons
    radio_frame = LabelFrame(content, text="Radiobutton")
    radio_frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
    radio_choice = IntVar(value=1)
    Radiobutton(radio_frame, text="Choice 1", variable=radio_choice, value=1).pack(
        padx=8, pady=6
    )
    Radiobutton(radio_frame, text="Choice 2", variable=radio_choice, value=2).pack(
        padx=8, pady=6
    )

    # Separator
    separator_frame = LabelFrame(content, text="Separator")
    separator_frame.grid(row=2, column=0, padx=10, pady=10, sticky="nsew")
    Label(separator_frame, text="Horizontal").pack(padx=8, pady=(6, 2))
    Separator(separator_frame).pack(fill="x", padx=8, pady=(0, 8))
    Label(separator_frame, text="Vertical").pack(padx=8, pady=(0, 2))
    vertical_row = Frame(separator_frame)
    vertical_row.pack(padx=8, pady=(0, 6))
    Label(vertical_row, text="Left").pack(side="left", padx=(0, 6))
    Separator(vertical_row, orient="vertical").pack(side="left", fill="y", padx=6)
    Label(vertical_row, text="Right").pack(side="left", padx=(6, 0))

    # Scrollbars
    scroll_frame = LabelFrame(content, text="Scrollbar")
    scroll_frame.grid(row=3, column=0, padx=10, pady=10, sticky="nsew")
    Scrollbar(scroll_frame, orient="horizontal").pack(fill="x", padx=8, pady=(8, 6))
    Scrollbar(scroll_frame, orient="vertical").pack(fill="y", padx=8, pady=(0, 8))

    # Entry + Spinbox
    entry_frame = LabelFrame(content, text="Entry / Spinbox")
    entry_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
    entry_var = StringVar(value="Editable")
    Entry(entry_frame, textvariable=entry_var).pack(fill="x", padx=8, pady=(8, 6))
    Spinbox(entry_frame, from_=0, to=10, increment=1).pack(
        fill="x", padx=8, pady=(0, 8)
    )

    # Combobox + OptionMenu
    combo_frame = LabelFrame(content, text="Combobox / OptionMenu")
    combo_frame.grid(row=1, column=1, padx=10, pady=10, sticky="nsew")
    combo_values = ["Alpha", "Beta", "Gamma"]
    combo = Combobox(combo_frame, values=combo_values)
    combo.pack(fill="x", padx=8, pady=(8, 6))
    combo.current(0)
    option_values_primary = ["Alpha", "Beta", "Gamma"]
    option_values_secondary = ["Delta", "Epsilon", "Zeta"]
    option_var = StringVar(value=option_values_primary[0])
    option_status = StringVar(value=f"Selected: {option_var.get()}")
    option_menu = OptionMenu(
        combo_frame,
        option_var,
        *option_values_primary,
        **_maybe_name("dynamic-optionmenu"),
    )
    option_menu.pack(fill="x", padx=8, pady=(0, 6))

    def on_option_change(value: str) -> None:
        option_status.set(f"Selected: {value}")

    def apply_option_values(values: list[str]) -> None:
        menu = option_menu["menu"]
        menu.delete(0, "end")
        for choice in values:
            menu.add_command(
                label=choice,
                command=tk._setit(option_var, choice, on_option_change),
            )
        if values:
            option_var.set(values[0])
            on_option_change(values[0])
        else:
            option_var.set("")
            on_option_change("")

    option_sets = [option_values_primary, option_values_secondary]
    option_index = 0

    def swap_options() -> None:
        nonlocal option_index
        option_index = 1 - option_index
        apply_option_values(option_sets[option_index])

    apply_option_values(option_sets[option_index])

    Button(
        combo_frame,
        text="Swap options",
        command=swap_options,
        **_maybe_name("dynamic-optionmenu-swap"),
    ).pack(fill="x", padx=8, pady=(0, 6))
    Label(
        combo_frame,
        textvariable=option_status,
        **_maybe_name("dynamic-optionmenu-status"),
    ).pack(fill="x", padx=8, pady=(0, 8))

    # Menubutton
    menu_frame = LabelFrame(content, text="Menubutton")
    menu_frame.grid(row=2, column=1, padx=10, pady=10, sticky="nsew")
    menu = Menu(menu_frame) if USE_TKINTER else Menu()
    menu.add_command(label="Action 1")
    menu.add_command(label="Action 2")
    menu.add_separator()
    menu.add_command(label="Action 3")
    Menubutton(menu_frame, text="Open menu", menu=menu).pack(padx=8, pady=10)

    # Labels
    label_frame = LabelFrame(content, text="Label")
    label_frame.grid(row=3, column=1, padx=10, pady=10, sticky="nsew")
    Label(label_frame, text="Status: Ready").pack(padx=8, pady=10)

    # Buttons
    button_frame = LabelFrame(content, text="Button")
    button_frame.grid(row=0, column=2, padx=10, pady=10, sticky="nsew")
    Button(button_frame, text="Primary").pack(fill="x", padx=8, pady=(8, 6))
    disabled = Button(button_frame, text="Disabled")
    disabled.pack(fill="x", padx=8, pady=(0, 8))
    if USE_TKINTER:
        disabled.state(["disabled"])  # type: ignore[attr-defined]
    else:
        disabled.configure(disabled=True)

    # Scale + Progressbar
    scale_frame = LabelFrame(content, text="Scale / Progressbar")
    scale_frame.grid(row=1, column=2, padx=10, pady=10, sticky="nsew")
    progress_var = DoubleVar(value=40.0)
    Scale(scale_frame, from_=0, to=100, variable=progress_var).pack(
        fill="x", padx=8, pady=(8, 6)
    )
    Progressbar(scale_frame, variable=progress_var, maximum=100).pack(
        fill="x", padx=8, pady=(0, 8)
    )

    # Treeview + Sizegrip
    tree_frame = LabelFrame(content, text="Treeview")
    tree_frame.grid(row=2, column=2, rowspan=2, padx=10, pady=10, sticky="nsew")
    tree_frame.rowconfigure(0, weight=1)
    tree_frame.columnconfigure(0, weight=1)

    tree = Treeview(tree_frame, columns=("A", "B"))
    tree.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
    tree.heading("#0", text="Item")
    tree.heading("A", text="Value A")
    tree.heading("B", text="Value B")
    tree.column("#0", width=120)
    tree.column("A", width=100)
    tree.column("B", width=100)
    tree.insert("", "end", text="Row 1", values=("One", "Alpha"))
    tree.insert("", "end", text="Row 2", values=("Two", "Beta"))
    tree.insert("", "end", text="Row 3", values=("Three", "Gamma"))

    Sizegrip(tree_frame).grid(row=1, column=0, sticky="se", padx=8, pady=(0, 8))

    event_frame = LabelFrame(root, text="Universal event monitor")
    event_frame.grid(row=2, column=0, sticky="nsew", pady=(12, 0))
    event_frame.columnconfigure(1, weight=1, minsize=LOG_FRAME_WIDTH)

    targets_frame = Frame(event_frame)
    targets_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 12), pady=8)

    Label(targets_frame, text="Interact with each target").pack(padx=8, pady=(0, 6))

    target_frame = Frame(
        targets_frame,
        width=280,
        height=90,
        padding=8,
        relief="ridge",
        borderwidth=1,
        **_maybe_name("event-target"),
    )
    target_frame.pack(fill="x", padx=4, pady=(0, 8))
    Label(target_frame, text="Frame target").pack(padx=8, pady=6)

    label_target = Label(
        targets_frame,
        text="Label target",
        **_maybe_name("event-target-label"),
    )
    label_target.pack(fill="x", padx=4, pady=(0, 6))

    button_target = Button(
        targets_frame,
        text="Button target",
        **_maybe_name("event-target-button"),
    )
    button_target.pack(fill="x", padx=4, pady=(0, 6))

    Label(targets_frame, text="Entry target (press Enter)").pack(padx=4, pady=(0, 6))
    event_entry_var = StringVar(value="")
    event_entry = Entry(
        targets_frame,
        textvariable=event_entry_var,
        **_maybe_name("event-entry"),
    )
    event_entry.pack(fill="x", padx=4, pady=(0, 6))

    context_status = StringVar(value="Context menu: none")

    def set_context_status(label: str) -> None:
        context_status.set(f"Context menu: {label}")

    context_menu = Menu(targets_frame, tearoff=False)
    context_menu.add_command(
        label="Open details",
        command=lambda: set_context_status("Open details"),
    )
    context_menu.add_command(
        label="Pin selection",
        command=lambda: set_context_status("Pin selection"),
    )
    context_menu.add_separator()
    context_menu.add_command(
        label="Reset focus",
        command=lambda: set_context_status("Reset focus"),
    )

    def show_context_menu(event: object) -> None:
        x_root, y_root = _resolve_context_coords(event)
        try:
            context_menu.tk_popup(x_root, y_root)
        finally:
            context_menu.grab_release()

    Label(
        targets_frame,
        textvariable=context_status,
        justify="left",
        **_maybe_name("context-menu-status"),
    ).pack(fill="x", padx=4, pady=(0, 6))

    custom_event_count = 0
    custom_event_status = StringVar(value="Custom events will appear here.")

    def trigger_custom_event() -> None:
        nonlocal custom_event_count
        custom_event_count += 1
        target_frame.event_generate(
            CUSTOM_EVENT,
            data=f"Ping {custom_event_count}",
        )

    Label(targets_frame, text=f"Custom event ({CUSTOM_EVENT})").pack(
        padx=4,
        pady=(0, 6),
    )
    Button(
        targets_frame,
        text="Fire custom event",
        command=trigger_custom_event,
    ).pack(fill="x", padx=4, pady=(0, 6))
    Label(
        targets_frame,
        textvariable=custom_event_status,
        justify="left",
        **_maybe_name("event-custom-status"),
    ).pack(fill="x", padx=4, pady=(0, 6))

    log_frame = Frame(event_frame, width=LOG_FRAME_WIDTH)
    log_frame.grid(row=0, column=1, sticky="nsew", pady=8)
    log_frame.grid_propagate(False)
    log_frame.columnconfigure(0, weight=1)
    Label(log_frame, text="Latest events (newest first)").grid(
        row=0, column=0, sticky="w", padx=4, pady=(0, 6)
    )

    event_history: list[str] = []
    event_lines = [StringVar(value="") for _ in range(MAX_EVENT_LINES)]
    last_motion: dict[str, float] = {}

    for index, line_var in enumerate(event_lines, start=1):
        Label(
            log_frame,
            textvariable=line_var,
            justify="left",
            **_maybe_name(f"event-log-line-{index - 1}"),
        ).grid(row=index, column=0, sticky="w", padx=4)

    event_lines[0].set("Interact with the targets to see events.")

    def push_event(source: str, event_name: str, event: object) -> None:
        if event_name == "<Motion>":
            now = time.monotonic()
            last_seen = last_motion.get(source, 0.0)
            if now - last_seen < MOTION_THROTTLE_SECONDS:
                return
            last_motion[source] = now
        line = _format_event_line(source, event_name, event)
        if event_name == CUSTOM_EVENT:
            custom_event_status.set(line)
        event_history.append(line)
        recent = list(reversed(event_history[-MAX_EVENT_LINES:]))
        for line_index, line_var in enumerate(event_lines):
            line_var.set(recent[line_index] if line_index < len(recent) else "")

    def bind_events(widget: object, source: str) -> None:
        for event_name in UNIVERSAL_EVENTS:
            widget.bind(event_name, partial(push_event, source, event_name))

    bind_events(target_frame, "Frame")
    bind_events(label_target, "Label")
    bind_events(button_target, "Button")
    bind_events(event_entry, "Entry")

    target_frame.bind("<Button-3>", show_context_menu, add="+")

    app.mainloop()


if __name__ == "__main__":
    main()
