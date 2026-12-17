/// <reference path="./typedef.d.ts" />

import { applyPadding, resolveSpacing } from "./utility.js";

/** @type {WeakMap<HTMLElement, PackLayout>} */
const packLayouts = new WeakMap();
/** @type {WeakMap<HTMLElement, HTMLDivElement>} */
const packLayoutRoots = new WeakMap();
/** @type {WeakMap<HTMLElement, HTMLDivElement>} */
const packWrappers = new WeakMap();
/** @type {readonly PackAreaName[]} */
const packAreaNames = ["top", "bottom", "left", "right", "center"];

/**
 * Apply Tk internal padding without overwriting the other axis.
 * @param {HTMLElement} element
 * @param {SpacingValue | undefined} padding
 * @param {"x" | "y"} axis
 * @returns {void}
 */
const applyInternalPadding = (element, padding, axis) => {
  const values = resolveSpacing(padding);
  if (!values) {
    return;
  }
  const [start, end] = values.length === 2 ? values : [values[0], values[0]];
  if (axis === "x") {
    element.style.paddingLeft = `${start}px`;
    element.style.paddingRight = `${end}px`;
  } else if (axis === "y") {
    element.style.paddingTop = `${start}px`;
    element.style.paddingBottom = `${end}px`;
  }
};

/**
 * Recognize Tk center-anchor aliases without coercing arbitrary values.
 * @param {unknown} anchor
 * @returns {boolean}
 */
const isCenterAnchor = (anchor) => {
  if (typeof anchor !== "string") {
    return false;
  }
  const value = anchor.toLowerCase().trim();
  return value === "center" || value === "c";
};

/**
 * Translate Tk compass anchors into wrapper flex alignment.
 * @param {HTMLElement} wrapper
 * @param {unknown} anchor
 * @returns {void}
 */
const applyAnchorToWrapper = (wrapper, anchor) => {
  let value = typeof anchor === "string" ? anchor.toLowerCase().trim() : "";
  if (value === "center" || value === "c") {
    value = "";
  }

  const hasN = value.includes("n");
  const hasS = value.includes("s");
  const hasE = value.includes("e");
  const hasW = value.includes("w");

  let alignItems;
  let justifyContent;

  if (hasN && hasS) {
    alignItems = "stretch";
  } else if (hasW) {
    alignItems = "flex-start";
  } else if (hasE) {
    alignItems = "flex-end";
  } else {
    alignItems = "center";
  }

  if (hasE && hasW) {
    justifyContent = "stretch";
  } else if (hasN) {
    justifyContent = "flex-start";
  } else if (hasS) {
    justifyContent = "flex-end";
  } else {
    justifyContent = "center";
  }

  wrapper.style.alignItems = alignItems;
  wrapper.style.justifyContent = justifyContent;
};

/** Grid slot and insertion direction for each Tk pack side. */
const packAreaConfigs = {
  top: {
    row: "1",
    column: "1 / -1",
    direction: "column",
  },
  bottom: {
    row: "3",
    column: "1 / -1",
    direction: "column-reverse",
  },
  left: {
    row: "2",
    column: "1",
    direction: "row",
  },
  center: {
    row: "2",
    column: "2",
    direction: "column",
  },
  right: {
    row: "2",
    column: "3",
    direction: "row-reverse",
  },
};

/**
 * Describe the grid slot and insertion direction of a Tk pack side.
 * @param {PackAreaName} name
 * @returns {PackAreaConfig}
 */
const resolvePackAreaConfig = (name) => {
  return packAreaConfigs[name] || packAreaConfigs.top;
};

/**
 * Choose flex for one-axis packing and grid for mixed pack sides.
 * @param {PackLayout | null} layout
 * @returns {"grid" | "row" | "column" | null}
 */
const resolvePackLayoutMode = (layout) => {
  if (!layout) {
    return null;
  }

  const hasTopArea = Boolean(layout.areas.top);
  const hasBottomArea = Boolean(layout.areas.bottom);
  const hasLeftArea = Boolean(layout.areas.left);
  const hasRightArea = Boolean(layout.areas.right);

  const hasVerticalAreas = hasTopArea || hasBottomArea;
  const hasHorizontalAreas = hasLeftArea || hasRightArea;

  if (hasVerticalAreas && hasHorizontalAreas) {
    return "grid";
  }

  if (hasHorizontalAreas) {
    return "row";
  }

  if (hasVerticalAreas) {
    return "column";
  }

  return null;
};

