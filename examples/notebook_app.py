"""Notebook demo with dynamic tabs."""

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
    from tkinter import ttk

    Button = ttk.Button
    Checkbutton = ttk.Checkbutton
    Frame = ttk.Frame
    Label = ttk.Label
    Notebook = ttk.Notebook
    Progressbar = ttk.Progressbar
    Scale = ttk.Scale
    BooleanVar = tk.BooleanVar
    DoubleVar = tk.DoubleVar
    Tk = tk.Tk
else:
    import tkwebview as tk

    Button = tk.Button
    Checkbutton = tk.Checkbutton
    Frame = tk.Frame
    Label = tk.Label
    Notebook = tk.Notebook
    Progressbar = tk.Progressbar
    Scale = tk.Scale
    BooleanVar = tk.BooleanVar
    DoubleVar = tk.DoubleVar
    Tk = tk.Tk


class NotebookApp:
    def __init__(self) -> None:
        self.app = Tk()
        self.app.title("Notebook example")
        self.app.geometry("800x600")

        self.root = Frame(self.app)
        self.root.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
        self.app.rowconfigure(0, weight=1)
        self.app.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)

        self.notebook = Notebook(self.root)
        self.notebook.grid(row=0, column=0, sticky="nsew")

        self.add_button = Button(self.root, text="Add Tab", command=self.add_tab)
        self.add_button.grid(row=1, column=0, pady=(12, 0))

        self.status_label = Label(self.root, text="")
        self.status_label.grid(row=2, column=0, sticky="w", pady=(8, 0))

        self.tab_count = 0
        self._create_default_tabs()
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_change)
        self._update_status()

    def _add_scale_and_progressbar(
        self,
        tab: Frame,
        *,
        label_prefix: str,
        value: float,
    ) -> DoubleVar:
        value_var = DoubleVar(value=value)
        value_label = Label(tab, text="")

        def update_label(*_: object) -> None:
            value_label.configure(
                text=(
                    f"{label_prefix} Scale: {value_var.get():.0f} | "
                    f"Progress: {value_var.get():.0f}"
                ),
            )

        value_var.trace_add("write", update_label)

        Scale(
            tab,
            from_=0,
            to=100,
            variable=value_var,
        ).pack(fill="x", pady=(12, 4))
        Progressbar(tab, variable=value_var, maximum=100).pack(
            fill="x",
            pady=(0, 4),
        )
        value_label.pack(anchor="w", pady=(0, 8))
        update_label()
        return value_var

    def _create_default_tabs(self) -> None:
        button_tab = Frame(self.notebook, padding=12)
        Button(button_tab, text="Primary Action").pack(pady=8)
        self._add_scale_and_progressbar(
            button_tab,
            label_prefix="Tab 1",
            value=35.0,
        )
        self.notebook.add(button_tab, text="Button")
        self.tab_count += 1

        check_tab = Frame(self.notebook, padding=12)
        for label in ("Email alerts", "Weekly summary", "Product updates"):
            Checkbutton(check_tab, text=label, variable=BooleanVar(value=False)).pack(
                anchor="w",
                pady=4,
            )
        self._add_scale_and_progressbar(
            check_tab,
            label_prefix="Tab 2",
            value=72.0,
        )
        self.notebook.add(check_tab, text="Checkboxes")
        self.tab_count += 1

    def add_tab(self) -> None:
        self.tab_count += 1
        new_tab = Frame(self.notebook, padding=12)
        Button(new_tab, text="New tab action").pack(pady=8)
        self.notebook.add(new_tab, text=f"Added Tab {self.tab_count}")
        self._update_status()

    def _on_tab_change(self, _: dict[str, object]) -> None:
        self._update_status()

    def _update_status(self) -> None:
        tab_ids = self.notebook.tabs()
        active_id = self.notebook.select()
        active_index = self.notebook.index(active_id) if active_id else -1
        active_text = ""
        if active_id:
            label = self.notebook.tab(active_id, "text")
            if label is not None:
                active_text = str(label)
        status_text = (
            f"Notebook tabs: {len(tab_ids)} | Active: {active_index} ({active_text})"
        )
        self.status_label.configure(text=status_text)


def main() -> None:
    app = NotebookApp()
    app.app.mainloop()


if __name__ == "__main__":
    main()
