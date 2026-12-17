/// <reference path="./typedef.d.ts" />

/** @type {WeakMap<WidgetElement, TkCanvasState>} */
const canvasStates = new WeakMap();

/**
 * Coerce canvas options to finite numbers, returning null for invalid values.
 * @param {unknown} value
 * @returns {number | null}
 */
const normalizeNumber = (value) => {
  const resolved = Number(value);
  return Number.isFinite(resolved) ? resolved : null;
};

/**
 * Coerce coordinate arrays and discard values that cannot be drawn.
 * @param {unknown} coords
 * @returns {number[]}
 */
const normalizeCoords = (coords) => {
  if (!Array.isArray(coords)) {
    return [];
  }
  return coords.map((value) => Number(value)).filter((value) => Number.isFinite(value));
};

/** @type {WeakMap<object, number[]>} */
const coordsCache = new WeakMap();

/**
 * Normalize item coordinates, caching per coords array so repeated redraws
 * of unchanged items reuse the parsed numbers.
 * @param {CanvasItem} item
 * @returns {number[]}
 */
const cachedCoords = (item) => {
  const coords = item.coords;
  if (Array.isArray(coords)) {
    const cached = coordsCache.get(coords);
    if (cached) {
      return cached;
    }
    const normalized = normalizeCoords(coords);
    coordsCache.set(coords, normalized);
    return normalized;
  }
  return normalizeCoords(coords);
};

/**
 * Normalize optional Tk colors; missing or empty values disable painting.
 * @param {unknown} value
 * @returns {string | null}
 */
const normalizeColor = (value) => {
  if (value === undefined || value === null) {
    return null;
  }
  const text = String(value).trim();
  return text ? text : null;
};

/**
 * Convert numeric or space-separated Tk dash patterns to canvas segments.
 * @param {unknown} dash
 * @returns {number[]}
 */
const resolveLineDash = (dash) => {
  if (dash === undefined || dash === null) {
    return [];
  }
  if (Array.isArray(dash)) {
    return dash.map((value) => Number(value)).filter((value) => Number.isFinite(value));
  }
  if (typeof dash === "string") {
    return dash
      .split(/[ ,]+/)
      .map((value) => Number(value))
      .filter((value) => Number.isFinite(value));
  }
  const resolved = Number(dash);
  return Number.isFinite(resolved) ? [resolved] : [];
};

/** @type {WeakMap<CanvasItemOptions, number[]>} */
const lineDashCache = new WeakMap();

/**
 * Cache dash segments per options object; items keep one options object
 * until canvas_items is resent, so repeated redraws skip re-parsing.
 * @param {CanvasItemOptions} options
 * @returns {number[]}
 */
const cachedLineDash = (options) => {
  const cached = lineDashCache.get(options);
  if (cached) {
    return cached;
  }
  const dash = resolveLineDash(options.dash);
  lineDashCache.set(options, dash);
  return dash;
};

/**
 * Translate Tk projecting caps to the equivalent square canvas cap.
 * @param {unknown} capstyle
 * @returns {CanvasLineCap}
 */
const resolveLineCap = (capstyle) => {
  if (!capstyle) {
    return "butt";
  }
  const key = String(capstyle).toLowerCase();
  if (key === "round") {
    return "round";
  }
  if (key === "projecting" || key === "square") {
    return "square";
  }
  return "butt";
};

/**
 * Restrict line joins to the values supported by Canvas 2D.
 * @param {unknown} joinstyle
 * @returns {CanvasLineJoin}
 */
const resolveLineJoin = (joinstyle) => {
  if (!joinstyle) {
    return "miter";
  }
  const key = String(joinstyle).toLowerCase();
  if (key === "round") {
    return "round";
  }
  if (key === "bevel") {
    return "bevel";
  }
  return "miter";
};

/**
 * Respect an explicit outline before considering a line-item fill fallback.
 * @param {CanvasItemOptions} options
 * @param {string} fallbackColor
 * @param {boolean} useFillFallback
 * @returns {string | null}
 */
const resolveStrokeColor = (options, fallbackColor, useFillFallback) => {
  const hasOutline = Object.prototype.hasOwnProperty.call(options, "outline");
  const outline = normalizeColor(options.outline);
  if (hasOutline) {
    return outline;
  }
  if (useFillFallback) {
    const fill = normalizeColor(options.fill);
    if (fill) {
      return fill;
    }
  }
  return fallbackColor;
};