/**
 * Propagate child expansion and fill requirements to their shared area.
 * @param {HTMLElement | null} area
 * @returns {boolean}
 */
const updatePackAreaState = (area) => {
  if (!area) {
    return false;
  }

  let hasExpand = false;
  let hasFillBothExpand = false;

  for (const child of area.children) {
    if (!(child instanceof HTMLElement)) continue;
    const dataset = child.dataset;
    if (!dataset || dataset.tkvPackExpand !== "1") {
      continue;
    }
    hasExpand = true;
    if (dataset.tkvPackFill === "both") {
      hasFillBothExpand = true;
      break;
    }
  }

  if (hasExpand) {
    area.dataset.tkvPackExpand = "1";
  } else {
    delete area.dataset.tkvPackExpand;
  }

  if (hasFillBothExpand) {
    area.dataset.tkvPackFillBoth = "1";
  } else {
    delete area.dataset.tkvPackFillBoth;
  }

  area.style.flexGrow = hasExpand ? "1" : "0";
  area.style.flexShrink = hasExpand ? "1" : "0";

  const parent = area.parentElement;
  if (parent && parent.classList.contains("tkv-pack-root")) {
    area.style.width = hasFillBothExpand ? "100%" : "";
    area.style.height = hasFillBothExpand ? "100%" : "";
  }

  return hasExpand;
};

/**
 * Remove layout-mode margins before recomputing pack-area placement.
 * @param {PackLayout | null} layout
 * @returns {void}
 */
const clearPackAreaMargins = (layout) => {
  if (!layout) {
    return;
  }

  Object.values(layout.areas).forEach((area) => {
    area.style.marginTop = "";
    area.style.marginBottom = "";
    area.style.marginLeft = "";
    area.style.marginRight = "";
  });
};

/**
 * Configure the shared host for simultaneous horizontal and vertical sides.
 * @param {PackLayout} layout
 * @returns {void}
 */
const applyPackGridLayout = (layout) => {
  const host = layout.parent;
  host.style.display = "grid";
  host.style.flexDirection = "";
  host.style.justifyContent = "";
  host.style.alignItems = "";
  host.style.justifyItems = "";

  if (!host.classList.contains("tkv-pack-root")) {
    host.style.gridTemplateRows = "auto 1fr auto";
    host.style.gridTemplateColumns = "auto 1fr auto";
    host.style.alignItems = "stretch";
    host.style.justifyItems = "stretch";
  } else {
    host.style.gridTemplateRows = "";
    host.style.gridTemplateColumns = "";
  }

  clearPackAreaMargins(layout);
};

/**
 * Re-append pack areas in the desired order, skipping moves when they are
 * already positioned so repeated pack calls do not detach live content
 * (reinsertion would blur any focused descendant).
 * @param {HTMLElement} host
 * @param {(HTMLDivElement | undefined)[]} areas
 * @returns {void}
 */
const placePackAreasInOrder = (host, areas) => {
  const desired = /** @type {HTMLDivElement[]} */ (
    areas.filter((area) => area !== undefined)
  );
  if (!desired.length) {
    return;
  }
  const current = Array.from(host.children).filter((child) =>
    desired.includes(/** @type {HTMLDivElement} */ (child)),
  );
  const alreadyOrdered =
    current.length === desired.length &&
    desired.every((area, index) => current[index] === area);
  if (alreadyOrdered) {
    return;
  }
  desired.forEach((area) => {
    host.appendChild(area);
  });
};

/**
 * Order pack areas along one axis and push non-expanding trailing sides.
 * @param {PackLayout} layout
 * @param {"row" | "column"} direction
 * @returns {void}
 */
