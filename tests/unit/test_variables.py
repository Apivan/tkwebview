"""Regression tests for trace mode dispatch and iterable inputs."""

from __future__ import annotations

from collections.abc import Iterable

import pytest

from tkwebview.variables import StringVar


class _ModeString(str):
    """A str subclass must be handled as text, not as an iterable of modes."""


@pytest.mark.parametrize(
    "mode",
    ["write", "w", _ModeString("write"), ["write"], ("write",), {"write"}],
)
def test_write_trace_does_not_fire_on_read(mode: str | Iterable[str]) -> None:
    variable = StringVar(value="initial")
    seen: list[str] = []
    variable.trace_add(mode, lambda _name, _index, event: seen.append(event))

    assert variable.get() == "initial"
    assert seen == []
    variable.set("updated")
    assert seen == ["w"]


@pytest.mark.parametrize(
    "mode", [["read", "write"], ("read", "write"), iter(["read", "write"])]
)
def test_iterable_modes_support_aliases(mode: Iterable[str]) -> None:
    variable = StringVar(value="initial")
    seen: list[str] = []
    variable.trace_add(mode, lambda _name, _index, event: seen.append(event))

    variable.get()
    variable.set("updated")
    assert seen == ["r", "w"]


def test_trace_removal_and_reentrant_callbacks() -> None:
    variable = StringVar(value="initial")
    seen: list[str] = []

    def callback() -> None:
        seen.append(variable.get())
        variable.set("from callback")

    token = variable.trace_add(["read", "write"], callback)
    variable.set("updated")
    assert seen == ["updated"]

    variable.trace_remove(token)
    assert variable.get() == "from callback"
    variable.set("final")
    assert seen == ["updated"]
