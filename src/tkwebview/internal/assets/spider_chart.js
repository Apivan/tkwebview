/// <reference path="./typedef.d.ts" />

const SPIDER_TEMPLATE_URL = "/assets/spider_chart.html";
const HIGHCHARTS_SCRIPTS = [
  "https://code.highcharts.com/highcharts.js",
  "https://code.highcharts.com/highcharts-more.js",
  "https://code.highcharts.com/modules/draggable-points.js",
];

/** @type {{promise: Promise<HTMLTemplateElement> | null, template: HTMLTemplateElement | null}} */
const templateState = {
  promise: null,
  template: null,
};

/** @type {Map<string, SpiderState>} */
const spiderState = new Map();
/** @type {Promise<HighchartsAdapter> | null} */
let highchartsPromise = null;
let highchartsLoadingStarted = false;

/**
 * Constrain a normalized chart value to its closed numeric interval.
 * @param {number} value
 * @param {number} min
 * @param {number} max
 * @returns {number}
 */
const clamp = (value, min, max) => Math.min(Math.max(value, min), max);

/**
 * Coerce metric input to a finite number or use its configured fallback.
 * @param {unknown} value
 * @param {number} fallback
 * @returns {number}
 */
const toNumber = (value, fallback) => {
  const resolved = Number(value);
  return Number.isFinite(resolved) ? resolved : fallback;
};

/**
 * Convert a metric interval into chart percentages, clamping out-of-range data.
 * @param {unknown} value
 * @param {unknown} min
 * @param {unknown} max
 * @returns {number}
 */
const normalizeValue = (value, min, max) => {
  const resolvedMin = toNumber(min, 0);
  const resolvedMax = toNumber(max, 100);
  const resolvedValue = toNumber(value, resolvedMin);
  if (resolvedMax <= resolvedMin) {
    return 0;
  }
  const ratio = (resolvedValue - resolvedMin) / (resolvedMax - resolvedMin);
  return clamp(ratio * 100, 0, 100);
};

/**
 * Snap a metric value to step increments relative to its configured minimum.
 * @param {number} value
 * @param {unknown} step
 * @param {unknown} min
 * @returns {number}
 */
const applyStep = (value, step, min) => {
  const resolvedStep = toNumber(step, 0);
  if (!resolvedStep || resolvedStep <= 0) {
    return value;
  }
  const resolvedMin = toNumber(min, 0);
  const snapped =
    Math.round((value - resolvedMin) / resolvedStep) * resolvedStep + resolvedMin;
  return snapped;
};

/**
 * Translate a chart percentage back to the original stepped metric interval.
 * @param {unknown} value
 * @param {unknown} min
 * @param {unknown} max
 * @param {unknown} step
 * @returns {number}
 */
const denormalizeValue = (value, min, max, step) => {
  const resolvedMin = toNumber(min, 0);
  const resolvedMax = toNumber(max, 100);
  if (resolvedMax <= resolvedMin) {
    return resolvedMin;
  }
  const resolved = toNumber(value, 0);
  const raw = resolvedMin + ((resolvedMax - resolvedMin) * resolved) / 100;
  return applyStep(raw, step, resolvedMin);
};

/**
 * Format a metric value with its display unit, treating percent specially.
 * @param {unknown} value
 * @param {string | undefined} unit
 * @returns {string}
 */
const formatValue = (value, unit) => {
  const resolved = toNumber(value, 0);
  if (unit === "%") {
    return `${Math.round(resolved)}%`;
  }
  const formatted = resolved.toLocaleString(undefined, {
    maximumFractionDigits: 0,
  });
  if (unit) {
    return `${formatted} ${unit}`;
  }
  return formatted;
};

/**
 * Escape HTML-significant characters for safe interpolation into markup.
 * @param {string} text
 * @returns {string}
 */
const escapeHtml = (text) => {
  return text.replace(/[&<>]/g, (char) => {
    if (char === "&") {
      return "&amp;";
    }
    if (char === "<") {
      return "&lt;";
    }
    return "&gt;";
  });
};

