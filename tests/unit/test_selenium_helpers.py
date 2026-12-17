"""Test browser-test startup synchronization without launching a server."""

from __future__ import annotations

import queue
from unittest.mock import MagicMock

import pytest

from tests.selenium import conftest


def test_wait_for_url_retries_until_http_is_ready(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output: queue.Queue[str] = queue.Queue()
    output.put("TkWebview server running at http://localhost:12345\n")
    output.put("Waiting for application startup.\n")
    process = MagicMock()
    process.poll.return_value = None
    response = MagicMock()
    response.__enter__.return_value.status = 200
    open_url = MagicMock(side_effect=[ConnectionRefusedError(), response])
    monkeypatch.setattr(conftest, "urlopen", open_url)

    assert conftest._wait_for_url(process, output) == "http://localhost:12345"
    assert open_url.call_count == 2


def test_wait_for_url_reports_early_exit() -> None:
    output: queue.Queue[str] = queue.Queue()
    output.put("Example failed to start.\n")
    process = MagicMock()
    process.poll.return_value = 1
    process.returncode = 1

    with pytest.raises(
        RuntimeError,
        match="Exit code: 1.*",
    ):
        conftest._wait_for_url(process, output)


def test_wait_for_url_times_out_without_a_ready_server() -> None:
    with pytest.raises(TimeoutError, match="Timed out waiting for server URL"):
        conftest._wait_for_url(MagicMock(), queue.Queue(), timeout=0)
