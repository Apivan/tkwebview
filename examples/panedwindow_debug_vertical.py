"""PanedWindow debug sample with vertical split."""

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

        self.scale_var: tk.DoubleVar = tk.DoubleVar(value=55.0)
        self.text_var: tk.StringVar = tk.StringVar(value="Notes")

        self.setup_widgets()

    def setup_widgets(self) -> None:
        self.paned = ttk.PanedWindow(self, orient="vertical")
        self.paned.grid(row=0, column=0, sticky="nsew")

        self.top_pane = ttk.Frame(self.paned, padding=10)
        self.paned.add(self.top_pane, weight=1)

        self.bottom_pane = ttk.Frame(self.paned, padding=10)
        self.paned.add(self.bottom_pane, weight=2)

        self._build_top_pane()
        self._build_bottom_pane()

    def _build_top_pane(self) -> None:
        header = ttk.Label(self.top_pane, text="Top pane")
        header.pack(anchor="w", pady=(0, 6))

        tree = ttk.Treeview(self.top_pane, columns=("value",), height=5)
        tree.pack(fill="both", expand=True)
        tree.heading("#0", text="Item")
        tree.heading("value", text="Value")
        tree.insert("", "end", text="Alpha", values=("One",))
        tree.insert("", "end", text="Beta", values=("Two",))

    def _build_bottom_pane(self) -> None:
        controls = ttk.Frame(self.bottom_pane)
        controls.pack(fill="both", expand=True)
        controls.columnconfigure(index=0, weight=1)

        ttk.Entry(controls, textvariable=self.text_var).grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 8),
        )
        ttk.Scale(
            controls,
            from_=0,
            to=100,
            variable=self.scale_var,
        ).grid(row=1, column=0, sticky="ew", pady=(0, 8))
        ttk.Button(controls, text="Save").grid(row=2, column=0, sticky="ew")


if __name__ == "__main__":
    root = tk.Tk()
    root.title("PanedWindow debug (vertical)")
    root.geometry("900x640")
    app = App(root)
    app.pack(fill="both", expand=True)
    root.mainloop()