const applyPackFlexLayout = (layout, direction) => {
  const host = layout.parent;
  host.style.display = "flex";
  host.style.flexDirection = direction;
  host.style.alignItems = "stretch";
  host.style.justifyContent = "flex-start";
  host.style.gridTemplateRows = "";
  host.style.gridTemplateColumns = "";
  host.style.justifyItems = "";

  if (direction === "row") {
    placePackAreasInOrder(host, [
      layout.areas.left,
      layout.areas.center,
      layout.areas.right,
    ]);
  } else if (direction === "column") {
    placePackAreasInOrder(host, [
      layout.areas.top,
      layout.areas.center,
      layout.areas.bottom,
    ]);
  }

  clearPackAreaMargins(layout);

  if (direction === "row") {
    const rightArea = layout.areas.right;
    if (rightArea && rightArea.dataset.tkvPackExpand !== "1") {
      rightArea.style.marginLeft = "auto";
    }
  } else if (direction === "column") {
    const bottomArea = layout.areas.bottom;
    if (bottomArea && bottomArea.dataset.tkvPackExpand !== "1") {
      bottomArea.style.marginTop = "auto";
    }
  }
};

/**
 * Recompute the host layout after pack areas are added or reclaimed.
 * @param {PackLayout} layout
 * @returns {void}
 */
const updatePackLayoutMode = (layout) => {
  const mode = resolvePackLayoutMode(layout);
  if (!mode) {
    return;
  }
  layout.mode = mode;

  if (mode === "grid") {
    applyPackGridLayout(layout);
  } else if (mode === "row") {
    applyPackFlexLayout(layout, "row");
  } else if (mode === "column") {
    applyPackFlexLayout(layout, "column");
  }
};

/**
 * Create a side container with Tk-compatible ordering and alignment.
 * @param {HTMLElement} parent
 * @param {PackAreaName} name
 * @returns {HTMLDivElement}
 */
const createPackArea = (parent, name) => {
  const area = document.createElement("div");
  area.dataset.tkvPackArea = name;
  area.classList.add("tkv-pack-area", `tkv-pack-${name}`);
  area.style.display = "flex";

  const config = resolvePackAreaConfig(name);
  area.style.flexDirection = config.direction;
  area.style.gridRow = config.row;
  area.style.gridColumn = config.column;
  area.style.alignItems = "stretch";
  area.style.justifyContent = "flex-start";

  parent.appendChild(area);
  return area;
};

/**
 * Adjust a side area span for expanding or filling child widgets.
 * @param {HTMLElement} area
 * @param {PackAreaName} name
 * @param {PackProps} props
 * @returns {void}
 */
const applyPackAreaPlacement = (area, name, props) => {
  const config = resolvePackAreaConfig(name);
  const fillValue = props && props.fill ? String(props.fill).toLowerCase() : "";
  const expand = Boolean(props && props.expand);

  const columnSpan = fillValue === "y" || fillValue === "both";

  if (expand) {
    area.dataset.tkvPackRowSpan = "full";
  } else {
    delete area.dataset.tkvPackRowSpan;
  }

  if (expand && columnSpan) {
    area.dataset.tkvPackColumnSpan = "full";
  } else {
    delete area.dataset.tkvPackColumnSpan;
  }

  const row = area.dataset.tkvPackRowSpan === "full" ? "1 / -1" : config.row;
  const column = area.dataset.tkvPackColumnSpan === "full" ? "1 / -1" : config.column;

  area.style.gridRow = row;
  area.style.gridColumn = column;
};

/**
 * Reuse a dedicated pack root without replacing the parent widget host.
 * @param {HTMLElement} parent
 * @returns {HTMLElement}
 */
const resolvePackHost = (parent) => {
  const existingRoot = packLayoutRoots.get(parent);
  if (existingRoot) {
    return existingRoot;
  }
  if (parent.dataset && parent.dataset.tkvLayoutManager === "pack") {
    return parent;
  }
  const packRoot = document.createElement("div");
  packRoot.classList.add("tkv-pack-root");
  parent.appendChild(packRoot);
  packLayoutRoots.set(parent, packRoot);
  return packRoot;
};

/**
 * Cache a pack layout for the resolved host using weak references.
 * @param {HTMLElement} parent
 * @returns {PackLayout}
 */
const ensurePackLayout = (parent) => {
  const host = resolvePackHost(parent);
  let layout = packLayouts.get(host);
  if (layout) {
    return layout;
  }

  if (!host.classList.contains("tkv-pack-root")) {
    host.style.display = "grid";
    host.style.gridTemplateRows = "auto 1fr auto";
    host.style.gridTemplateColumns = "auto 1fr auto";
    host.style.alignItems = "stretch";
    host.style.justifyItems = "stretch";
  }

  layout = { parent: host, areas: {} };
  packLayouts.set(host, layout);
  return layout;
};

