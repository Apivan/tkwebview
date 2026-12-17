from __future__ import annotations

from argparse import ArgumentParser, BooleanOptionalAction
from pathlib import Path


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

    tk.addCustomCssFile(Path(__file__).with_name("target_example.css"))


class App(ttk.Frame):
    def __init__(self, parent: tk.Tk):
        super().__init__(parent)

        # Make the app responsive
        for index in [0, 1, 2, 3, 4]:
            self.columnconfigure(index=index, weight=1)
            self.rowconfigure(index=index, weight=1)

        # Create value lists
        self.option_menu_list = ["Normal", "OptionMenu", "Option 1", "Option 2"]
        self.other_option_menu_list = ["Disabled", "OptionMenu", "Option 1", "Option 2"]
        self.combo_list = ["Normal", "Editable item 1", "Editable item 2"]
        self.other_combo_list = ["Disabled", "Readonly"]
        # self.readonly_combo_list = ["Readonly combobox", "Item 1", "Item 2"]

        # Create control variables
        self.var_0 = tk.BooleanVar()
        self.var_1 = tk.BooleanVar(value=True)
        self.var_2 = tk.BooleanVar()
        self.var_3 = tk.IntVar(value=2)
        self.var_4 = tk.StringVar(value=self.option_menu_list[0])
        self.var_5 = tk.DoubleVar(value=75.0)
        self.var_6 = tk.StringVar(value=self.other_option_menu_list[0])
        self.var_7 = tk.BooleanVar()

        # Create widgets :)
        self.setup_widgets()

    def setup_widgets(self):
        # Create a Frame for the Checkbuttons
        self.check_frame = ttk.LabelFrame(self, text="CheckButton", padding=(20, 10))
        self.check_frame.grid(
            row=0, column=0, padx=(20, 10), pady=(20, 10), sticky="nsew"
        )

        # Checkbuttons
        self.check_unchecked = ttk.Checkbutton(
            self.check_frame, text="Unchecked", variable=self.var_0
        )
        self.check_unchecked.grid(row=0, column=0, padx=5, pady=10, sticky="nsew")

        self.check_checked = ttk.Checkbutton(
            self.check_frame, text="Checked", variable=self.var_1
        )
        self.check_checked.grid(row=1, column=0, padx=5, pady=10, sticky="nsew")

        self.check_alternate = ttk.Checkbutton(
            self.check_frame, text="Third state", variable=self.var_2
        )
        self.check_alternate.state(["alternate"])  # type:ignore
        self.check_alternate.grid(row=2, column=0, padx=5, pady=10, sticky="nsew")

        self.check_disabled = ttk.Checkbutton(
            self.check_frame, text="Disabled", state="disabled"
        )
        self.check_disabled.state(["disabled !alternate"])  # type:ignore
        self.check_disabled.grid(row=3, column=0, padx=5, pady=10, sticky="nsew")

        self.check_disabled_and_checked = ttk.Checkbutton(
            self.check_frame, text="Disabled and checked", variable=self.var_1
        )
        self.check_disabled_and_checked.state(["disabled"])  # type:ignore
        self.check_disabled_and_checked.grid(
            row=4, column=0, padx=5, pady=10, sticky="nsew"
        )

        self.check_disabled_and_alternate = ttk.Checkbutton(
            self.check_frame, text="Disabled and third state", variable=self.var_2
        )
        self.check_disabled_and_alternate.state(["disabled", "alternate"])  # type:ignore
        self.check_disabled_and_alternate.grid(
            row=5, column=0, padx=5, pady=10, sticky="nsew"
        )

        # Separator
        self.separator = ttk.Separator(self)
        self.separator.grid(row=1, column=0, padx=(20, 10), pady=10, sticky="ew")

        ###################
        # Radiobutton
        ###################
        self.radio_frame = ttk.LabelFrame(self, text="RadioButton", padding=(20, 10))
        self.radio_frame.grid(row=2, column=0, padx=(20, 10), pady=10, sticky="nsew")

        # Radiobuttons
        self.radio_1 = ttk.Radiobutton(
            self.radio_frame, text="Unselected", variable=self.var_3, value=1
        )
        self.radio_1.grid(row=0, column=0, padx=5, pady=10, sticky="nsew")
        self.radio_2 = ttk.Radiobutton(
            self.radio_frame, text="Selected", variable=self.var_3, value=2
        )
        self.radio_2.grid(row=1, column=0, padx=5, pady=10, sticky="nsew")
        self.radio_4 = ttk.Radiobutton(
            self.radio_frame, text="Disabled", state="disabled"
        )
        self.radio_4.grid(row=3, column=0, padx=5, pady=10, sticky="nsew")

        ###################
        # Entry
        ###################

        self.entries_frame = ttk.LabelFrame(self, text="Entry", padding=(20, 10))
        self.entries_frame.grid(
            row=0, column=1, padx=(20, 10), pady=(20, 10), sticky="nsew"
        )  # , rowspan=3)
        self.entries_frame.columnconfigure(index=0, weight=1)

        # Normal entry (: regular state)
        self.entry = ttk.Entry(self.entries_frame, style="Custom.TEntry")
        self.entry.insert(0, "Normal")
        self.entry.grid(row=0, column=0, padx=10, pady=15, sticky="ew")

        # Disabled entry
        self.disabled_entry = ttk.Entry(
            self.entries_frame
        )  # state="disabled" can't be set here if we want to have text in the widget
        self.disabled_entry.insert(0, "Disabled")
        self.disabled_entry.state(["disabled"])  # type:ignore
        self.disabled_entry.grid(row=1, column=0, padx=10, pady=15, sticky="ew")

        # Readonly entry (: uneditable state)
        self.readonly_entry = ttk.Entry(
            self.entries_frame
        )  # state="readonly" can't be set before setting the widget readonly
        self.readonly_entry.insert(0, "Readonly")
        self.readonly_entry.state(["readonly"])  # type:ignore
        self.readonly_entry.grid(row=2, column=0, padx=10, pady=15, sticky="ew")

        # Invalid entry
        self.invalid_entry = ttk.Entry(self.entries_frame)
        self.invalid_entry.insert(0, "Invalid")
        self.invalid_entry.state(["invalid"])  # type:ignore
        self.invalid_entry.grid(row=3, column=0, padx=10, pady=15, sticky="ew")

        # Separator
        self.separator2 = ttk.Separator(self)
        self.separator2.grid(row=1, column=1, padx=(20, 10), pady=10, sticky="ew")

        ###################
        # Spinbox
        ###################
        self.spinboxes_frame = ttk.LabelFrame(self, text="Spinbox", padding=(20, 10))
        self.spinboxes_frame.grid(
            row=2, column=1, padx=(20, 10), pady=(10), sticky="nsew"
        )
        self.spinboxes_frame.columnconfigure(index=0, weight=1)

        # Normal spinbox
        self.spinbox = ttk.Spinbox(self.spinboxes_frame, from_=0, to=100, increment=0.1)
        self.spinbox.insert(0, "Normal")
        self.spinbox.grid(row=0, column=0, padx=10, pady=15, sticky="ew")

        # Disabled spinbox
        self.disabled_spinbox = ttk.Spinbox(
            self.spinboxes_frame, from_=0, to=100, increment=0.1
        )  # state="disabled" can't be set here if we want to have text in the widget
        self.disabled_spinbox.insert(0, "Disabled")
        self.disabled_spinbox.state(["disabled"])  # type:ignore
        self.disabled_spinbox.grid(row=1, column=0, padx=10, pady=15, sticky="ew")

        ###################
        # Combobox
        ###################
        self.comboboxes_frame = ttk.LabelFrame(self, text="Combobox", padding=(20, 10))
        self.comboboxes_frame.grid(
            row=0, column=2, padx=(20, 10), pady=(20, 10), sticky="nsew"
        )
        self.comboboxes_frame.columnconfigure(index=0, weight=1)

        # Normal combobox
        self.combobox = ttk.Combobox(self.comboboxes_frame, values=self.combo_list)
        self.combobox.current(0)
        self.combobox.grid(row=0, column=0, padx=10, pady=15, sticky="ew")

        # Disabled combobox
        self.disabled_combobox = ttk.Combobox(
            self.comboboxes_frame, values=self.other_combo_list
        )  # state="disabled" can't be set here if we want to have text in the widget
        self.disabled_combobox.current(0)
        self.disabled_combobox.state(["disabled"])  # type:ignore
        self.disabled_combobox.grid(row=1, column=0, padx=10, pady=15, sticky="ew")

        # Readonly combobox
        self.readonly_combobox = ttk.Combobox(
            self.comboboxes_frame, values=self.other_combo_list
        )  # state="readonly" can't be set before setting the widget readonly
        self.readonly_combobox.current(1)
        self.readonly_combobox.state(["readonly"])  # type:ignore
        self.readonly_combobox.grid(row=2, column=0, padx=10, pady=15, sticky="ew")

        # Separator
        self.separator3 = ttk.Separator(self)
        self.separator3.grid(row=1, column=2, padx=(20, 10), pady=10, sticky="ew")

        ###################
        # Menubutton
        ###################

        # Menu for the Menubutton
        self.menu = tk.Menu(self)
        self.menu.add_command(label="Menu item 1")
        self.menu.add_command(label="Menu item 2")
        self.menu.add_separator()
        self.menu.add_command(label="Menu item 3")
        self.menu.add_command(label="Menu item 4")

        self.menubuttons_frame = ttk.LabelFrame(
            self, text="MenuButton", padding=(20, 10)
        )
        self.menubuttons_frame.grid(
            row=2, column=2, padx=(20, 10), pady=(10), sticky="nsew"
        )
        self.menubuttons_frame.columnconfigure(index=0, weight=1)

        # Normal menubutton
        self.menubutton = ttk.Menubutton(
            self.menubuttons_frame, direction="below", text="Normal", menu=self.menu
        )
        self.menubutton.grid(row=0, column=0, padx=10, pady=15, sticky="nsew")

        # Disabled menubutton
        self.disabled_menubutton = ttk.Menubutton(
            self.menubuttons_frame, direction="below", text="Disabled"
        )  # state="disabled" can't be set here if we want to have text in the widget
        self.disabled_menubutton.state(["disabled"])  # type:ignore
        self.disabled_menubutton.grid(row=1, column=0, padx=10, pady=15, sticky="nsew")

        ###################
        # Button
        ###################

        self.buttons_frame = ttk.LabelFrame(self, text="Button", padding=(20, 10))
        self.buttons_frame.grid(
            row=0, column=3, padx=(20, 10), pady=(20, 10), sticky="nsew"
        )
        self.buttons_frame.columnconfigure(index=0, weight=1)

        # Normal button
        self.button = ttk.Button(self.buttons_frame, text="Normal")
        self.button.grid(row=0, column=0, padx=10, pady=15, sticky="nsew")

        # Disabled button
        self.disabled_button = ttk.Button(
            self.buttons_frame, text="Disabled"
        )  # state="disabled" can't be set here if we want to have text in the widget
        self.disabled_button.state(["disabled"])  # type:ignore
        self.disabled_button.grid(row=1, column=0, padx=10, pady=15, sticky="nsew")

        # Switch
        self.switch = ttk.Checkbutton(
            self.buttons_frame, text="Switch", style="Switch.TCheckbutton"
        )
        self.switch.grid(row=2, column=0, padx=10, pady=15, sticky="nsew")

        # Separator
        self.separator3 = ttk.Separator(self)
        self.separator3.grid(row=1, column=3, padx=(20, 10), pady=10, sticky="ew")

        ###################
        # OptionMenu
        ###################

        self.optionbuttons_frame = ttk.LabelFrame(
            self, text="OptionButton", padding=(20, 10)
        )
        self.optionbuttons_frame.grid(
            row=2, column=3, padx=(20, 10), pady=(10), sticky="nsew"
        )
        self.optionbuttons_frame.columnconfigure(index=0, weight=1)

        # Normal optionmenu
        self.optionbutton = ttk.OptionMenu(
            self.optionbuttons_frame, self.var_4, *self.option_menu_list
        )
        self.optionbutton.grid(row=0, column=0, padx=10, pady=15, sticky="nsew")

        # Disabled optionmenu
        self.disabled_optionbutton = ttk.OptionMenu(
            self.optionbuttons_frame, self.var_6, *self.other_option_menu_list
        )  # state="disabled" can't be set here if we want to have text in the widget
        self.disabled_optionbutton.state(["disabled"])  # type:ignore
        self.disabled_optionbutton.grid(
            row=1, column=0, padx=10, pady=15, sticky="nsew"
        )

        # # Panedwindow
        self.paned = ttk.PanedWindow(self)
        self.paned.grid(row=0, column=4, pady=(25, 3), sticky="nsew", rowspan=3)

        # Pane #1
        self.pane_1 = ttk.Frame(self.paned, padding=5)
        self.paned.add(self.pane_1, weight=1)  # type:ignore

        # Scrollbar
        self.scrollbar = ttk.Scrollbar(self.pane_1)
        self.scrollbar.pack(side="right", fill="y")

        # Treeview
        self.treeview = ttk.Treeview(
            self.pane_1,
            selectmode="browse",
            yscrollcommand=self.scrollbar.set,
            columns=(1, 2),
            height=10,
        )
        self.treeview.pack(expand=True, fill="both")
        self.scrollbar.config(command=self.treeview.yview)  # type:ignore

        # Treeview columns
        self.treeview.column("#0", anchor="w", width=120)
        self.treeview.column(1, anchor="w", width=120)
        self.treeview.column(2, anchor="w", width=120)

        # Treeview headings
        self.treeview.heading("#0", text="Column 1", anchor="center")
        self.treeview.heading(1, text="Column 2", anchor="center")
        self.treeview.heading(2, text="Column 3", anchor="center")

        # Define treeview data
        treeview_data = [
            ("", 1, "Parent", ("Item 1", "Value 1")),
            (1, 2, "Child", ("Subitem 1.1", "Value 1.1")),
            (1, 3, "Child", ("Subitem 1.2", "Value 1.2")),
            (1, 4, "Child", ("Subitem 1.3", "Value 1.3")),
            (1, 5, "Child", ("Subitem 1.4", "Value 1.4")),
            ("", 6, "Parent", ("Item 2", "Value 2")),
            (6, 7, "Child", ("Subitem 2.1", "Value 2.1")),
            (6, 8, "Sub-parent", ("Subitem 2.2", "Value 2.2")),
            (8, 9, "Child", ("Subitem 2.2.1", "Value 2.2.1")),
            (8, 10, "Child", ("Subitem 2.2.2", "Value 2.2.2")),
            (8, 11, "Child", ("Subitem 2.2.3", "Value 2.2.3")),
            (6, 12, "Child", ("Subitem 2.3", "Value 2.3")),
            (6, 13, "Child", ("Subitem 2.4", "Value 2.4")),
            ("", 14, "Parent", ("Item 3", "Value 3")),
            (14, 15, "Child", ("Subitem 3.1", "Value 3.1")),
            (14, 16, "Child", ("Subitem 3.2", "Value 3.2")),
            (14, 17, "Child", ("Subitem 3.3", "Value 3.3")),
            (14, 18, "Child", ("Subitem 3.4", "Value 3.4")),
            ("", 19, "Parent", ("Item 4", "Value 4")),
            (19, 20, "Child", ("Subitem 4.1", "Value 4.1")),
            (19, 21, "Sub-parent", ("Subitem 4.2", "Value 4.2")),
            (21, 22, "Child", ("Subitem 4.2.1", "Value 4.2.1")),
            (21, 23, "Child", ("Subitem 4.2.2", "Value 4.2.2")),
            (21, 24, "Child", ("Subitem 4.2.3", "Value 4.2.3")),
            (19, 25, "Child", ("Subitem 4.3", "Value 4.3")),
        ]

        # Insert treeview data
        for item in treeview_data:
            self.treeview.insert(
                parent=item[0],
                index="end",
                iid=item[1],
                text=item[2],
                values=item[3],  # type:ignore
            )
            if item[0] == "" or item[1] in {8, 21}:
                self.treeview.item(item[1], open=True)  # Open parents

        # Select and scroll
        self.treeview.selection_set(10)
        self.treeview.see(7)

        # Notebook, pane #2
        self.pane_2 = ttk.Frame(self.paned, padding=5)
        self.paned.add(self.pane_2, weight=3)  # type:ignore

        # Notebook, pane #2
        self.notebook = ttk.Notebook(self.pane_2)
        self.notebook.pack(fill="both", expand=True)

        # Tab #1
        self.tab_1 = ttk.Frame(self.notebook)
        for index in [0, 1]:
            self.tab_1.columnconfigure(index=index, weight=1)
            self.tab_1.rowconfigure(index=index, weight=1)
        self.notebook.add(self.tab_1, text="Tab#1")

        # Scale
        self.scale = ttk.Scale(
            self.tab_1,
            from_=100,
            to=0,
            variable=self.var_5,
            command=lambda event: self.var_5.set(self.scale.get()),
        )
        self.scale.grid(row=0, column=0, padx=(20, 10), pady=(20, 0), sticky="ew")

        # Progressbar
        self.progress = ttk.Progressbar(
            self.tab_1, value=0, variable=self.var_5, mode="determinate"
        )
        self.progress.grid(row=0, column=1, padx=(10, 20), pady=(20, 0), sticky="ew")

        # Label
        self.label = ttk.Label(
            self.tab_1,
            text=" theme for ttk",
            justify="center",
            font=("-size", 15, "-weight", "bold"),  # type:ignore
        )
        self.label.grid(row=1, column=0, pady=10, columnspan=2)

        # Tab #2
        self.tab_2 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_2, text="Tab#2")

        # Tab #3
        self.tab_3 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_3, text="Tab#3")

        # Sizegrip
        self.sizegrip = ttk.Sizegrip(self)
        self.sizegrip.grid(row=100, column=100, padx=(0, 5), pady=(0, 5))


if __name__ == "__main__":
    root = tk.Tk()

    app = App(root)
    app.pack(fill="both", expand=True)
    root.title(" TKinter theme example app")

    # Simply set the theme

    # Set a minsize for the window, and place it in the middle
    root.update()
    root.minsize(root.winfo_width(), root.winfo_height())
    x_cordinate = int((root.winfo_screenwidth() / 2) - (root.winfo_width() / 2))
    y_cordinate = int((root.winfo_screenheight() / 2) - (root.winfo_height() / 2))
    root.geometry(f"+{x_cordinate}+{y_cordinate - 20}")

    root.mainloop()
