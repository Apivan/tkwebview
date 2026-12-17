"""Widget events lab: pick a widget, interact with it, and watch events log."""

from __future__ import annotations

from argparse import ArgumentParser, BooleanOptionalAction
from datetime import datetime
from typing import Any, Callable

from matplotlib.figure import Figure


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

    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

    Button = tk.Button
    Canvas = tk.Canvas
    Checkbutton = tk.Checkbutton
    Combobox = ttk.Combobox
    DoubleVar = tk.DoubleVar
    Entry = tk.Entry
    Frame = tk.Frame
    Label = tk.Label
    LabelFrame = tk.LabelFrame
    Listbox = tk.Listbox
    Menu = tk.Menu
    Menubutton = tk.Menubutton
    Notebook = ttk.Notebook
    OptionMenu = tk.OptionMenu
    PanedWindow = ttk.PanedWindow
    Progressbar = ttk.Progressbar
    Radiobutton = tk.Radiobutton
    Scale = tk.Scale
    Scrollbar = tk.Scrollbar
    Separator = ttk.Separator
    Sizegrip = ttk.Sizegrip
    Spinbox = tk.Spinbox
    StringVar = tk.StringVar
    Text = tk.Text
    Tk = tk.Tk
    Toplevel = tk.Toplevel
    Treeview = ttk.Treeview
else:
    import tkwebview as tk
    from tkwebview.matplotlib import FigureCanvasTkAgg

    Button = tk.Button
    Canvas = tk.Canvas
    Checkbutton = tk.Checkbutton
    Combobox = tk.Combobox
    DoubleVar = tk.DoubleVar
    Entry = tk.Entry
    Frame = tk.Frame
    Label = tk.Label
    LabelFrame = tk.LabelFrame
    Listbox = tk.Listbox
    Menu = tk.Menu
    Menubutton = tk.Menubutton
    Notebook = tk.Notebook
    OptionMenu = tk.OptionMenu
    PanedWindow = tk.PanedWindow
    Progressbar = tk.Progressbar
    Radiobutton = tk.Radiobutton
    Scale = tk.Scale
    Scrollbar = tk.Scrollbar
    Separator = tk.Separator
    Sizegrip = tk.Sizegrip
    Spinbox = tk.Spinbox
    StringVar = tk.StringVar
    Text = tk.Text
    Tk = tk.Tk
    Toplevel = tk.Toplevel
    Treeview = tk.Treeview


def _maybe_name(name: str) -> dict[str, str]:
    if USE_TKINTER:
        return {}
    return {"name": name}


