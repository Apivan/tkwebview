"""Todo list demo using grid layout."""

from __future__ import annotations

from argparse import ArgumentParser, BooleanOptionalAction
from dataclasses import dataclass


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

BooleanVar = tk.BooleanVar
Button = tk.Button
Checkbutton = tk.Checkbutton
END = tk.END
Entry = tk.Entry
Frame = tk.Frame
Label = tk.Label
StringVar = tk.StringVar
Tk = tk.Tk


@dataclass
class TaskItem:
    """Task state for the todo list."""

    text: str
    done: BooleanVar
    editing: bool = False


class TodoApp:
    """Simple todo list app using Tk/TkWebview widgets."""

    def __init__(self) -> None:
        self.app = Tk()
        self.app.title("Todo List")
        self.app.geometry("640x480")
        self.root = Frame(self.app)
        self.root.grid(row=0, column=0)

        Label(self.root, text="Todo List").grid(
            row=0,
            column=0,
            columnspan=3,
            padx=12,
            pady=(12, 6),
        )

        self.input_var = StringVar(value="")
        self.entry = Entry(self.root, textvariable=self.input_var)
        self.entry.grid(row=1, column=0, padx=12, pady=6)
        Button(self.root, text="Add", command=self.add_task).grid(
            row=1,
            column=1,
            padx=12,
            pady=6,
        )

        self.tasks_frame = Frame(self.root)
        self.tasks_frame.grid(row=2, column=0, columnspan=3, padx=12, pady=6)
        self.tasks: list[TaskItem] = []
        self._task_widgets: list[object] = []

    def add_task(self) -> None:
        text = self.entry.get().strip()
        if not text:
            return
        self.tasks.append(TaskItem(text=text, done=BooleanVar(value=False)))
        self.entry.delete(0, END)
        self.render_tasks()

    def render_tasks(self) -> None:
        for widget in self._task_widgets:
            destroy = getattr(widget, "destroy", None)
            if callable(destroy):
                destroy()
        self._task_widgets = []

        for index, task in enumerate(self.tasks):
            if task.editing:
                edit_var = StringVar(value=task.text)
                editor = Entry(self.tasks_frame, textvariable=edit_var)
                editor.grid(row=index, column=0, padx=4, pady=2)

                save_button = Button(
                    self.tasks_frame,
                    text="Save",
                    command=lambda row=index, var=edit_var: self.save_task(row, var),
                )
                save_button.grid(row=index, column=1, padx=4, pady=2)

                delete_button = Button(
                    self.tasks_frame,
                    text="Delete",
                    command=lambda row=index: self.delete_task(row),
                )
                delete_button.grid(row=index, column=2, padx=4, pady=2)

                self._task_widgets.extend([editor, save_button, delete_button])
                continue

            checkbox = Checkbutton(self.tasks_frame, text=task.text, variable=task.done)
            checkbox.grid(row=index, column=0, padx=4, pady=2)

            edit_button = Button(
                self.tasks_frame,
                text="Edit",
                command=lambda row=index: self.start_edit(row),
            )
            edit_button.grid(row=index, column=1, padx=4, pady=2)

            delete_button = Button(
                self.tasks_frame,
                text="Delete",
                command=lambda row=index: self.delete_task(row),
            )
            delete_button.grid(row=index, column=2, padx=4, pady=2)

            self._task_widgets.extend([checkbox, edit_button, delete_button])

    def start_edit(self, row: int) -> None:
        if row >= len(self.tasks):
            return
        self.tasks[row].editing = True
        self.render_tasks()

    def save_task(self, row: int, text_var: StringVar) -> None:
        if row >= len(self.tasks):
            return
        text = text_var.get().strip()
        task = self.tasks[row]
        if text:
            task.text = text
        task.editing = False
        self.render_tasks()

    def delete_task(self, row: int) -> None:
        if row >= len(self.tasks):
            return
        self.tasks.pop(row)
        self.render_tasks()


def main() -> None:
    app = TodoApp()
    app.app.mainloop()


if __name__ == "__main__":
    main()