/**
 * Set stroke width, caps, joins, and dash pattern; report disabled outlines.
 * @param {CanvasRenderingContext2D} ctx
 * @param {CanvasItemOptions} options
 * @param {string} fallbackColor
 * @param {boolean} [useFillFallback]
 * @returns {boolean}
 */
const applyStrokeStyle = (ctx, options, fallbackColor, useFillFallback = false) => {
  const stroke = resolveStrokeColor(options, fallbackColor, useFillFallback);
  if (!stroke) {
    return false;
  }
  const width = normalizeNumber(options.width) ?? 1;
  ctx.strokeStyle = stroke;
  ctx.lineWidth = width > 0 ? width : 1;
  ctx.lineCap = resolveLineCap(options.capstyle);
  ctx.lineJoin = resolveLineJoin(options.joinstyle);
  ctx.setLineDash(cachedLineDash(options));
  return true;
};

/**
 * Set the fill color and report whether this item should be filled.
 * @param {CanvasRenderingContext2D} ctx
 * @param {CanvasItemOptions} options
 * @returns {boolean}
 */
const applyFillStyle = (ctx, options) => {
  const fill = normalizeColor(options.fill);
  if (!fill) {
    return false;
  }
  ctx.fillStyle = fill;
  return true;
};

/**
 * Translate Tk anchor and justification into canvas text alignment.
 * @param {unknown} anchor
 * @param {unknown} justify
 * @returns {{horizontal: CanvasTextAlign, vertical: CanvasTextBaseline}}
 */
const resolveTextAlignment = (anchor, justify) => {
  const resolvedAnchor = anchor ? String(anchor).toLowerCase() : "center";
  /** @type {CanvasTextAlign} */
  let horizontal = "center";
  /** @type {CanvasTextBaseline} */
  let vertical = "middle";
  if (resolvedAnchor.includes("w")) {
    horizontal = "left";
  } else if (resolvedAnchor.includes("e")) {
    horizontal = "right";
  }
  if (resolvedAnchor.includes("n")) {
    vertical = "top";
  } else if (resolvedAnchor.includes("s")) {
    vertical = "bottom";
  }
  if (resolvedAnchor === "center" && justify) {
    const resolved = String(justify).toLowerCase();
    if (resolved === "left" || resolved === "center" || resolved === "right") {
      horizontal = resolved;
    }
  }
  return { horizontal, vertical };
};

/**
 * Compute pixel offsets from an item anchor to its top-left corner.
 * @param {unknown} anchor
 * @param {number} width
 * @param {number} height
 * @returns {Point}
 */
const resolveAnchorOffset = (anchor, width, height) => {
  const key = anchor ? String(anchor).toLowerCase() : "center";
  const w = Number.isFinite(width) ? width : 0;
  const h = Number.isFinite(height) ? height : 0;
  if (key === "n" || key === "north") {
    return { x: -w / 2, y: 0 };
  }
  if (key === "ne" || key === "northeast") {
    return { x: -w, y: 0 };
  }
  if (key === "e" || key === "east") {
    return { x: -w, y: -h / 2 };
  }
  if (key === "se" || key === "southeast") {
    return { x: -w, y: -h };
  }
  if (key === "s" || key === "south") {
    return { x: -w / 2, y: -h };
  }
  if (key === "sw" || key === "southwest") {
    return { x: 0, y: -h };
  }
  if (key === "w" || key === "west") {
    return { x: 0, y: -h / 2 };
  }
  if (key === "nw" || key === "northwest") {
    return { x: 0, y: 0 };
  }
  return { x: -w / 2, y: -h / 2 };
};

/**
 * Convert an anchored item coordinate into its drawing origin in pixels.
 * @param {number} x
 * @param {number} y
 * @param {number} width
 * @param {number} height
 * @param {unknown} anchor
 * @returns {Point}
 */
const resolveAnchoredPosition = (x, y, width, height, anchor) => {
  const offset = resolveAnchorOffset(anchor, width, height);
  return { x: x + offset.x, y: y + offset.y };
};

/**
 * Build the canvas font shorthand and multiline line height from Tk options.
 * @param {CanvasItemOptions} options
 * @returns {{font: string, lineHeight: number}}
 */
