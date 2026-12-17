"""PanedWindow debug sample with minimal controls."""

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
else:
    import tkwebview as tk
    import tkwebview.ttk as ttk


class App(ttk.Frame):
    def __init__(self, parent: tk.Tk) -> None:
        super().__init__(parent, padding=12)
        self.columnconfigure(index=0, weight=1)
        self.rowconfigure(index=0, weight=1)

        self.progress_var: tk.DoubleVar = tk.DoubleVar(value=40.0)

        self.setup_widgets()

    def setup_widgets(self) -> None:
        self.paned = ttk.PanedWindow(self, orient="horizontal")
        self.paned.grid(row=0, column=0, sticky="nsew")

        self.left_pane = ttk.Frame(self.paned, padding=10)
        self.paned.add(self.left_pane, weight=1)

        self.right_pane = ttk.Frame(self.paned, padding=10)
        self.paned.add(self.right_pane, weight=2)

        self._build_left_pane()
        self._build_right_pane()

    def _build_left_pane(self) -> None:
        header = ttk.Label(self.left_pane, text="Items")
        header.pack(anchor="w", pady=(0, 6))

        tree = ttk.Treeview(self.left_pane, columns=("value",))
        tree.pack(fill="both", expand=True)
        tree.heading("#0", text="Name")
        tree.heading("value", text="Value")
        tree.column("#0", width=120)
        tree.column("value", width=120)

        tree.insert("", "end", text="Alpha", values=("42",))
        tree.insert("", "end", text="Beta", values=("19",))
        tree.insert("", "end", text="Gamma", values=("73",))

    def _build_right_pane(self) -> None:
        notebook = ttk.Notebook(self.right_pane)
        notebook.pack(fill="both", expand=True)

        tab_main = ttk.Frame(notebook, padding=10)
        notebook.add(tab_main, text="Controls")
        tab_main.columnconfigure(index=0, weight=1)

        ttk.Entry(tab_main).grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Button(tab_main, text="Apply").grid(row=1, column=0, sticky="ew")

        tab_status = ttk.Frame(notebook, padding=10)
        notebook.add(tab_status, text="Status")
        tab_status.columnconfigure(index=0, weight=1)

        ttk.Scale(
            tab_status,
            from_=0,
            to=100,
            variable=self.progress_var,
        ).grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Progressbar(
            tab_status,
            variable=self.progress_var,
            maximum=100,
            mode="determinate",
        ).grid(row=1, column=0, sticky="ew")


if __name__ == "__main__":
    root = tk.Tk()
    root.title("PanedWindow debug")
    root.geometry("900x640")
    app = App(root)
    app.pack(fill="both", expand=True)
    root.mainloop()