/**
 * Cache the template request; use a minimal chart host if it fails.
 * @returns {Promise<HTMLTemplateElement>}
 */
const ensureTemplate = async () => {
  if (templateState.template) {
    return templateState.template;
  }
  if (!templateState.promise) {
    templateState.promise = fetch(SPIDER_TEMPLATE_URL)
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Failed to load ${SPIDER_TEMPLATE_URL}`);
        }
        return response.text();
      })
      .then((markup) => {
        const template = document.createElement("template");
        template.innerHTML = markup.trim();
        templateState.template = template;
        return template;
      })
      .catch((error) => {
        console.warn("Failed to load spider chart template", error);
        const template = document.createElement("template");
        template.innerHTML =
          '<div class="tkv-spider-chart"><div data-spider-canvas></div></div>';
        templateState.template = template;
        return template;
      });
  }
  return templateState.promise;
};

/**
 * Reuse loaded scripts and remove failed tags so the next attempt can retry.
 * @param {string} src
 * @returns {Promise<void>}
 */
const loadScript = (src) =>
  new Promise((resolve, reject) => {
    const existing = document.querySelector(`script[data-tkv-src="${src}"]`);
    if (existing instanceof HTMLScriptElement) {
      if (existing.dataset.tkvLoaded === "true") {
        resolve();
        return;
      }
      existing.addEventListener("load", () => resolve(), { once: true });
      existing.addEventListener(
        "error",
        () => reject(new Error(`Failed to load ${src}`)),
        {
          once: true,
        },
      );
      return;
    }
    const script = document.createElement("script");
    script.src = src;
    script.async = true;
    script.dataset.tkvSrc = src;
    script.addEventListener(
      "load",
      () => {
        script.dataset.tkvLoaded = "true";
        resolve();
      },
      { once: true },
    );
    script.addEventListener(
      "error",
      () => {
        script.remove();
        reject(new Error(`Failed to load ${src}`));
      },
      { once: true },
    );
    document.head.appendChild(script);
  });

/**
 * Serialize plugin loading across concurrent chart mounts.
 * @returns {Promise<HighchartsAdapter>}
 */
const ensureHighcharts = () => {
  if (highchartsPromise) {
    return highchartsPromise;
  }
  if (window.Highcharts && !highchartsLoadingStarted) {
    return Promise.resolve(window.Highcharts);
  }
  highchartsLoadingStarted = true;
  highchartsPromise = (async () => {
    for (const src of HIGHCHARTS_SCRIPTS) {
      await loadScript(src);
    }
    if (!window.Highcharts) {
      throw new Error("Highcharts scripts loaded without exposing the chart API");
    }
    return window.Highcharts;
  })().catch((error) => {
    highchartsPromise = null;
    throw error;
  });
  return highchartsPromise;
};

/**
 * Locate a chart host using a safely escaped widget identifier.
 * @param {string} widgetId
 * @returns {HTMLElement | null}
 */
const resolveHost = (widgetId) => {
  const resolvedId = CSS.escape(String(widgetId));
  const host = document.querySelector(`[data-widget-id="${resolvedId}"]`);
  return host instanceof HTMLElement ? host : null;
};

/**
 * Fill missing metric labels, bounds, steps, and units before chart creation.
 * @param {SpiderMetric[] | undefined} metrics
 * @returns {Required<SpiderMetric>[]}
 */
const resolveMetrics = (metrics) => {
  if (!Array.isArray(metrics)) {
    return [];
  }
  return metrics.map((metric, index) => {
    const key = metric.key ? String(metric.key) : `metric-${index}`;
    return {
      key,
      label: metric.label ? String(metric.label) : key,
      min: toNumber(metric.min, 0),
      max: toNumber(metric.max, 100),
      step: toNumber(metric.step, 0),
      unit: metric.unit ? String(metric.unit) : "",
    };
  });
};

/**
 * Fill metric values from supplied data or each metric minimum.
 * @param {Required<SpiderMetric>[]} metrics
 * @param {Record<string, number> | undefined} values
 * @returns {Record<string, number>}
 */
const buildValues = (metrics, values) => {
  /** @type {Record<string, number>} */
  const resolved = {};
  const input = values && typeof values === "object" ? values : {};
  for (const metric of metrics) {
    const raw = input[metric.key] ?? metric.min;
    resolved[metric.key] = toNumber(raw, metric.min);
  }
  return resolved;
};

/**
 * Serialize metric-ordered values for duplicate change-notification detection.
 * @param {Required<SpiderMetric>[]} metrics
 * @param {Record<string, number>} values
 * @returns {string}
 */
const buildSignature = (metrics, values) =>
  metrics.map((metric) => String(values[metric.key] ?? "")).join("|");

/**
 * Convert metric values into the percentages used by the polar chart.
 * @param {Required<SpiderMetric>[]} metrics
 * @param {Record<string, number>} values
 * @returns {number[]}
 */
const buildSeriesData = (metrics, values) =>
  metrics.map((metric) => normalizeValue(values[metric.key], metric.min, metric.max));

/**
 * Release the chart, pending resize frame, and observer for a widget.
 * @param {string} widgetId
 * @returns {void}
 */
const cleanupSpider = (widgetId) => {
  const state = spiderState.get(widgetId);
  if (!state) {
    return;
  }
  if (state.resizeObserver) {
    state.resizeObserver.disconnect();
  }
  if (state.resizeFrame) {
    window.cancelAnimationFrame(state.resizeFrame);
  }
  if (state.chart) {
    state.chart.destroy();
    state.chart = null;
  }
  spiderState.delete(widgetId);
};

/**
 * Round finite CSS dimensions and reject zero or negative chart surfaces.
 * @param {unknown} value
 * @returns {number}
 */
const normalizeSize = (value) => {
  const resolved = Math.round(toNumber(value, 0));
  return resolved > 0 ? resolved : 0;
};

/**
 * Coalesce size changes into one animation-frame chart update.
 * @param {SpiderState} state
 * @param {number} width
 * @param {number} height
 * @returns {void}
 */
const scheduleResize = (state, width, height) => {
  const nextWidth = normalizeSize(width);
  const nextHeight = normalizeSize(height);
  if (!nextWidth || !nextHeight) {
    return;
  }
  if (state.lastWidth === nextWidth && state.lastHeight === nextHeight) {
    return;
  }
  state.lastWidth = nextWidth;
  state.lastHeight = nextHeight;
  if (state.resizeFrame) {
    window.cancelAnimationFrame(state.resizeFrame);
  }
  state.resizeFrame = window.requestAnimationFrame(() => {
    state.resizeFrame = null;
    if (!state.chart) {
      return;
    }
    state.chart.setSize(nextWidth, nextHeight, false);
  });
};

/**
 * Coalesce drag updates into one animation-frame notification.
 * @param {SpiderState} state
 * @returns {void}
 */
const scheduleEmit = (state) => {
  if (state.emitScheduled) {
    return;
  }
  state.emitScheduled = true;
  window.requestAnimationFrame(() => {
    state.emitScheduled = false;
    emitFromSeries(state);
  });
};

/**
 * Convert normalized chart points back to Tk metric values and notify Python.
 * @param {SpiderState} state
 * @returns {void}
 */
const emitFromSeries = (state) => {
  if (state.silent || !state.chart) {
    return;
  }
  const series = state.chart.series[0];
  if (!series) {
    return;
  }
  /** @type {Record<string, number>} */
  const values = {};
  series.data.forEach((point, index) => {
    const metric = state.metrics[index];
    if (!metric) {
      return;
    }
    const raw = denormalizeValue(point.y, metric.min, metric.max, metric.step);
    values[metric.key] = raw;
  });
  const signature = buildSignature(state.metrics, values);
  if (signature === state.lastSignature) {
    return;
  }
  state.lastSignature = signature;
  state.values = { ...state.values, ...values };
  if (window.tkvSendEvent) {
    window.tkvSendEvent(state.widgetId, "spider-change", {
      values,
      source: "chart",
    });
  }
};

/**
 * Mount a polar chart in a registered widget, loading Highcharts on demand. The
 * optional Highcharts integration requires access to its script URLs.
 * @param {string} widgetId
 * @param {SpiderMountOptions} [options]
 * @returns {Promise<void>}
 */
export const mountSpider = async (widgetId, options = {}) => {
  const host = resolveHost(widgetId);
  if (!host) {
    console.warn("Spider chart host not found", widgetId);
    return;
  }
  const metrics = resolveMetrics(options.metrics);
  const values = buildValues(metrics, options.values);
  const Highcharts = await ensureHighcharts().catch((error) => {
    console.warn("Highcharts failed to load", error);
    return null;
  });
  if (!Highcharts) {
    return;
  }
  const template = await ensureTemplate();
  host.replaceChildren();
  host.classList.add("tkv-spider-host");
  host.style.minHeight = "0";
  host.style.minWidth = "0";
  host.style.width = "100%";
  host.style.height = "100%";
  host.style.overflow = "hidden";
  const fragment = template.content.cloneNode(true);
  host.appendChild(fragment);

  const chartRoot = host.querySelector("div.tkv-spider-chart");
  if (chartRoot instanceof HTMLElement) {
    chartRoot.style.display = "flex";
    chartRoot.style.flexDirection = "column";
    chartRoot.style.height = "100%";
    chartRoot.style.gap = "6px";
    chartRoot.style.minHeight = "280px";
    chartRoot.style.minWidth = "0";
    chartRoot.style.overflow = "hidden";
  }

  const header = host.querySelector("div.tkv-spider-chart__header");
  const titleEl = host.querySelector("div[data-spider-title]");
  const subtitleEl = host.querySelector("div[data-spider-subtitle]");
  const helloButton = host.querySelector("[data-spider-hello]");
  const title = options.title ? String(options.title) : "";
  const subtitle = options.subtitle ? String(options.subtitle) : "";
  if (header instanceof HTMLElement) {
    header.style.display = "flex";
    header.style.flexDirection = "column";
    header.style.gap = "2px";
  }
  if (titleEl instanceof HTMLElement) {
    titleEl.textContent = title;
    titleEl.style.fontWeight = "600";
  }
  if (subtitleEl instanceof HTMLElement) {
    subtitleEl.textContent = subtitle;
    subtitleEl.style.opacity = "0.7";
  }
  if (header instanceof HTMLElement && !title && !subtitle) {
    header.style.display = "none";
  }
  if (helloButton) {
    if (options.buttonText) {
      helloButton.textContent = String(options.buttonText);
    }
    helloButton.addEventListener("click", () => {
      if (window.tkvSendEvent) {
        window.tkvSendEvent(String(widgetId), "spider-hello", { data: "hello" });
      }
    });
  }

  const canvasTarget = host.querySelector("div[data-spider-canvas]");
  const canvas = canvasTarget instanceof HTMLElement ? canvasTarget : host;
  canvas.style.position = "relative";
  canvas.style.display = "block";
  canvas.style.flex = "1";
  canvas.style.minHeight = "220px";
  canvas.style.minWidth = "0";
  canvas.style.width = "100%";
  canvas.style.overflow = "hidden";

  cleanupSpider(widgetId);
  canvas.replaceChildren();
  const renderTarget = document.createElement("div");
  renderTarget.classList.add("tkv-spider-render");
  renderTarget.style.position = "absolute";
  renderTarget.style.inset = "0";
  renderTarget.style.width = "100%";
  renderTarget.style.height = "100%";
  canvas.appendChild(renderTarget);

  /** @type {SpiderState} */
  const state = {
    widgetId: String(widgetId),
    host,
    metrics,
    values: { ...values },
    chart: null,
    emitScheduled: false,
    silent: false,
    lastSignature: buildSignature(metrics, values),
    lastWidth: 0,
    lastHeight: 0,
    resizeFrame: null,
    resizeObserver: null,
  };

  const seriesData = buildSeriesData(metrics, values);
  state.chart = Highcharts.chart(renderTarget, {
    chart: {
      polar: true,
      type: "line",
      animation: { duration: 250 },
      reflow: false,
    },
    title: { text: null },
    pane: { size: "80%" },
    xAxis: {
      categories: metrics.map((metric) => metric.label),
      tickmarkPlacement: "on",
      lineWidth: 0,
    },
    yAxis: {
      gridLineInterpolation: "polygon",
      min: 0,
      max: 100,
      tickInterval: 20,
      labels: { format: "{value}%" },
    },
    tooltip: {
      shared: true,
      /**
       * Show metric values in their original units rather than chart percentages.
       * @this {SpiderTooltipContext}
       * @returns {string}
       */
      formatter() {
        const point = this.points ? this.points[0] : this.point;
        if (!point) {
          return "";
        }
        const pointIndex = point.point ? point.point.index : point.index;
        const metric = metrics[pointIndex] || { key: "", label: "", unit: "" };
        const rawValue = state.values[metric.key];
        return `<b>${escapeHtml(metric.label)}</b><br/>${formatValue(
          rawValue,
          escapeHtml(metric.unit),
        )}`;
      },
    },
    plotOptions: {
      series: {
        pointPlacement: "on",
        dragDrop: {
          draggableY: true,
          dragMinY: 0,
          dragMaxY: 100,
        },
        point: {
          events: {
            drag() {
              scheduleEmit(state);
            },
            drop() {
              scheduleEmit(state);
            },
          },
        },
        marker: {
          radius: 5,
          symbol: "circle",
        },
      },
    },
    series: [
      {
        name: options.seriesName ? String(options.seriesName) : "Quality profile",
        data: seriesData,
        color: "rgba(37, 99, 235, 0.7)",
        fillOpacity: 0.2,
      },
    ],
    credits: { enabled: false },
  });

  /**
   * Queue a chart resize from measured CSS dimensions.
   * @param {Dimensions} rect
   * @returns {void}
   */
  const applyResize = (rect) => {
    if (!rect) {
      return;
    }
    scheduleResize(state, rect.width, rect.height);
  };

  applyResize(canvas.getBoundingClientRect());

  state.resizeObserver = new ResizeObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.target !== canvas) {
        return;
      }
      applyResize(entry.contentRect);
    });
  });
  state.resizeObserver.observe(canvas);

  host.addEventListener(
    "destroy",
    () => {
      cleanupSpider(widgetId);
    },
    { once: true },
  );

  spiderState.set(widgetId, state);
};

/**
 * Update known chart metrics without echoing changes when silent is true.
 * @param {string} widgetId
 * @param {Record<string, number>} values
 * @param {{silent?: boolean}} [options]
 * @returns {void}
 */
export const updateSpider = (widgetId, values, options = {}) => {
  const state = spiderState.get(widgetId);
  if (!state || !state.chart) {
    return;
  }
  const incoming = values && typeof values === "object" ? values : {};
  const nextValues = { ...state.values };
  state.metrics.forEach((metric) => {
    if (incoming[metric.key] !== undefined) {
      nextValues[metric.key] = toNumber(incoming[metric.key], metric.min);
    }
  });
  state.values = nextValues;
  state.lastSignature = buildSignature(state.metrics, nextValues);
  const seriesData = buildSeriesData(state.metrics, nextValues);
  state.silent = Boolean(options.silent);
  state.chart.series[0].setData(seriesData, false);
  state.chart.redraw();
  state.silent = false;
};