const resolveFont = (options) => {
  const size = normalizeNumber(options.font_size) ?? 12;
  const weight = options.font_weight ? String(options.font_weight) : "normal";
  const family = options.font_family ? String(options.font_family) : "sans-serif";
  return {
    font: `${weight} ${size}px ${family}`,
    lineHeight: size * 1.2,
  };
};

/** @type {WeakMap<CanvasItemOptions, {font: string, lineHeight: number}>} */
const fontCache = new WeakMap();

/**
 * Cache the resolved font shorthand per options object across redraws.
 * @param {CanvasItemOptions} options
 * @returns {{font: string, lineHeight: number}}
 */
const cachedFont = (options) => {
  const cached = fontCache.get(options);
  if (cached) {
    return cached;
  }
  const font = resolveFont(options);
  fontCache.set(options, font);
  return font;
};

/**
 * Normalize string image sources while preserving structured image metadata.
 * @param {ImagePayload | string | null | undefined} image
 * @returns {ImagePayload | null}
 */
const resolveImagePayload = (image) => {
  if (!image) {
    return null;
  }
  if (typeof image === "string") {
    return { src: image };
  }
  if (typeof image === "object" && typeof image.src === "string") {
    return image;
  }
  return null;
};

/**
 * Cache image decoding by source and redraw when the requested image loads.
 * @param {TkCanvasState} state
 * @param {ImagePayload | null} payload
 * @returns {CanvasImageEntry | null}
 */
const ensureImage = (state, payload) => {
  if (!payload || !payload.src) {
    return null;
  }
  if (!state.imageCache) {
    state.imageCache = new Map();
  }
  const cached = state.imageCache.get(payload.src);
  if (cached) {
    return cached;
  }
  const image = new Image();
  const entry = { image, loaded: false };
  state.imageCache.set(payload.src, entry);
  /**
   * Redraw after decoding the cached image.
   * @returns {void}
   */
  image.onload = () => {
    entry.loaded = true;
    renderCanvas(state.host, state);
  };
  /**
   * Keep failed images out of the drawing pass.
   * @returns {void}
   */
  image.onerror = () => {
    entry.loaded = false;
  };
  image.src = payload.src;
  return entry;
};

/**
 * Draw an open polyline when at least two coordinate pairs are available.
 * @param {CanvasRenderingContext2D} ctx
 * @param {CanvasItem} item
 * @returns {void}
 */
const drawLine = (ctx, item) => {
  const coords = cachedCoords(item);
  if (coords.length < 4) {
    return;
  }
  if (!applyStrokeStyle(ctx, item.options || {}, "#111827", true)) {
    return;
  }
  ctx.beginPath();
  ctx.moveTo(coords[0], coords[1]);
  for (let index = 2; index < coords.length; index += 2) {
    ctx.lineTo(coords[index], coords[index + 1]);
  }
  ctx.stroke();
};

/**
 * Draw a rectangle independently of the ordering of its two corner points.
 * @param {CanvasRenderingContext2D} ctx
 * @param {CanvasItem} item
 * @returns {void}
 */
const drawRect = (ctx, item) => {
  const coords = cachedCoords(item);
  if (coords.length < 4) {
    return;
  }
  const x0 = coords[0];
  const y0 = coords[1];
  const x1 = coords[2];
  const y1 = coords[3];
  const left = Math.min(x0, x1);
  const top = Math.min(y0, y1);
  const width = Math.abs(x1 - x0);
  const height = Math.abs(y1 - y0);
  const options = item.options || {};
  if (applyFillStyle(ctx, options)) {
    ctx.fillRect(left, top, width, height);
  }
  if (applyStrokeStyle(ctx, options, "#111827")) {
    ctx.strokeRect(left, top, width, height);
  }
};

/**
 * Fit an ellipse inside the bounding box defined by two coordinate pairs.
 * @param {CanvasRenderingContext2D} ctx
 * @param {CanvasItem} item
 * @returns {void}
 */
