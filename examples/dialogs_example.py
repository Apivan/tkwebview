"""Dialogs and Toplevel demo."""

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
    from tkinter import colorchooser, filedialog, messagebox
else:
    import tkwebview as tk
    from tkwebview import colorchooser, filedialog, messagebox


Button = tk.Button
Frame = tk.Frame
Label = tk.Label
StringVar = tk.StringVar
Tk = tk.Tk
Toplevel = tk.Toplevel


def main() -> None:
    app = Tk()
    app.title("TkWebview Dialogs")
    app.geometry("860x560")

    root = Frame(app)
    root.pack(padx=24, pady=24)

    status = StringVar(value="Ready")
    Label(root, textvariable=status, name="status-label").pack(pady=(0, 12))

    def open_dialog() -> None:
        dialog = Toplevel(app, name="demo-toplevel")
        dialog.title("Details")
        dialog.geometry("360x200")
        dialog.transient(app)
        dialog.grab_set()
        dialog.resizable(False, False)
        Label(dialog, text="This is a modal dialog", name="dialog-label").pack(pady=12)
        Button(dialog, text="Close", command=dialog.destroy, name="dialog-close").pack()
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)

    def open_complex_dialog() -> None:
        dialog = Toplevel(app, name="complex-dialog")
        dialog.title("Complex Dialog")
        default_size = "760x520"
        large_size = "1120x760"
        dialog.geometry(default_size)
        dialog.minsize(720, 520)
        dialog.transient(app)
        dialog.grab_set()
        dialog.resizable(True, True)

        container = Frame(dialog, name="complex-root")
        container.pack(fill="both", expand=True, padx=12, pady=12)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=1)
        container.rowconfigure(1, weight=1)

        Label(
            container,
            text="Complex dialog layout stress test",
            name="complex-header",
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        left = tk.LabelFrame(container, text="Details", name="complex-details")
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        left.columnconfigure(1, weight=1)

        right = Frame(container, name="complex-right")
        right.grid(row=1, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        name_var = StringVar(value="Quarterly sync")
        owner_var = StringVar(value="Ops team")
        tag_var = StringVar(value="Q1")
        path_var = StringVar(value="data/input.csv")
        category_var = StringVar(value="Operations")
        batch_var = tk.IntVar(value=24)
        priority_var = tk.DoubleVar(value=65.0)
        mode_var = StringVar(value="auto")
        flag_enabled = tk.BooleanVar(value=True)
        flag_notify = tk.BooleanVar(value=True)
        flag_archived = tk.BooleanVar(value=False)
        flag_audit = tk.BooleanVar(value=False)

        def choose_path() -> None:
            path = filedialog.askopenfilename(
                parent=dialog,
                title="Select a data file",
                filetypes=[("All files", "*.*")],
            )
            if path:
                path_var.set(path)
                status.set(f"Selected file: {path}")

        Label(left, text="Name").grid(row=0, column=0, sticky="w", padx=8, pady=(8, 4))
        tk.Entry(left, textvariable=name_var).grid(
            row=0,
            column=1,
            sticky="ew",
            padx=8,
            pady=(8, 4),
        )

        Label(left, text="Owner").grid(row=1, column=0, sticky="w", padx=8, pady=4)
        tk.Entry(left, textvariable=owner_var).grid(
            row=1,
            column=1,
            sticky="ew",
            padx=8,
            pady=4,
        )

        Label(left, text="Tag").grid(row=2, column=0, sticky="w", padx=8, pady=4)
        tk.Entry(left, textvariable=tag_var).grid(
            row=2,
            column=1,
            sticky="ew",
            padx=8,
            pady=4,
        )

        Label(left, text="Path").grid(row=3, column=0, sticky="w", padx=8, pady=4)
        path_frame = Frame(left, name="complex-path")
        path_frame.grid(row=3, column=1, sticky="ew", padx=8, pady=4)
        path_frame.columnconfigure(0, weight=1)
        tk.Entry(path_frame, textvariable=path_var).grid(
            row=0,
            column=0,
            sticky="ew",
            padx=(0, 8),
        )
        Button(path_frame, text="Browse", command=choose_path).grid(row=0, column=1)

        Label(left, text="Category").grid(row=4, column=0, sticky="w", padx=8, pady=4)
        tk.OptionMenu(
            left,
            category_var,
            "Operations",
            "Finance",
            "Marketing",
            "People",
            "Support",
        ).grid(row=4, column=1, sticky="w", padx=8, pady=4)

        Label(left, text="Batch size").grid(row=5, column=0, sticky="w", padx=8, pady=4)
        tk.Spinbox(left, from_=1, to=200, textvariable=batch_var, width=8).grid(
            row=5,
            column=1,
            sticky="w",
            padx=8,
            pady=4,
        )

        Label(left, text="Priority").grid(row=6, column=0, sticky="w", padx=8, pady=4)
        tk.Scale(
            left,
            from_=0,
            to=100,
            orient="horizontal",
            variable=priority_var,
        ).grid(row=6, column=1, sticky="ew", padx=8, pady=4)

        flags_frame = tk.LabelFrame(left, text="Flags", name="complex-flags")
        flags_frame.grid(
            row=7,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=8,
            pady=(10, 4),
        )
        flags_frame.columnconfigure(0, weight=1)
        flags_frame.columnconfigure(1, weight=1)

        tk.Checkbutton(
            flags_frame,
            text="Enabled",
            variable=flag_enabled,
        ).grid(row=0, column=0, sticky="w", padx=6, pady=4)
        tk.Checkbutton(
            flags_frame,
            text="Notify",
            variable=flag_notify,
        ).grid(row=0, column=1, sticky="w", padx=6, pady=4)
        tk.Checkbutton(
            flags_frame,
            text="Archived",
            variable=flag_archived,
        ).grid(row=1, column=0, sticky="w", padx=6, pady=4)
        tk.Checkbutton(
            flags_frame,
            text="Audit",
            variable=flag_audit,
        ).grid(row=1, column=1, sticky="w", padx=6, pady=4)

        mode_frame = tk.LabelFrame(left, text="Mode", name="complex-mode")
        mode_frame.grid(
            row=8,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=8,
            pady=(6, 10),
        )
        mode_frame.columnconfigure(0, weight=1)
        mode_frame.columnconfigure(1, weight=1)
        mode_frame.columnconfigure(2, weight=1)

        tk.Radiobutton(
            mode_frame,
            text="Auto",
            variable=mode_var,
            value="auto",
        ).grid(row=0, column=0, sticky="w", padx=6, pady=4)
        tk.Radiobutton(
            mode_frame,
            text="Manual",
            variable=mode_var,
            value="manual",
        ).grid(row=0, column=1, sticky="w", padx=6, pady=4)
        tk.Radiobutton(
            mode_frame,
            text="Scheduled",
            variable=mode_var,
            value="scheduled",
        ).grid(row=0, column=2, sticky="w", padx=6, pady=4)

        items_frame = tk.LabelFrame(right, text="Queue", name="complex-items")
        items_frame.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
        items_frame.columnconfigure(0, weight=1)
        items_frame.rowconfigure(0, weight=1, minsize=200)

        items_list = tk.Listbox(items_frame, name="complex-list")
        items_list.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=8)
        items_scroll = tk.Scrollbar(items_frame, orient="vertical")
        items_scroll.grid(row=0, column=1, sticky="ns", padx=(0, 8), pady=8)
        items_list.configure(yscrollcommand=items_scroll.set)
        items_scroll.configure(command=items_list.yview)

        for index in range(1, 31):
            items_list.insert("end", f"Queue item {index:02d}")

        notes_frame = tk.LabelFrame(right, text="Notes", name="complex-notes")
        notes_frame.grid(row=1, column=0, sticky="nsew")
        notes_frame.columnconfigure(0, weight=1)
        notes_frame.rowconfigure(0, weight=1, minsize=160)

        notes_text = tk.Text(notes_frame, wrap="word", name="complex-text")
        notes_text.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        notes_text.insert(
            "end",
            "This dialog is intentionally dense to exercise grid resizing.\n"
            "Resize the window to see the list and notes expand.",
        )

        actions = Frame(container, name="complex-actions")
        actions.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        actions.columnconfigure(0, weight=1)

        def enlarge_dialog() -> None:
            dialog.geometry(large_size)
            dialog.update_idletasks()
            status.set("Complex dialog enlarged")

        def apply_changes() -> None:
            status.set(f"Applied {name_var.get()} ({category_var.get()})")

        Button(
            actions,
            text="Enlarge",
            command=enlarge_dialog,
            name="complex-enlarge",
        ).grid(row=0, column=1, padx=(0, 8))
        Button(actions, text="Apply", command=apply_changes, name="complex-apply").grid(
            row=0,
            column=2,
            padx=(0, 8),
        )
        Button(
            actions,
            text="Close",
            command=dialog.destroy,
            name="complex-close",
        ).grid(row=0, column=3)
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)

    def show_info() -> None:
        result = messagebox.showinfo("Info", "Dialogs are running", parent=app)
        status.set(f"Messagebox result: {result}")

    def pick_color() -> None:
        rgb, hex_value = colorchooser.askcolor(color="#2563eb", parent=app)
        if hex_value:
            status.set(f"Selected color: {hex_value}")
        else:
            status.set("Color selection cancelled")

    def pick_file() -> None:
        path = filedialog.askopenfilename(
            parent=app,
            title="Select a file",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        status.set(path or "No file selected")

    def save_file() -> None:
        path = filedialog.asksaveasfilename(
            parent=app,
            title="Save a file",
            defaultextension="txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        status.set(path or "No file saved")

    Button(root, text="Open Dialog", command=open_dialog, name="open-dialog").pack(
        pady=4
    )
    Button(
        root,
        text="Open Complex Dialog",
        command=open_complex_dialog,
        name="open-complex-dialog",
    ).pack(pady=4)
    Button(root, text="Show Info", command=show_info, name="show-info").pack(pady=4)
    Button(root, text="Pick Color", command=pick_color, name="pick-color").pack(pady=4)
    Button(root, text="Pick File", command=pick_file, name="pick-file").pack(pady=4)
    Button(root, text="Save File", command=save_file, name="save-file").pack(pady=4)

    app.mainloop()


if __name__ == "__main__":
    main()
