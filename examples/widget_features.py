"""Widget compatibility demo for timing, binding, grid, and focus helpers."""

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
Entry = tk.Entry
Frame = tk.Frame
Label = tk.Label
LabelFrame = tk.LabelFrame
StringVar = tk.StringVar
Text = tk.Text
Tk = tk.Tk


def _maybe_name(name: str) -> dict[str, str]:
    if USE_TKINTER:
        return {}
    return {"name": name}


def main() -> None:
    app = Tk()
    app.title("Widget feature checks")
    app.geometry("780x520")

    root = Frame(app)
    root.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
    app.rowconfigure(0, weight=1)
    app.columnconfigure(0, weight=1)
    root.columnconfigure(0, weight=1)

    after_frame = LabelFrame(root, text="after/after_cancel")
    after_frame.grid(row=0, column=0, sticky="ew", pady=(0, 12))
    after_frame.columnconfigure(0, weight=1)

    after_status = StringVar(value="after pending")
    after_label = Label(
        after_frame,
        textvariable=after_status,
        **_maybe_name("after-status"),
    )
    after_label.grid(row=0, column=0, sticky="w", padx=8, pady=(6, 2))

    cancel_status = StringVar(value="cancel pending")
    cancel_label = Label(
        after_frame,
        textvariable=cancel_status,
        **_maybe_name("after-cancel-status"),
    )
    cancel_label.grid(row=1, column=0, sticky="w", padx=8, pady=(2, 6))

    after_label.after(200, lambda: after_status.set("after fired"))
    cancel_token = cancel_label.after(200, lambda: cancel_status.set("cancel fired"))
    cancel_label.after_cancel(cancel_token)
    cancel_status.set("cancelled")

    bind_frame = LabelFrame(root, text="bind add/unbind")
    bind_frame.grid(row=1, column=0, sticky="ew", pady=(0, 12))
    bind_frame.columnconfigure(1, weight=1)

    bind_button = Button(
        bind_frame,
        text="Click to increment",
        **_maybe_name("bind-button"),
    )
    bind_button.grid(row=0, column=0, sticky="w", padx=8, pady=6)

    bind_status = StringVar(value="primary=0 extra=0")
    bind_label = Label(
        bind_frame,
        textvariable=bind_status,
        **_maybe_name("bind-status"),
    )
    bind_label.grid(row=0, column=1, sticky="w", padx=8, pady=6)

    counts = {"primary": 0, "extra": 0}
    extra_token: str | None = None

    def update_counts() -> None:
        bind_status.set(f"primary={counts['primary']} extra={counts['extra']}")

    def on_primary(_: object) -> None:
        counts["primary"] += 1
        update_counts()

    def on_extra(_: object) -> None:
        counts["extra"] += 1
        update_counts()
        if counts["extra"] == 1 and extra_token is not None:
            bind_button.unbind("<Button-1>", extra_token)

    bind_button.bind("<Button-1>", on_primary)
    extra_token = bind_button.bind("<Button-1>", on_extra, add="+")

    grid_frame = LabelFrame(root, text="grid_configure/remove/info")
    grid_frame.grid(row=2, column=0, sticky="ew", pady=(0, 12))
    grid_frame.columnconfigure(0, weight=1)
    grid_frame.columnconfigure(1, weight=1)

    grid_target = Label(
        grid_frame,
        text="Grid target",
        relief="ridge",
        borderwidth=1,
        **_maybe_name("grid-target"),
    )
    grid_target.grid(row=0, column=0, sticky="w", padx=6, pady=6)

    grid_info = StringVar(value="")
    grid_info_label = Label(
        grid_frame,
        textvariable=grid_info,
        **_maybe_name("grid-info"),
    )
    grid_info_label.grid(row=1, column=0, columnspan=2, sticky="w", padx=6)

    def update_grid_info(prefix: str) -> None:
        info = grid_target.grid_info()
        grid_info.set(
            f"{prefix}: row={info.get('row')} column={info.get('column')} "
            f"sticky={info.get('sticky')}"
        )

    def apply_grid_update() -> None:
        grid_target.grid_configure(row=1, column=1, sticky="nsew")
        update_grid_info("updated")

    def remove_grid() -> None:
        grid_target.grid_remove()
        update_grid_info("removed")

    update_grid_info("initial")
    grid_target.after(150, apply_grid_update)
    grid_target.after(300, remove_grid)

    winfo_frame = LabelFrame(root, text="winfo helpers")
    winfo_frame.grid(row=3, column=0, sticky="ew", pady=(0, 12))
    winfo_frame.columnconfigure(0, weight=1)

    winfo_target = Frame(
        winfo_frame,
        width=240,
        height=60,
        relief="sunken",
        borderwidth=1,
        **_maybe_name("winfo-target"),
    )
    winfo_target.grid(row=0, column=0, sticky="w", padx=6, pady=(6, 2))
    winfo_target.grid_propagate(False)

    winfo_status = StringVar(value="winfo pending")
    winfo_label = Label(
        winfo_frame,
        textvariable=winfo_status,
        **_maybe_name("winfo-status"),
    )
    winfo_label.grid(row=1, column=0, sticky="w", padx=6, pady=(2, 6))

    def update_winfo() -> None:
        winfo_status.set(
            f"winfo width={winfo_target.winfo_width()} "
            f"height={winfo_target.winfo_height()} "
            f"x={winfo_target.winfo_x()} y={winfo_target.winfo_y()}"
        )

    winfo_target.after(220, update_winfo)

    focus_frame = LabelFrame(root, text="focus_set")
    focus_frame.grid(row=4, column=0, sticky="ew", pady=(0, 12))
    focus_frame.columnconfigure(1, weight=1)

    focus_entry_var = StringVar(value="ready")
    focus_entry = Entry(
        focus_frame,
        textvariable=focus_entry_var,
        **_maybe_name("focus-entry"),
    )
    focus_entry.grid(row=0, column=0, sticky="w", padx=6, pady=6)

    focus_status = StringVar(value="focus pending")
    focus_label = Label(
        focus_frame,
        textvariable=focus_status,
        **_maybe_name("focus-status"),
    )
    focus_label.grid(row=0, column=1, sticky="w", padx=6, pady=6)

    def handle_focus(_: object) -> None:
        focus_status.set("focus in")

    focus_entry.bind("<FocusIn>", handle_focus)
    focus_entry.after(150, focus_entry.focus_set)

    text_frame = LabelFrame(root, text="text widget")
    text_frame.grid(row=5, column=0, sticky="ew")
    text_frame.columnconfigure(0, weight=1)

    text_widget = Text(
        text_frame,
        width=36,
        height=4,
        wrap="word",
        **_maybe_name("text-widget"),
    )
    text_widget.grid(row=0, column=0, sticky="ew", padx=6, pady=6)
    text_widget.insert("1.0", "First line\nSecond line")
    text_widget.insert("end", "\nThird line")
    text_widget.configure(state="disabled")

    app.mainloop()


if __name__ == "__main__":
    main()