const drawOval = (ctx, item) => {
  const coords = cachedCoords(item);
  if (coords.length < 4) {
    return;
  }
  const x0 = coords[0];
  const y0 = coords[1];
  const x1 = coords[2];
  const y1 = coords[3];
  const centerX = (x0 + x1) / 2;
  const centerY = (y0 + y1) / 2;
  const radiusX = Math.abs(x1 - x0) / 2;
  const radiusY = Math.abs(y1 - y0) / 2;
  const options = item.options || {};
  ctx.beginPath();
  ctx.ellipse(centerX, centerY, radiusX, radiusY, 0, 0, Math.PI * 2);
  if (applyFillStyle(ctx, options)) {
    ctx.fill();
  }
  if (applyStrokeStyle(ctx, options, "#111827")) {
    ctx.stroke();
  }
};

/**
 * Render Tk arc, chord, or pieslice geometry using degrees and canvas radians.
 * @param {CanvasRenderingContext2D} ctx
 * @param {CanvasItem} item
 * @returns {void}
 */
const drawArc = (ctx, item) => {
  const coords = cachedCoords(item);
  if (coords.length < 4) {
    return;
  }
  const x0 = coords[0];
  const y0 = coords[1];
  const x1 = coords[2];
  const y1 = coords[3];
  const centerX = (x0 + x1) / 2;
  const centerY = (y0 + y1) / 2;
  const radiusX = Math.abs(x1 - x0) / 2;
  const radiusY = Math.abs(y1 - y0) / 2;
  if (radiusX === 0 || radiusY === 0) {
    return;
  }
  const options = item.options || {};
  const start = normalizeNumber(options.start) ?? 0;
  const extent = normalizeNumber(options.extent) ?? 90;
  const startAngle = (start * Math.PI) / 180;
  const endAngle = ((start + extent) * Math.PI) / 180;
  const anticlockwise = extent > 0;
  let style = "pieslice";
  if (options.style) {
    const candidate = String(options.style).toLowerCase();
    if (candidate === "arc" || candidate === "chord" || candidate === "pieslice") {
      style = candidate;
    }
  }
  ctx.beginPath();
  if (style === "pieslice") {
    ctx.moveTo(centerX, centerY);
  }
  ctx.ellipse(
    centerX,
    centerY,
    radiusX,
    radiusY,
    0,
    startAngle,
    endAngle,
    anticlockwise,
  );
  if (style === "chord" || style === "pieslice") {
    ctx.closePath();
  }
  if (style !== "arc") {
    if (applyFillStyle(ctx, options)) {
      ctx.fill();
    }
  }
  if (applyStrokeStyle(ctx, options, "#111827")) {
    ctx.stroke();
  }
};

/**
 * Close and optionally fill a polygon containing at least three vertices.
 * @param {CanvasRenderingContext2D} ctx
 * @param {CanvasItem} item
 * @returns {void}
 */
const drawPolygon = (ctx, item) => {
  const coords = cachedCoords(item);
  if (coords.length < 6) {
    return;
  }
  const options = item.options || {};
  ctx.beginPath();
  ctx.moveTo(coords[0], coords[1]);
  for (let index = 2; index < coords.length; index += 2) {
    ctx.lineTo(coords[index], coords[index + 1]);
  }
  ctx.closePath();
  if (applyFillStyle(ctx, options)) {
    ctx.fill();
  }
  if (applyStrokeStyle(ctx, options, "#111827")) {
    ctx.stroke();
  }
};

/**
 * Render newline-separated text with Tk anchor positioning and font line height.
 * @param {CanvasRenderingContext2D} ctx
 * @param {CanvasItem} item
 * @returns {void}
 */
const drawText = (ctx, item) => {
  const coords = cachedCoords(item);
  if (coords.length < 2) {
    return;
  }
  const options = item.options || {};
  const textValue = options.text ?? "";
  const text = String(textValue);
  if (!text) {
    return;
  }
  const { font, lineHeight } = cachedFont(options);
  const { horizontal, vertical } = resolveTextAlignment(
    options.anchor,
    options.justify,
  );
  ctx.font = font;
  ctx.textAlign = horizontal;
  ctx.textBaseline = "top";
  const lines = text.split("\n");
  const totalHeight = lineHeight * lines.length;
  let startY = coords[1];
  if (vertical === "middle") {
    startY = coords[1] - totalHeight / 2;
  } else if (vertical === "bottom") {
    startY = coords[1] - totalHeight;
  }
  ctx.fillStyle = normalizeColor(options.fill) ?? "#111827";
  lines.forEach((line, index) => {
    const y = startY + index * lineHeight;
    ctx.fillText(line, coords[0], y);
  });
};

