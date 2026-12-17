/// <reference path="./typedef.d.ts" />

import { applyPadding, normalizeUniform } from "./utility.js";

/** @type {WeakMap<HTMLElement, GridConfig>} */
const gridConfigs = new WeakMap();

/**
 * Decode compass directions and determine which grid axes stretch.
 * @param {unknown} sticky
 * @returns {StickyFlags}
 */
const resolveStickyFlags = (sticky) => {
  const value = typeof sticky === "string" ? sticky.toLowerCase() : "";
  const hasN = value.includes("n");
  const hasS = value.includes("s");
  const hasE = value.includes("e");
  const hasW = value.includes("w");
  return {
    hasN,
    hasS,
    hasE,
    hasW,
    stretchX: hasE && hasW,
    stretchY: hasN && hasS,
  };
};

/**
 * Map Tk compass flags to CSS grid self-alignment on both axes.
 * @param {HTMLElement} element
 * @param {unknown} sticky
 * @returns {void}
 */
const applySticky = (element, sticky) => {
  const { hasN, hasS, hasE, hasW } = resolveStickyFlags(sticky);
  let alignSelf = "center";
  if (hasN && hasS) {
    alignSelf = "stretch";
  } else if (hasN) {
    alignSelf = "start";
  } else if (hasS) {
    alignSelf = "end";
  }
  let justifySelf = "center";
  if (hasE && hasW) {
    justifySelf = "stretch";
  } else if (hasW) {
    justifySelf = "start";
  } else if (hasE) {
    justifySelf = "end";
  }
  element.style.alignSelf = alignSelf;
  element.style.justifySelf = justifySelf;
};

/**
 * Release propagated dimensions on axes stretched by grid sticky flags.
 * @param {HTMLElement | null} element
 * @param {string | null} [sticky] Defaults to the widget's stored sticky value.
 * @returns {void}
 */
export const applyGridSizing = (element, sticky) => {
  if (!element || element.dataset.tkvLayoutManager !== "grid") {
    return;
  }
  const stickyValue =
    sticky !== undefined ? sticky : element.dataset.tkvGridSticky || "";
  const { stretchX, stretchY } = resolveStickyFlags(stickyValue);
  if (stretchX && element.dataset.tkvPropagateWidth && element.style.width) {
    element.style.width = "";
  }
  if (stretchY && element.dataset.tkvPropagateHeight && element.style.height) {
    element.style.height = "";
  }
};

/**
 * Build one CSS grid track, preserving fixed minima and weighted expansion.
 * @param {GridTrackConfig | undefined} entry
 * @returns {string}
 */
const resolveGridTrack = (entry) => {
  if (!entry) {
    return "auto";
  }
  const minsize = entry.minsize;
  const weight = entry.weight;
  const hasWeight = Number.isFinite(weight) && weight > 0;
  const uniform = normalizeUniform(entry.uniform);
  if (uniform && uniform.toLowerCase() === "app") {
    if (hasWeight) {
      if (minsize > 0) {
        return `minmax(${minsize}px, ${weight}fr)`;
      }
      return `${weight}fr`;
    }
    if (minsize > 0) {
      return `minmax(${minsize}px, 1fr)`;
    }
    return "1fr";
  }
  if (hasWeight) {
    if (minsize > 0) {
      return `minmax(${minsize}px, ${weight}fr)`;
    }
    return `${weight}fr`;
  }
  if (minsize > 0) {
    return `minmax(${minsize}px, auto)`;
  }
  return "auto";
};

/**
 * Build sparse tracks and equalize members of each Tk uniform group.
 * @param {GridTrackConfig[]} entries
 * @returns {string}
 */
const buildGridTemplate = (entries) => {
  if (!entries.length) {
    return "";
  }
  const tracks = [];
  for (let index = 0; index < entries.length; index += 1) {
    tracks.push(resolveGridTrack(entries[index]));
  }
  return tracks.join(" ");
};

/**
 * Rebuild row and column templates after a track configuration changes.
 * @param {HTMLElement} element
 * @param {GridConfig} config
 * @returns {void}
 */
const applyGridTemplate = (element, config) => {
  element.style.display = "grid";
  const rowTemplate = buildGridTemplate(config.rows);
  const columnTemplate = buildGridTemplate(config.columns);
  if (rowTemplate) {
    element.style.gridTemplateRows = rowTemplate;
  }
  if (columnTemplate) {
    element.style.gridTemplateColumns = columnTemplate;
  }
};

/**
 * Normalize row/column aliases, rejecting unsupported grid axes.
 * @param {unknown} axis
 * @returns {"row" | "column" | null}
 */
const resolveAxis = (axis) => {
  if (axis === "row") {
    return "row";
  }
  if (axis === "column") {
    return "column";
  }
  return null;
};

/**
 * Reuse per-parent track configuration without retaining destroyed elements.
 * @param {HTMLElement} element
 * @returns {GridConfig}
 */
const ensureGridConfig = (element) => {
  let config = gridConfigs.get(element);
  if (!config) {
    config = { rows: [], columns: [] };
    gridConfigs.set(element, config);
  }
  return config;
};

/**
 * Update one grid track; ignore invalid axes and non-integer indices.
 * @param {HTMLElement | null} element
 * @param {Pick<GridConfigMessage, "axis" | "index" | "weight" | "minsize" | "uniform"> | null} payload
 * @returns {void}
 */
export const applyGridConfig = (element, payload) => {
  if (!element || !payload) {
    return;
  }
  const axis = resolveAxis(payload.axis);
  if (!axis) {
    return;
  }
  const index = Number(payload.index);
  if (!Number.isInteger(index) || index < 0) {
    return;
  }
  const config = ensureGridConfig(element);
  const target = axis === "row" ? config.rows : config.columns;
  target[index] = {
    weight: payload.weight ?? 0,
    minsize: payload.minsize ?? 0,
    uniform: normalizeUniform(payload.uniform),
  };
  applyGridTemplate(element, config);
};

/**
 * Place a widget in its parent's CSS grid using Tk's zero-based coordinates.
 * @param {HTMLElement | null} element
 * @param {GridProps | null} props
 * @returns {void}
 */
export const applyGridLayout = (element, props) => {
  if (!element) {
    return;
  }
  const parent = element.parentElement;
  if (parent) {
    parent.style.display = "grid";
  }
  if (!props) {
    return;
  }
  const row = props.row || 0;
  const column = props.column || 0;
  const rowSpan = props.rowspan || 1;
  const columnSpan = props.columnspan || 1;
  element.style.gridRow = `${row + 1} / span ${rowSpan}`;
  element.style.gridColumn = `${column + 1} / span ${columnSpan}`;
  applyPadding(element, props.padx, "x");
  applyPadding(element, props.pady, "y");
  const stickyValue = props.sticky ?? "";
  element.dataset.tkvGridSticky = String(stickyValue);
  applySticky(element, stickyValue);
  applyGridSizing(element, stickyValue);
};