/**
 * Reuse a side area and refresh its placement for the current pack options.
 * @param {PackLayout} layout
 * @param {PackAreaName} name
 * @param {PackProps} props
 * @returns {HTMLDivElement}
 */
const getPackArea = (layout, name, props) => {
  const existing = layout.areas[name];
  if (existing) {
    applyPackAreaPlacement(existing, name, props);
    return existing;
  }
  const area = createPackArea(layout.parent, name);
  applyPackAreaPlacement(area, name, props);
  layout.areas[name] = area;
  return area;
};

/**
 * Reclaim empty side containers and recompute the remaining layout mode.
 * @param {HTMLElement | null} area
 * @returns {void}
 */
const cleanupPackArea = (area) => {
  if (!area) {
    return;
  }
  if (area.childElementCount > 0) {
    updatePackAreaState(area);
    return;
  }
  const parent = area.parentElement;
  /** @type {PackLayout | null | undefined} */
  let layout = null;
  if (parent) {
    layout = packLayouts.get(parent);
    if (layout) {
      for (const name of packAreaNames) {
        if (layout.areas[name] === area) delete layout.areas[name];
      }
    }
  }
  area.remove();
  if (layout) {
    updatePackLayoutMode(layout);
  }
};

/**
 * Reuse a widget wrapper so repeated pack calls move rather than clone it.
 * @param {HTMLElement} element
 * @returns {HTMLDivElement}
 */
const getPackWrapper = (element) => {
  let wrapper = packWrappers.get(element);
  if (wrapper) {
    return wrapper;
  }
  wrapper = document.createElement("div");
  wrapper.classList.add("tkv-pack-wrapper");
  wrapper.style.display = "flex";
  wrapper.style.flexDirection = "column";
  wrapper.style.minWidth = "0";
  wrapper.style.minHeight = "0";
  wrapper.appendChild(element);
  packWrappers.set(element, wrapper);
  return wrapper;
};

/**
 * Locate an ordering sibling without interpolating an unescaped CSS selector.
 * @param {string | null | undefined} id
 * @returns {HTMLElement | null}
 */