/**
 * Draw a decoded image at its anchored position, skipping pending images.
 * @param {CanvasRenderingContext2D} ctx
 * @param {CanvasItem} item
 * @param {TkCanvasState} state
 * @returns {void}
 */
const drawImage = (ctx, item, state) => {
  const coords = cachedCoords(item);
  if (coords.length < 2) {
    return;
  }
  const options = item.options || {};
  const payload = resolveImagePayload(options.image);
  if (!payload) {
    return;
  }
  const entry = ensureImage(state, payload);
  if (!entry || !entry.loaded) {
    return;
  }
  const image = entry.image;
  const width = normalizeNumber(payload.width) ?? image.width;
  const height = normalizeNumber(payload.height) ?? image.height;
  if (!width || !height) {
    return;
  }
  const position = resolveAnchoredPosition(
    coords[0],
    coords[1],
    width,
    height,
    options.anchor,
  );
  ctx.drawImage(image, position.x, position.y, width, height);
};

/**
 * Redraw visible canvas items using the current scroll translation.
 * @param {WidgetElement} host
 * @param {TkCanvasState} state
 * @returns {void}
 */
const renderCanvas = (host, state) => {
  if (!state || !state.ctx || !state.canvas) {
    return;
  }
  const canvas = state.canvas;
  const ctx = state.ctx;
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const scrollX = Number(state.scrollX || 0);
  const scrollY = Number(state.scrollY || 0);
  ctx.save();
  ctx.translate(-scrollX, -scrollY);
  const items = Array.isArray(state.items) ? state.items : [];
  items.forEach((item) => {
    if (!item || item.options?.state === "hidden") {
      return;
    }
    switch (item.type) {
      case "line":
        drawLine(ctx, item);
        break;
      case "rectangle":
        drawRect(ctx, item);
        break;
      case "oval":
        drawOval(ctx, item);
        break;
      case "arc":
        drawArc(ctx, item);
        break;
      case "polygon":
        drawPolygon(ctx, item);
        break;
      case "text":
        drawText(ctx, item);
        break;
      case "image":
        drawImage(ctx, item, state);
        break;
      default:
        break;
    }
  });
  ctx.restore();
};

/**
 * Prefer explicit embedded-window dimensions, then its measured widget size.
 * @param {CanvasWindowEntry} entry
 * @param {CanvasItemOptions} options
 * @returns {{width: number | null, height: number | null}}
 */
const resolveWindowSize = (entry, options) => {
  let width = normalizeNumber(options.width);
  let height = normalizeNumber(options.height);
  if ((!width || !height) && entry.widget) {
    const rect = entry.widget.getBoundingClientRect();
    if (!width && rect.width) {
      width = rect.width;
    }
    if (!height && rect.height) {
      height = rect.height;
    }
  }
  return { width, height };
};

/**
 * Compute the anchored position of an embedded widget for one canvas item.
 * @param {CanvasItem} item
 * @param {{width: number | null, height: number | null}} size
 * @returns {{x: number, y: number} | null}
 */
const resolveWindowPlacement = (item, size) => {
  const coords = cachedCoords(item);
  if (coords.length < 2) {
    return null;
  }
  const options = item.options || {};
  return resolveAnchoredPosition(
    coords[0],
    coords[1],
    size.width || 0,
    size.height || 0,
    options.anchor,
  );
};

/**
 * Apply a computed placement to an embedded widget wrapper.
 * @param {CanvasWindowEntry} entry
 * @param {{x: number, y: number} | null} position
 * @param {{width: number | null, height: number | null}} size
 * @param {TkCanvasState} state
 * @returns {void}
 */
const applyWindowPlacement = (entry, position, size, state) => {
  if (!position) {
    return;
  }
  const scrollX = Number(state.scrollX || 0);
  const scrollY = Number(state.scrollY || 0);
  entry.wrapper.style.left = `${position.x - scrollX}px`;
  entry.wrapper.style.top = `${position.y - scrollY}px`;
  if (size.width) {
    entry.wrapper.style.width = `${size.width}px`;
  }
  if (size.height) {
    entry.wrapper.style.height = `${size.height}px`;
  }
};

