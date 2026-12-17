"""Browser regressions for asset measurement, cleanup, and optional loaders."""

from __future__ import annotations

import pytest
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support.ui import WebDriverWait


def _bridge_ready(driver: WebDriver) -> bool:
    return bool(driver.execute_script("return !!window.tkvBridge"))


def test_renderer_preserves_safe_dom_and_null_input_values(
    selenium_driver, run_example
) -> None:
    with run_example("simple_app.py") as url:
        selenium_driver.get(url)
        WebDriverWait(selenium_driver, 10).until(_bridge_ready)
        result = selenium_driver.execute_script(
            """
            const create = (id, widget, props) => {
              window.tkvBridge({type: "create", id, widget, parent: "root", props});
              return document.querySelector(`[data-widget-id="${id}"]`);
            };
            const text = '<img src=x onerror="window.unsafe = true">';
            const fallback = create("test-fallback", "__proto__", {text});
            const input = create("test-input", "entry", {value: "Original"});
            window.tkvBridge({type: "configure", id: "test-input",
              props: {value: null}});
            const select = create("test-select", "combobox", {options: [text]});
            return {tag: fallback.tagName, text: fallback.textContent,
              image: !!fallback.querySelector("img"), value: input.value,
              option: select.options[0].textContent};
            """
        )
        text = '<img src=x onerror="window.unsafe = true">'
        assert result == {
            "tag": "DIV",
            "text": text,
            "image": False,
            "value": "",
            "option": text,
        }


def test_treeview_remeasures_changed_row_metrics(selenium_driver, run_example) -> None:
    with run_example("simple_app.py") as url:
        selenium_driver.get(url)
        WebDriverWait(selenium_driver, 10).until(_bridge_ready)
        initial_height = selenium_driver.execute_script(
            """
            window.tkvBridge({type: "create", id: "test-tree", widget: "treeview",
              parent: "root", props: {height: 3, columns: ["value"],
                rows: [{id: "one", text: "First", values: ["Value"]}]}});
            const tree = document.querySelector('[data-widget-id="test-tree"]');
            const height = parseFloat(tree.style.minHeight);
            tree.querySelectorAll("td").forEach(cell => cell.style.fontSize = "40px");
            return height;
            """
        )

        def row_metrics_match(driver: WebDriver) -> bool:
            sizes = driver.execute_script(
                """
                const tree = document.querySelector('[data-widget-id="test-tree"]');
                return {actual: parseFloat(tree.style.minHeight),
                  expected: tree.querySelector("thead").getBoundingClientRect().height +
                    3 * tree.querySelector("tbody tr").getBoundingClientRect().height};
                """
            )
            return bool(
                sizes["actual"] > initial_height
                and abs(sizes["actual"] - sizes["expected"]) < 0.1
            )

        WebDriverWait(selenium_driver, 10).until(row_metrics_match)


@pytest.mark.parametrize(
    ("widget", "observer_key"),
    [
        ("treeview", "tkvTreeviewObserver"),
        ("canvas", "tkvCanvasObserver"),
        ("matplotlib", "tkvMatplotlibObserver"),
    ],
)
def test_destroy_disconnects_widget_observer(
    selenium_driver, run_example, widget: str, observer_key: str
) -> None:
    with run_example("simple_app.py") as url:
        selenium_driver.get(url)
        WebDriverWait(selenium_driver, 10).until(_bridge_ready)
        result = selenium_driver.execute_script(
            """
            const [widget, key] = arguments;
            window.tkvBridge({type: "create", id: "test-observer", widget,
              parent: "root", props: {}});
            const host = document.querySelector('[data-widget-id="test-observer"]');
            const observer = host[key];
            if (!observer) return {missing: true};
            let calls = 0;
            const disconnect = observer.disconnect.bind(observer);
            observer.disconnect = () => { calls++; disconnect(); };
            window.tkvBridge({type: "destroy", id: "test-observer"});
            return {calls, connected: host.isConnected, retained: key in host};
            """,
            widget,
            observer_key,
        )
        assert result == {"calls": 1, "connected": False, "retained": False}


def test_spider_loader_serializes_plugins_and_retries_offline(
    selenium_driver, run_example
) -> None:
    with run_example("simple_app.py") as url:
        selenium_driver.get(url)
        result = selenium_driver.execute_async_script(
            """
            const done = arguments[arguments.length - 1];
            (async () => {
              const {mountSpider} = await import("/assets/spider_chart.js");
              const requests = [];
              let failPlugin = true;
              let charts = 0;
              let destroyed = 0;
              const original = document.head.appendChild;
              document.head.appendChild = function(script) {
                if (!script.dataset.tkvSrc) return original.call(this, script);
                // Keep script discovery real but never send a network request.
                const src = script.dataset.tkvSrc;
                script.removeAttribute("src");
                original.call(this, script);
                requests.push(src.split("/").pop());
                queueMicrotask(() => {
                  if (src.endsWith("highcharts.js")) {
                    window.Highcharts = {chart: () => {
                      charts++;
                      return {series: [], setSize() {}, destroy() { destroyed++; }};
                    }};
                  }
                  if (src.endsWith("highcharts-more.js") && failPlugin) {
                    failPlugin = false;
                    script.dispatchEvent(new Event("error"));
                  } else {
                    script.dispatchEvent(new Event("load"));
                  }
                });
                return script;
              };
              try {
                for (const id of ["spider-a", "spider-b"]) {
                  const host = document.createElement("div");
                  host.dataset.widgetId = id;
                  document.body.appendChild(host);
                }
                const first = await Promise.allSettled([
                  mountSpider("spider-a"), mountSpider("spider-b")]);
                await Promise.all([mountSpider("spider-a"), mountSpider("spider-b")]);
                for (const id of ["spider-a", "spider-b"]) {
                  document.querySelector(`[data-widget-id="${id}"]`)
                    .dispatchEvent(new Event("destroy"));
                }
                return {first: first.map(item => item.status),
                  requests, charts, destroyed};
              } finally {
                document.head.appendChild = original;
              }
            })().then(done, error => done({error: String(error)}));
            """
        )
        assert result == {
            # First mounts fail offline but degrade gracefully (warn + return);
            # the retry after the plugin failure clears succeeds.
            "first": ["fulfilled", "fulfilled"],
            "requests": [
                "highcharts.js",
                "highcharts-more.js",
                "highcharts-more.js",
                "draggable-points.js",
            ],
            "charts": 2,
            "destroyed": 2,
        }