class WidgetEventsLab:
    """Rebuild a selected widget on demand and log all of its events."""

    def __init__(self, app: Tk) -> None:
        self._app = app
        self._selector: Any = None
        self._test_area: Any = None
        self._log_text: Any = None
        self._current_widgets: list[Any] = []
        self._current_name = ""
        self._builders: dict[str, Callable[[Any], None]] = {
            "Button": self._build_button,
            "Canvas": self._build_canvas,
            "Checkbutton": self._build_checkbutton,
            "Combobox": self._build_combobox,
            "Entry": self._build_entry,
            "Frame": self._build_frame,
            "Label": self._build_label,
            "LabelFrame": self._build_labelframe,
            "Listbox": self._build_listbox,
            "Matplotlib": self._build_matplotlib,
            "Menubutton": self._build_menubutton,
            "Notebook": self._build_notebook,
            "OptionMenu": self._build_optionmenu,
            "PanedWindow": self._build_panedwindow,
            "Progressbar": self._build_progressbar,
            "Radiobutton": self._build_radiobutton,
            "Scale": self._build_scale,
            "Scrollbar": self._build_scrollbar,
            "Separator": self._build_separator,
            "Sizegrip": self._build_sizegrip,
            "Spinbox": self._build_spinbox,
            "Text": self._build_text,
            "Toplevel": self._build_toplevel,
            "Treeview": self._build_treeview,
        }
        names = sorted(self._builders)
        self._layout(names)
        self._selector.current(0)
        self._show_widget(names[0])

    def _layout(self, names: list[str]) -> None:
        app = self._app
        app.title("Widget events lab")
        app.geometry("880x700")
        app.columnconfigure(0, weight=1)
        app.rowconfigure(1, weight=1)

        bar = Frame(app)
        bar.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 8))
        bar.columnconfigure(1, weight=1)
        Label(bar, text="Widget:").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self._selector = Combobox(
            bar,
            values=names,
            state="readonly",
            width=22,
            **_maybe_name("widget-select"),
        )
        self._selector.grid(row=0, column=1, sticky="w")
        self._selector.bind("<<ComboboxSelected>>", self._on_widget_selected)
        Button(bar, text="Clear log", command=self._clear_log).grid(
            row=0, column=2, sticky="e", padx=(8, 0)
        )

        self._test_area = Frame(app, **_maybe_name("test-area"))
        self._test_area.grid(row=1, column=0, sticky="nsew", padx=12, pady=8)
        self._test_area.columnconfigure(0, weight=1)
        self._test_area.rowconfigure(0, weight=1)

        Label(app, text="Event log").grid(row=2, column=0, sticky="w", padx=12)
        self._log_text = Text(
            app,
            height=14,
            state="disabled",
            **_maybe_name("event-log"),
        )
        self._log_text.grid(row=3, column=0, sticky="ew", padx=12, pady=(4, 12))

    def _log(self, message: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        self._log_text.configure(state="normal")
        # Insert newest-first: tkwebview's Text.see is a no-op, so keeping the
        # latest event at the top guarantees it is always visible.
        self._log_text.insert("1.0", f"[{stamp}] {message}\n")
        self._log_text.configure(state="disabled")

    def _clear_log(self) -> None:
        self._log_text.configure(state="normal")
        self._log_text.delete("1.0", tk.END)
        self._log_text.configure(state="disabled")
        self._log("Log cleared")

    def _on_widget_selected(self, event: object) -> None:
        _ = event
        self._show_widget(str(self._selector.get()))

    def _track(self, widget: Any) -> None:
        self._current_widgets.append(widget)

    def _teardown_current(self) -> None:
        if not self._current_widgets:
            return
        for widget in reversed(self._current_widgets):
            widget.destroy()
        self._log(f"Removed {self._current_name}")
        self._current_widgets = []

    def _show_widget(self, widget_name: str) -> None:
        builder = self._builders.get(widget_name)
        if builder is None:
            self._log(f"No builder registered for {widget_name}")
            return
        self._teardown_current()
        self._current_name = widget_name
        holder = Frame(self._test_area)
        holder.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        self._current_widgets = [holder]
        builder(holder)
        self._log(f"Created {widget_name}")

    def _on_listbox_select(self, listbox: Any) -> None:
        selection = [listbox.get(index) for index in listbox.curselection()]
        self._log(f"Listbox selected -> {selection}")

    def _build_button(self, holder: Any) -> None:
        button = Button(
            holder,
            text="Click me",
            command=lambda: self._log("Button command fired"),
            **_maybe_name("lab-subject"),
        )
        button.pack(padx=12, pady=12)
        button.bind("<Button-1>", lambda event: self._log("Button <Button-1>"))
        button.bind(
            "<Double-Button-1>", lambda event: self._log("Button <Double-Button-1>")
        )
        button.bind("<Button-3>", lambda event: self._log("Button <Button-3>"))

    def _build_canvas(self, holder: Any) -> None:
        canvas = Canvas(
            holder,
            width=320,
            height=140,
            background="#f8fafc",
            highlightthickness=1,
            **_maybe_name("lab-subject"),
        )
        canvas.pack(padx=12, pady=12)
        canvas.create_rectangle(10, 10, 150, 90, fill="#4f8ef7", tags=("shape",))
        canvas.create_oval(170, 10, 310, 90, fill="#f76e4f", tags=("shape",))
        canvas.create_text(160, 115, text="Click anywhere on the canvas")
        canvas.bind("<Button-1>", lambda event: self._log("Canvas <Button-1>"))
        canvas.bind("<Double-Button-1>", lambda event: self._log("Canvas <Double-1>"))

    def _build_checkbutton(self, holder: Any) -> None:
        enabled = tk.BooleanVar(value=False)
        Checkbutton(
            holder,
            text="Enable feature",
            variable=enabled,
            command=lambda: self._log(f"Checkbutton toggled -> {enabled.get()}"),
            **_maybe_name("lab-subject"),
        ).pack(padx=12, pady=12)

    def _build_combobox(self, holder: Any) -> None:
        combo = Combobox(
            holder,
            values=["Alpha", "Beta", "Gamma"],
            state="readonly",
            width=18,
            **_maybe_name("lab-subject"),
        )
        combo.pack(padx=12, pady=12)
        combo.bind(
            "<<ComboboxSelected>>",
            lambda event: self._log(f"Combobox selected -> {combo.get()}"),
        )

    def _build_entry(self, holder: Any) -> None:
        entry = Entry(holder, **_maybe_name("lab-subject"))
        entry.pack(padx=12, pady=12)
        entry.bind("<Key>", lambda event: self._log("Entry <Key>"))
        entry.bind(
            "<Return>",
            lambda event: self._log(f"Entry <Return> -> {entry.get()}"),
        )

    def _build_frame(self, holder: Any) -> None:
        frame = Frame(
            holder,
            width=340,
            height=120,
            background="#eef4ff",
            **_maybe_name("lab-subject"),
        )
        frame.pack(padx=12, pady=12, fill="x")
        Label(frame, text="Hover, click, and double-click this panel").pack(
            padx=16,
            pady=32,
        )
        frame.bind("<Enter>", lambda event: self._log("Frame <Enter>"))
        frame.bind("<Leave>", lambda event: self._log("Frame <Leave>"))
        frame.bind("<Button-1>", lambda event: self._log("Frame <Button-1>"))
        frame.bind(
            "<Double-Button-1>", lambda event: self._log("Frame <Double-Button-1>")
        )

    def _build_label(self, holder: Any) -> None:
        label = Label(
            holder,
            text="Click this label",
            font=("Arial", 13),
            **_maybe_name("lab-subject"),
        )
        label.pack(padx=12, pady=12)
        label.bind("<Button-1>", lambda event: self._log("Label <Button-1>"))
        label.bind(
            "<Double-Button-1>", lambda event: self._log("Label <Double-Button-1>")
        )

    def _build_labelframe(self, holder: Any) -> None:
        group = LabelFrame(holder, text="Actions group", **_maybe_name("lab-subject"))
        group.pack(padx=12, pady=12, fill="x")
        Button(
            group,
            text="Inside group",
            command=lambda: self._log("LabelFrame inner button fired"),
        ).pack(padx=12, pady=12)

    def _build_listbox(self, holder: Any) -> None:
        listbox = Listbox(holder, height=5, **_maybe_name("lab-subject"))
        listbox.pack(padx=12, pady=12)
        for color in ("Red", "Green", "Blue", "Yellow", "Purple"):
            listbox.insert(tk.END, color)
        listbox.bind(
            "<<ListboxSelect>>",
            lambda event: self._on_listbox_select(listbox),
        )

    def _build_matplotlib(self, holder: Any) -> None:
        figure = Figure(figsize=(4.6, 2.6), dpi=100)
        axes = figure.add_subplot(111)
        axes.plot([0, 1, 2, 3, 4], [1, 3, 2, 4, 2.5], marker="o")
        axes.set_title("Matplotlib interactions")
        canvas = FigureCanvasTkAgg(figure, master=holder)
        canvas.draw()
        widget = canvas.get_tk_widget()
        widget.pack(padx=12, pady=12, fill="both", expand=True)
        self._track(widget)
        widget.bind("<Button-1>", lambda event: self._log("Matplotlib <Button-1>"))

        def redraw() -> None:
            canvas.draw_idle()
            self._log("Matplotlib redraw")

        Button(holder, text="Redraw", command=redraw).pack(padx=12, pady=4)

    def _build_menubutton(self, holder: Any) -> None:
        menu = Menu()
        for label in ("New file", "Open file", "Save file"):
            menu.add_command(
                label=label,
                command=lambda choice=label: self._log(f"Menu item chosen -> {choice}"),
            )
        Menubutton(
            holder,
            text="Actions",
            menu=menu,
            **_maybe_name("lab-subject"),
        ).pack(padx=12, pady=12)

    def _build_notebook(self, holder: Any) -> None:
        notebook = Notebook(holder, **_maybe_name("lab-subject"))
        notebook.pack(padx=12, pady=12, fill="both", expand=True)
        first = Frame(notebook)
        Label(first, text="Content of tab one").pack(padx=20, pady=20)
        second = Frame(notebook)
        Label(second, text="Content of tab two").pack(padx=20, pady=20)
        notebook.add(first, text="One")
        notebook.add(second, text="Two")
        notebook.bind(
            "<<NotebookTabChanged>>",
            lambda event: self._log("Notebook tab changed"),
        )

    def _build_optionmenu(self, holder: Any) -> None:
        choice = tk.StringVar(value="Red")
        OptionMenu(
            holder,
            choice,
            "Red",
            "Green",
            "Blue",
            command=lambda value: self._log(f"OptionMenu chosen -> {value}"),
            **_maybe_name("lab-subject"),
        ).pack(padx=12, pady=12)

    def _build_panedwindow(self, holder: Any) -> None:
        paned = PanedWindow(holder, orient="horizontal", **_maybe_name("lab-subject"))
        paned.pack(padx=12, pady=12, fill="both", expand=True)
        left = Frame(paned)
        Label(left, text="Left pane").pack(padx=16, pady=24)
        right = Frame(paned)
        Label(right, text="Right pane").pack(padx=16, pady=24)
        paned.add(left, weight=1)
        paned.add(right, weight=1)
        paned.bind("<Button-1>", lambda event: self._log("PanedWindow <Button-1>"))

    def _build_progressbar(self, holder: Any) -> None:
        level = tk.DoubleVar(value=25.0)
        Progressbar(
            holder,
            maximum=100.0,
            variable=level,
            **_maybe_name("lab-subject"),
        ).pack(padx=12, pady=12, fill="x")

        def advance() -> None:
            level.set(min(level.get() + 25.0, 100.0))
            self._log(f"Progressbar value -> {level.get():.0f}")

        Button(holder, text="Advance", command=advance).pack(padx=12, pady=4)

    def _build_radiobutton(self, holder: Any) -> None:
        choice = tk.StringVar(value="Red")
        for color in ("Red", "Green", "Blue"):
            Radiobutton(
                holder,
                text=color,
                value=color,
                variable=choice,
                command=lambda picked=color: self._log(
                    f"Radiobutton chosen -> {picked}"
                ),
                **_maybe_name(f"lab-radio-{color.lower()}"),
            ).pack(anchor="w", padx=12, pady=2)

    def _build_scale(self, holder: Any) -> None:
        Scale(
            holder,
            from_=0,
            to=100,
            orient="horizontal",
            command=lambda value: self._log(f"Scale value -> {value}"),
            **_maybe_name("lab-subject"),
        ).pack(padx=12, pady=12, fill="x")

    def _build_scrollbar(self, holder: Any) -> None:
        listbox = Listbox(holder, height=3, **_maybe_name("lab-subject"))
        listbox.pack(padx=12, pady=12, side="left")
        for index in range(1, 9):
            listbox.insert(tk.END, f"Item {index}")
        scrollbar = Scrollbar(holder, orient="vertical", command=listbox.yview)
        scrollbar.pack(side="left", fill="y")

        def sync(first: float, last: float) -> None:
            scrollbar.set(first, last)
            self._log(f"Scrollbar sync -> ({first:.2f}, {last:.2f})")

        listbox.configure(yscrollcommand=sync)
        listbox.bind(
            "<<ListboxSelect>>",
            lambda event: self._on_listbox_select(listbox),
        )

        def scroll_down() -> None:
            listbox.yview_scroll(2, "units")

        Button(holder, text="Scroll down", command=scroll_down).pack(
            side="top",
            padx=12,
            pady=4,
        )

    def _build_separator(self, holder: Any) -> None:
        separator = Separator(
            holder,
            orient="horizontal",
            **_maybe_name("lab-subject"),
        )
        separator.pack(padx=12, pady=24, fill="x")
        separator.bind("<Button-1>", lambda event: self._log("Separator <Button-1>"))
        separator.bind("<Enter>", lambda event: self._log("Separator <Enter>"))
        separator.bind("<Leave>", lambda event: self._log("Separator <Leave>"))

    def _build_sizegrip(self, holder: Any) -> None:
        grip = Sizegrip(holder, **_maybe_name("lab-subject"))
        grip.pack(padx=12, pady=12, anchor="se")
        grip.bind("<Button-1>", lambda event: self._log("Sizegrip <Button-1>"))
        grip.bind(
            "<ButtonRelease-1>", lambda event: self._log("Sizegrip <ButtonRelease-1>")
        )

    def _build_spinbox(self, holder: Any) -> None:
        value = tk.StringVar(value="10")
        spin = Spinbox(
            holder,
            from_=0,
            to=100,
            increment=5,
            textvariable=value,
            width=10,
            **_maybe_name("lab-subject"),
        )
        spin.pack(padx=12, pady=12)
        value.trace_add(
            "write",
            lambda *args: self._log(f"Spinbox value -> {value.get()}"),
        )
        spin.bind("<Return>", lambda event: self._log("Spinbox <Return>"))

    def _build_text(self, holder: Any) -> None:
        text = Text(holder, width=36, height=5, **_maybe_name("lab-subject"))
        text.pack(padx=12, pady=12)
        text.insert(tk.END, "Type here\n")
        text.bind("<Key>", lambda event: self._log("Text <Key>"))
        text.bind("<Button-1>", lambda event: self._log("Text <Button-1>"))

    def _build_toplevel(self, holder: Any) -> None:
        def open_window() -> None:
            window = Toplevel(self._app, **_maybe_name("lab-window"))
            window.title("Lab window")
            window.geometry("300x160")
            self._track(window)
            Label(window, text="Window is open").pack(padx=16, pady=16)
            Button(
                window,
                text="Close window",
                command=lambda: self._close_window(window),
            ).pack(padx=16, pady=8)
            self._log("Toplevel opened")

        Button(
            holder,
            text="Open window",
            command=open_window,
            **_maybe_name("lab-subject"),
        ).pack(padx=12, pady=12)

    def _close_window(self, window: Any) -> None:
        if window in self._current_widgets:
            self._current_widgets.remove(window)
        window.destroy()
        self._log("Toplevel closed")

    def _build_treeview(self, holder: Any) -> None:
        tree = Treeview(holder, columns=("name", "size"), **_maybe_name("lab-subject"))
        tree.pack(padx=12, pady=12, fill="both", expand=True)
        tree.heading("#0", text="Ticket")
        tree.heading("name", text="Name")
        tree.heading("size", text="Size")
        tree.column("#0", width=110)
        tree.column("name", width=150)
        tree.column("size", width=90)
        for item_id, name, size in (
            ("T-1001", "Report draft", "12 KB"),
            ("T-1002", "Budget sheet", "48 KB"),
            ("T-1003", "Slide deck", "96 KB"),
        ):
            tree.insert("", tk.END, iid=item_id, text=item_id, values=(name, size))
        tree.bind(
            "<<TreeviewSelect>>",
            lambda event: self._log(f"Treeview selected -> {tree.selection()}"),
        )
        tree.bind("<Double-1>", lambda event: self._log("Treeview <Double-1>"))


def main() -> None:
    app = Tk()
    app.title("Widget events lab")
    WidgetEventsLab(app)
    app.mainloop()


if __name__ == "__main__":
    main()