/**
 * Reconcile embedded widget windows with their canvas item positions.
 * @param {WidgetElement} host
 * @param {TkCanvasState} state
 * @param {WidgetRegistry} [registry]
 * @returns {void}
 */
const syncCanvasWindows = (host, state, registry) => {
  const layer = state.windowLayer;
  if (!layer) {
    return;
  }
  const items = Array.isArray(state.items) ? state.items : [];
  const windows = state.windowItems || new Map();
  const active = new Set();
  /** @type {{entry: CanvasWindowEntry, item: CanvasItem, options: CanvasItemOptions}[]} */
  const placed = [];
  items.forEach((item) => {
    if (!item || item.type !== "window") {
      return;
    }
    const options = item.options || {};
    const windowId = options.window_id || options.windowId;
    if (!windowId) {
      return;
    }
    active.add(item.id);
    let entry = windows.get(item.id);
    if (!entry) {
      const wrapper = document.createElement("div");
      wrapper.style.position = "absolute";
      wrapper.style.display = "flex";
      wrapper.style.flexDirection = "column";
      wrapper.style.alignItems = "stretch";
      wrapper.style.justifyContent = "stretch";
      wrapper.style.boxSizing = "border-box";
      wrapper.style.zIndex = "1";
      wrapper.style.pointerEvents = "auto";
      wrapper.dataset.canvasWindowId = String(windowId);
      layer.appendChild(wrapper);
      entry = { wrapper, widget: null, windowId: String(windowId) };
      windows.set(item.id, entry);
    }
    let widget = entry.widget;
    if (!widget && registry) {
      widget = registry.get(String(windowId)) || null;
    }
    if (!widget) {
      const candidate = document.querySelector(
        `[data-widget-id="${CSS.escape(String(windowId))}"]`,
      );
      widget = candidate instanceof HTMLElement ? candidate : null;
    }
    if (widget && widget !== entry.widget) {
      entry.wrapper.appendChild(widget);
      entry.widget = widget;
    }
    if (entry.widget) {
      if (options.width) {
        entry.widget.style.width = "100%";
      }
      if (options.height) {
        entry.widget.style.height = "100%";
      }
    } else if (!state.pendingWindowSync) {
      state.pendingWindowSync = true;
      window.requestAnimationFrame(() => {
        state.pendingWindowSync = false;
        syncCanvasWindows(host, state, registry);
      });
    }
    placed.push({ entry, item, options });
  });
  // Read every window size before writing any placement styles so window
  // synchronization cannot force a reflow per item.
  const sizes = placed.map(({ entry, options }) => resolveWindowSize(entry, options));
  placed.forEach(({ entry, item }, index) => {
    applyWindowPlacement(
      entry,
      resolveWindowPlacement(item, sizes[index]),
      sizes[index],
      state,
    );
  });
  for (const [itemId, entry] of windows.entries()) {
    if (!active.has(itemId)) {
      entry.wrapper.remove();
      windows.delete(itemId);
    }
  }
  state.windowItems = windows;
  layer.style.pointerEvents = windows.size ? "auto" : "none";
};

/**
 * Match backing pixels to host CSS dimensions and report a changed surface.
 * @param {WidgetElement} host
 * @param {TkCanvasState} state
 * @returns {boolean}
 */
const resizeCanvas = (host, state) => {
  const canvas = state.canvas;
  const rect = host.getBoundingClientRect();
  if (!rect.width || !rect.height) {
    return false;
  }
  const width = Math.max(1, Math.round(rect.width));
  const height = Math.max(1, Math.round(rect.height));
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
    return true;
  }
  return false;
};

/**
 * Reuse drawing resources, initializing them on first access.
 * @param {WidgetElement} element
 * @returns {TkCanvasState}
 */
