"""PhotoImage demo showcasing icons and compound layouts."""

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

    Frame = ttk.Frame
    LabelFrame = ttk.LabelFrame
else:
    import tkwebview as tk
    from tkwebview import ttk

    Frame = tk.Frame
    LabelFrame = tk.LabelFrame


try:
    from PIL import Image, ImageDraw
except Exception:
    Image = None
    ImageDraw = None


def _svg_kwargs(image: tk.PhotoImage | None, compound: str) -> dict[str, object]:
    if USE_TKINTER:
        return {}
    return {"image": image, "compound": compound}


IMAGE_DIR = Path(__file__).resolve().parent / "images"


def main() -> None:
    root = tk.Tk()
    root.title("PhotoImage gallery")
    root.geometry("960x640")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)

    container = Frame(root, padding=16)
    container.grid(row=0, column=0, sticky="nsew")
    container.columnconfigure(0, weight=1)
    container.columnconfigure(1, weight=1)
    container.rowconfigure(0, weight=1)
    container.rowconfigure(1, weight=1)

    if USE_TKINTER:
        icon_chrome = None
        icon_sqlite = None
    else:
        icon_chrome = tk.PhotoImage(file=IMAGE_DIR / "google-chrome-logo.svg")
        icon_sqlite = tk.PhotoImage(file=IMAGE_DIR / "SQLite370.svg")
    swatch_plume = tk.PhotoImage(file=IMAGE_DIR / "plume.png")
    swatch_fossil = tk.PhotoImage(file=IMAGE_DIR / "fossil3.gif")
    swatch_tk = tk.PhotoImage(file=IMAGE_DIR / "Tcl_Tk+Core+Logo+181.gif")
    swatch_plume_small = swatch_plume.subsample(2)
    pil_badge = None
    if not USE_TKINTER and Image is not None and ImageDraw is not None:
        pil_image = Image.new("RGBA", (96, 64), (32, 125, 198, 255))
        draw = ImageDraw.Draw(pil_image)
        draw.rectangle((6, 6, 90, 58), outline="#ffffff", width=2)
        draw.text((24, 22), "PIL", fill="#ffffff")
        pil_badge = tk.ImageTk.PhotoImage(pil_image)

    buttons = LabelFrame(container, text="Buttons", padding=12)
    buttons.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 8))

    ttk.Button(
        buttons,
        text="Chrome",
        name="photo-ttk-button-icon",
        **_svg_kwargs(icon_chrome, "left"),
    ).pack(anchor="w", pady=4)

    ttk.Button(
        buttons,
        text="Plume (subsampled)",
        image=swatch_plume_small,
        compound="left",
        name="photo-ttk-button-subsample",
    ).pack(anchor="w", pady=4)

    ttk.Button(
        buttons,
        text="SQLite",
        name="photo-ttk-button-top",
        **_svg_kwargs(icon_sqlite, "top"),
    ).pack(anchor="w", pady=4)

    toggle_state = {"show_sqlite": False}

    def _toggle() -> None:
        toggle_state["show_sqlite"] = not toggle_state["show_sqlite"]
        if toggle_state["show_sqlite"]:
            toggle_button.configure(
                text="Database",
                **_svg_kwargs(icon_sqlite, "left"),
            )
        else:
            toggle_button.configure(
                text="Browser",
                **_svg_kwargs(icon_chrome, "left"),
            )

    toggle_button = tk.Button(
        buttons,
        text="Browser",
        command=_toggle,
        name="photo-toggle-button",
        **_svg_kwargs(icon_chrome, "left"),
    )
    toggle_button.pack(anchor="w", pady=4)

    labels = LabelFrame(container, text="Labels", padding=12)
    labels.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=(0, 8))

    tk.Label(
        labels,
        text="Plume swatch",
        image=swatch_plume,
        compound="left",
        name="photo-label-swatch",
    ).pack(anchor="w", pady=4)

    tk.Label(
        labels,
        text="Fossil badge",
        image=swatch_fossil,
        compound="top",
        name="photo-label-top",
    ).pack(anchor="w", pady=4)

    if pil_badge is not None:
        tk.Label(
            labels,
            text="Pillow badge",
            image=pil_badge,
            compound="left",
            name="photo-label-pillow",
        ).pack(anchor="w", pady=4)

    checks = LabelFrame(container, text="Check & radio", padding=12)
    checks.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(8, 0))

    tk.Checkbutton(
        checks,
        text="Use plume palette",
        image=swatch_plume,
        compound="left",
        name="photo-checkbutton-swatch",
    ).pack(anchor="w", pady=4)

    tk.Checkbutton(
        checks,
        text="Use fossil palette",
        image=swatch_fossil,
        compound="left",
    ).pack(anchor="w", pady=4)

    radio_choice = tk.StringVar(value="primary")
    tk.Radiobutton(
        checks,
        text="Primary",
        value="primary",
        variable=radio_choice,
        image=swatch_plume,
        compound="left",
        name="photo-radiobutton-primary",
    ).pack(anchor="w", pady=4)

    tk.Radiobutton(
        checks,
        text="Secondary",
        value="secondary",
        variable=radio_choice,
        image=swatch_fossil,
        compound="left",
    ).pack(anchor="w", pady=4)

    more = LabelFrame(container, text="More controls", padding=12)
    more.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(8, 0))

    menu = tk.Menu()
    menu.add_command(label="Ready")
    menu.add_command(label="Busy")
    menu.add_separator()
    menu.add_command(label="Offline")

    tk.Menubutton(
        more,
        text="Status",
        image=swatch_tk,
        compound="left",
        menu=menu,
        name="photo-menubutton-icon",
    ).pack(anchor="w", pady=4)

    tk.Label(
        more,
        text="Icon only",
        image=swatch_tk,
        compound="none" if USE_TKINTER else "image",
        name="photo-label-icon-only",
    ).pack(anchor="w", pady=4)

    root.mainloop()


if __name__ == "__main__":
    main()
