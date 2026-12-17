# TkWebview

TkWebview is a drop-in `tkinter` replacement backed by a FastAPI
websocket server with an optional `pywebview` shell. It aims to keep
existing Tkinter app code unchanged while providing HTML/CSS-based
rendering and theming.

![TkWebview theme example](gallery/Screenshot%202026-01-23%20144820.png)

Swap an existing Tk project to TkWebview to render in a webview-powered
frontend without rewriting your UI. This helps avoid Tk theme
performance bottlenecks and enables browser tooling like Selenium for UI
testing.

## Quick Start

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e .[dev]
python -m examples.simple_app
```

## Swapping from tkinter

TkWebview mirrors the Tkinter API, so in the simplest case you only change
one import:

```python
# Before
import tkinter as tk

# After
import tkwebview as tk
```

Widget classes, geometry managers, variables, and constants keep their
names, so the rest of your code runs unchanged — it just renders in a
webview-backed UI instead of the Tk desktop toolkit. For ttk widgets,
import the matching namespace:

```python
from tkinter import ttk   # becomes:
import tkwebview.ttk as ttk
```

The examples use a flag so the same code runs under both toolkits for
A/B comparison — this is the pattern from `examples/azure_example.py`:

```python
from argparse import ArgumentParser, BooleanOptionalAction

parser = ArgumentParser()
parser.add_argument("--use-tkinter", action=BooleanOptionalAction, default=False)
args, _ = parser.parse_known_args()

if args.use_tkinter:
    import tkinter as tk
    from tkinter import ttk
else:
    import tkwebview as tk
    import tkwebview.ttk as ttk
```

Run it with `python -m examples.azure_example` for the webview UI, or add
`--use-tkinter` to render the same app with real tkinter.

## Testing

- Run Selenium UI tests: `python -m pytest tests/selenium`
- Run Selenium UI tests headless: `python -m pytest tests/selenium --headless`
- Update Selenium layout baselines (headed):
  `TKWEBVIEW_UPDATE_BASELINE=1 python -m pytest tests/selenium/test_layout_examples.py tests/selenium/test_azure_example.py`
- Update Selenium layout baselines (headless):
  `TKWEBVIEW_UPDATE_BASELINE=1 python -m pytest tests/selenium/test_layout_examples.py tests/selenium/test_azure_example.py --headless`

Layout captures pin the recorded CSS viewport and load a bundled font offline.
Headed and headless Chrome use the same existing `.headless.json` references;
older `.headed.json` files remain historical artifacts.

Browser assets stay in JavaScript, with strict TypeScript checking through JSDoc.
Install the pinned Node.js development tools (Node.js 22.13+) and run all checks:

```bash
npm ci
npm run check
```

`npm run lint` checks missing JSDoc (including private helpers) and unsafe types.
`npm run typecheck` checks JavaScript and declaration contracts without emitting
files. `npm test` includes negative tests proving invalid contracts are rejected.

## Styling tips

`style="Custom.TEntry"` (and other ttk `style` values) are passed through to the
web UI as CSS classes. Dots are normalized to `_dot_`, so `Custom.TEntry` becomes
the class `Custom_dot_TEntry` on the rendered element.

```python
entry = ttk.Entry(frame, style="Custom.TEntry")
```

```css
.Custom_dot_TEntry {
  border: 1px solid #0f172a;
  border-radius: 6px;
}
```

Edit `src/tkwebview/internal/assets/tkwebview.css` to add these rules.

## Project Status

- Layout managers (pack/grid/place) implemented.
- Event handling works for widgets covered in example Tk files; more
  events still need coverage.
- Matplotlib raster canvas supported via `tkwebview.matplotlib`.
- Canvas widget supported with basic drawing primitives.