const getCanvasState = (element) => {
  const cached = canvasStates.get(element);
  if (cached) {
    return cached;
  }
  const host = element;
  let canvas =
    element instanceof HTMLCanvasElement
      ? element
      : element.tkvCanvasElement || element.querySelector("canvas");
  let layer = element.tkvCanvasLayer || null;
  if (element.tagName !== "CANVAS") {
    if (!canvas) {
      canvas = document.createElement("canvas");
      canvas.style.display = "block";
      canvas.style.width = "100%";
      canvas.style.height = "100%";
      element.appendChild(canvas);
    }
    if (!element.style.position) {
      element.style.position = "relative";
    }
    if (!element.style.overflow) {
      element.style.overflow = "hidden";
    }
    layer = element.tkvCanvasLayer || element.querySelector(".tkv-canvas-layer");
    if (!layer) {
      layer = document.createElement("div");
      layer.classList.add("tkv-canvas-layer");
      layer.style.position = "absolute";
      layer.style.inset = "0";
      layer.style.pointerEvents = "none";
      layer.style.overflow = "hidden";
      element.appendChild(layer);
    }
  }
  if (!canvas) {
    throw new Error("Canvas widget has no drawing surface");
  }
  const ctx = canvas.getContext("2d");
  /** @type {TkCanvasState} */
  const state = {
    host,
    canvas,
    ctx,
    items: [],
    scrollX: 0,
    scrollY: 0,
    scrollRegion: null,
    imageCache: new Map(),
    windowItems: new Map(),
    windowLayer: layer,
  };
  const observer = new ResizeObserver(() => {
    const resized = resizeCanvas(host, state);
    if (resized) {
      renderCanvas(host, state);
      syncCanvasWindows(host, state);
    }
  });
  observer.observe(host);
  host.tkvCanvasObserver = observer;
  host.tkvCanvasElement = canvas;
  if (layer) host.tkvCanvasLayer = layer;
  host.tkvCanvasState = state;
  canvasStates.set(element, state);
  return state;
};

/**
 * Create layered drawing and embedded-widget surfaces.
 * @returns {CanvasElement}
 */
export const createCanvasElement = () => {
  /** @type {CanvasElement} */
  const host = document.createElement("div");
  host.style.display = "block";
  host.style.position = "relative";
  host.style.width = "100%";
  host.style.height = "100%";
  host.style.overflow = "hidden";
  host.tabIndex = 0;
  const canvas = document.createElement("canvas");
  canvas.style.display = "block";
  canvas.style.width = "100%";
  canvas.style.height = "100%";
  const layer = document.createElement("div");
  layer.classList.add("tkv-canvas-layer");
  layer.style.position = "absolute";
  layer.style.inset = "0";
  layer.style.pointerEvents = "none";
  layer.style.overflow = "hidden";
  host.appendChild(canvas);
  host.appendChild(layer);
  host.tkvCanvasElement = canvas;
  host.tkvCanvasLayer = layer;
  getCanvasState(host);
  return host;
};

/**
 * Update canvas items and scrolling, keeping embedded widget windows aligned.
 * @param {CanvasElement} element
 * @param {WidgetProps} props
 * @param {Map<string, HTMLElement>} registry
 * @returns {void}
 */
export const applyCanvasProps = (element, props, registry) => {
  if (!element.classList.contains("tkv-canvas")) {
    return;
  }
  const state = getCanvasState(element);
  if (props.background !== undefined) {
    element.style.background = props.background ?? "";
  }
  if (props.highlightthickness !== undefined) {
    const thickness = normalizeNumber(props.highlightthickness) ?? 0;
    element.style.outline =
      thickness > 0 ? `${thickness}px solid var(--tkv-frame-border)` : "";
  }
  if (props.canvas_items !== undefined) {
    state.items = Array.isArray(props.canvas_items) ? props.canvas_items : [];
  }
  if (props.scrollregion !== undefined) {
    if (Array.isArray(props.scrollregion) && props.scrollregion.length >= 4) {
      state.scrollRegion = props.scrollregion.slice(0, 4).map((value) => Number(value));
    } else {
      state.scrollRegion = null;
    }
  }
  if (props.scroll_x !== undefined) {
    state.scrollX = normalizeNumber(props.scroll_x) ?? 0;
  }
  if (props.scroll_y !== undefined) {
    state.scrollY = normalizeNumber(props.scroll_y) ?? 0;
  }
  const resized = resizeCanvas(element, state);
  if (
    props.canvas_items !== undefined ||
    props.scroll_x !== undefined ||
    props.scroll_y !== undefined ||
    props.scrollregion !== undefined ||
    resized
  ) {
    renderCanvas(element, state);
    syncCanvasWindows(element, state, registry);
  }
};