const resolveWidgetById = (id) => {
  if (!id) {
    return null;
  }
  const raw = String(id);
  const escaped =
    typeof CSS !== "undefined" && CSS.escape
      ? CSS.escape(raw)
      : raw.replace(/"/g, '\\"');
  const element = document.querySelector(`[data-widget-id="${escaped}"]`);
  return element instanceof HTMLElement ? element : null;
};

/**
 * Honor before/after ordering and reclaim an emptied previous side area.
 * @param {HTMLElement} wrapper
 * @param {HTMLElement} area
 * @param {string | null | undefined} beforeId
 * @param {string | null | undefined} afterId
 * @returns {void}
 */
const insertPackWrapper = (wrapper, area, beforeId, afterId) => {
  const previousParent = wrapper.parentElement;
  const beforeElement = beforeId ? resolveWidgetById(beforeId) : null;
  const afterElement = afterId ? resolveWidgetById(afterId) : null;
  const beforeWrapper = beforeElement ? packWrappers.get(beforeElement) : null;
  const afterWrapper = afterElement ? packWrappers.get(afterElement) : null;

  if (beforeWrapper && beforeWrapper.parentElement === area) {
    area.insertBefore(wrapper, beforeWrapper);
  } else if (afterWrapper && afterWrapper.parentElement === area) {
    area.insertBefore(wrapper, afterWrapper.nextSibling);
  } else {
    area.appendChild(wrapper);
  }

  if (
    previousParent &&
    previousParent !== area &&
    previousParent.classList.contains("tkv-pack-area")
  ) {
    updatePackAreaState(previousParent);
    cleanupPackArea(previousParent);
  }
};

/**
 * Apply fill, expansion, anchor, and padding without duplicating wrappers.
 * @param {HTMLElement} wrapper
 * @param {HTMLElement} element
 * @param {PackProps} props
 * @param {"column" | "row"} axis
 * @returns {void}
 */
const applyPackProps = (wrapper, element, props, axis) => {
  const fillValue = props && props.fill ? String(props.fill).toLowerCase() : null;

  let normalizedFill = null;
  if (fillValue === "x" || fillValue === "y" || fillValue === "both") {
    normalizedFill = fillValue;
  }

  const expand = Boolean(props && props.expand);

  if (expand) {
    wrapper.dataset.tkvPackExpand = "1";
  } else {
    delete wrapper.dataset.tkvPackExpand;
  }

  if (normalizedFill) {
    wrapper.dataset.tkvPackFill = normalizedFill;
  } else {
    delete wrapper.dataset.tkvPackFill;
  }

  wrapper.style.flexGrow = expand ? "1" : "0";
  wrapper.style.flexShrink = expand ? "1" : "0";
  wrapper.style.flexBasis = "auto";
  wrapper.style.alignSelf = "";
  element.style.width = "";
  element.style.height = "";

  applyAnchorToWrapper(wrapper, props ? props.anchor : null);

  if (props && isCenterAnchor(props.anchor)) {
    element.style.margin = "auto";
  } else {
    element.style.margin = "";
  }

  const fillX = normalizedFill === "x" || normalizedFill === "both";
  const fillY = normalizedFill === "y" || normalizedFill === "both";

  if (fillX) {
    wrapper.style.alignItems = "stretch";
    element.style.width = "100%";
  }

  if (fillY) {
    wrapper.style.justifyContent = "stretch";
    element.style.height = "100%";
  }

  if (axis === "column" && fillX) {
    wrapper.style.alignSelf = "stretch";
  }

  if (axis === "row" && fillY) {
    wrapper.style.alignSelf = "stretch";
  }

  if (props) {
    applyPadding(wrapper, props.padx, "x");
    applyPadding(wrapper, props.pady, "y");
    applyInternalPadding(element, props.ipadx, "x");
    applyInternalPadding(element, props.ipady, "y");
  }
};

/**
 * Recover the logical parent through an existing pack wrapper/root chain.
 * @param {HTMLElement} element
 * @returns {HTMLElement | null}
 */
const resolvePackParent = (element) => {
  const wrapper = packWrappers.get(element);
  if (wrapper) {
    const area = wrapper.parentElement;
    const host = area ? area.parentElement : null;
    if (host) {
      if (host.classList.contains("tkv-pack-root")) {
        return host.parentElement || null;
      }
      return host;
    }
    return null;
  }
  return element.parentElement;
};

/**
 * Pack a widget into a side area, preserving before/after sibling ordering. Existing
 * wrappers are reused so repeated layout commands move, not clone.
 * @param {HTMLElement | null} element
 * @param {PackProps | null} props
 * @returns {void}
 */
export const applyPackLayout = (element, props) => {
  if (!element) {
    return;
  }
  const parent = resolvePackParent(element);
  if (!parent) {
    return;
  }
  const resolvedProps = props || {};
  const sideValue = resolvedProps.side
    ? String(resolvedProps.side).toLowerCase()
    : "top";

  /** @type {PackAreaName} */
  let side;
  if (
    sideValue === "bottom" ||
    sideValue === "left" ||
    sideValue === "right" ||
    sideValue === "top"
  ) {
    side = sideValue;
  } else {
    side = "top";
  }

  const layout = ensurePackLayout(parent);
  if (!layout) {
    return;
  }

  const area = getPackArea(layout, side, resolvedProps);

  /** @type {"row" | "column"} */
  let axis;
  if (side === "left" || side === "right") {
    axis = "row";
  } else {
    axis = "column";
  }

  const wrapper = getPackWrapper(element);
  insertPackWrapper(wrapper, area, resolvedProps.before, resolvedProps.after);
  applyPackProps(wrapper, element, resolvedProps, axis);
  updatePackAreaState(area);
  updatePackLayoutMode(layout);
};

/**
 * Remove a packed widget and reclaim any now-empty wrapper/side area.
 * @param {HTMLElement | null} element
 * @returns {boolean} Whether this widget had a pack wrapper to remove.
 */
export const removePackedElement = (element) => {
  if (!element) {
    return false;
  }
  const wrapper = packWrappers.get(element);
  if (!wrapper) {
    return false;
  }
  const area = wrapper.parentElement;
  wrapper.remove();
  packWrappers.delete(element);
  if (area) {
    updatePackAreaState(area);
  }
  cleanupPackArea(area);
  return true;
};
