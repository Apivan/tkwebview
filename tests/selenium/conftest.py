"""Pytest fixtures for Selenium UI tests."""

from __future__ import annotations

import os
import queue
import re
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from typing import Callable, TextIO
from urllib.request import urlopen

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

REPO_ROOT = Path(__file__).resolve().parents[2]
EXAMPLES_DIR = REPO_ROOT / "examples"
URL_PATTERN = re.compile(r"(http://localhost:\d+)")


def _read_output(stream: TextIO, output: queue.Queue[str]) -> None:
    for line in iter(stream.readline, ""):
        output.put(line)
    try:
        stream.close()
    except OSError:
        pass


def _wait_for_url(
    process: subprocess.Popen[str],
    output: queue.Queue[str],
    timeout: float = 15.0,
) -> str:
    start = time.monotonic()
    captured: list[str] = []
    url: str | None = None
    while time.monotonic() - start < timeout:
        try:
            line = output.get(timeout=0.2)
        except queue.Empty:
            if process.poll() is not None:
                joined = "".join(captured)
                raise RuntimeError(
                    "Example exited before server started. "
                    f"Exit code: {process.returncode}.\n{joined}"
                ) from None
        else:
            captured.append(line)
            match = URL_PATTERN.search(line)
            if match:
                url = match.group(1)
        if url is not None:
            # The startup URL is logged before Uvicorn starts accepting requests.
            try:
                with urlopen(url, timeout=0.2) as response:
                    if response.status == 200:
                        return url
            except OSError:
                pass
    joined = "".join(captured)
    raise TimeoutError(f"Timed out waiting for server URL.\n{joined}")


def _terminate_process(process: subprocess.Popen[str]) -> None:
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def _build_pythonpath(env: dict[str, str]) -> None:
    src_path = str(REPO_ROOT / "src")
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src_path}{os.pathsep}{existing}" if existing else src_path


@contextmanager
def _run_example(script_name: str) -> Iterator[str]:
    script_path = EXAMPLES_DIR / script_name
    if not script_path.exists():
        raise FileNotFoundError(f"Missing example script: {script_path}")
    env = os.environ.copy()
    env["TKWEBVIEW_SERVER_ONLY"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    _build_pythonpath(env)
    process = subprocess.Popen(
        [sys.executable, str(script_path)],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    output: queue.Queue[str] = queue.Queue()
    if process.stdout is None:
        raise RuntimeError("Failed to capture example output.")
    reader = threading.Thread(
        target=_read_output,
        args=(process.stdout, output),
        daemon=True,
    )
    reader.start()
    try:
        url = _wait_for_url(process, output)
        yield url
    finally:
        _terminate_process(process)


@pytest.fixture
def run_example() -> Callable[[str], AbstractContextManager[str]]:
    return _run_example


@pytest.fixture
def selenium_headless(request: pytest.FixtureRequest) -> bool:
    return bool(request.config.getoption("--headless"))


@pytest.fixture
def selenium_driver(request: pytest.FixtureRequest) -> Iterator[webdriver.Chrome]:
    options = Options()
    options.add_argument("--window-size=1280,900")
    options.add_argument("--force-device-scale-factor=1")
    if request.config.getoption("--headless"):
        options.add_argument("--headless=new")
    driver = webdriver.Chrome(options=options)
    try:
        driver.set_window_size(1280, 900)
        yield driver
    finally:
        driver.quit()
