"""Regression tests for shared Tk option normalization."""

from __future__ import annotations

from typing import Any

import pytest

import tkwebview as tk
from tkwebview.internal.options import normalize_options


def test_normalize_options_copies_and_expands_aliases() -> None:
    options = {"bg": "red", "bd": 2, "text": "caption"}

    assert normalize_options(options) == {
        "background": "red",
        "borderwidth": 2,
        "text": "caption",
    }
    assert options == {"bg": "red", "bd": 2, "text": "caption"}


@pytest.mark.parametrize("value", [None, "blue", 0])
def test_explicit_long_names_take_precedence(value: object) -> None:
    options = {"bg": "red", "background": value, "bd": 2, "borderwidth": value}
    assert normalize_options(options) == options


def test_callable_filtering_is_opt_in() -> None:
    def callback() -> None:
        pass

    options = {"command": callback, "bg": "red"}
    assert normalize_options(options)["command"] is callback
    assert normalize_options(options, exclude_callables=True) == {"background": "red"}


@pytest.mark.parametrize("widget_class", [tk.Frame, tk.LabelFrame])
def test_container_options(widget_class: type[tk.Frame] | type[tk.LabelFrame]) -> None:
    app = tk.Tk()
    try:
        widget = widget_class(app, bg="red", bd=2)
        assert widget.cget("background") == "red"
        assert widget.cget("borderwidth") == 2

        widget.configure(bg="blue", bd=3)
        assert widget.cget("background") == "blue"
        assert widget.cget("borderwidth") == 3

        widget.configure(bg="red", background="green", bd=1, borderwidth=4)
        assert widget.cget("background") == "green"
        assert widget.cget("borderwidth") == 4
    finally:
        app.destroy()


@pytest.mark.parametrize("widget_class", [tk.Frame, tk.Toplevel])
def test_only_subclasses_receive_derived_class_metadata(widget_class: Any) -> None:
    class DerivedWidget(widget_class):
        pass

    class NestedWidget(DerivedWidget):
        pass

    app = tk.Tk()
    try:
        base = widget_class(app)
        derived = DerivedWidget(app)
        nested = NestedWidget(app)
        assert base.cget("class_derived") is None
        assert derived.cget("class_derived") == "DerivedWidget"
        assert nested.cget("class_derived") == "NestedWidget"
    finally:
        app.destroy()


def test_toplevel_preserves_explicit_derived_class_metadata() -> None:
    class DerivedWindow(tk.Toplevel):
        pass

    app = tk.Tk()
    try:
        window = DerivedWindow(app, class_derived="CustomWindow")
        assert window.cget("class_derived") == "CustomWindow"
    finally:
        app.destroy()
