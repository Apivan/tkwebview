/// <reference path="./typedef.d.ts" />

/**
 * Choose Tk-compatible character units for text widgets, pixels otherwise.
 * @param {Element} element - Widget whose dimensions will be styled.
 * @returns {{width: "ch" | "px", height: "em" | "px"}}
 */
export const resolveSizeUnits = (element) => {
  const tag = element.tagName;
  if (
    tag === "SPAN" ||
    tag === "INPUT" ||
    tag === "TEXTAREA" ||
    tag === "BUTTON" ||
    tag === "LABEL" ||
    tag === "SELECT" ||
    tag === "SUMMARY"
  ) {
    return { width: "ch", height: "em" };
  }
  return { width: "px", height: "px" };
};

/**
 * Find the caption node without replacing a container's widget children. Fieldsets and
 * details elements may have no caption yet.
 * @param {Element} element
 * @returns {Element | null}
 */
export const resolveTextTarget = (element) => {
  const richText = element.querySelector(".tkv-text");
  if (richText) {
    return richText;
  }
  if (element.tagName === "FIELDSET") {
    return element.querySelector("legend");
  }
  if (element.tagName === "DETAILS") {
    return element.querySelector("summary");
  }
  return element.querySelector("span") || element;
};

/**
 * Convert a Tk style name to a single CSS class, or null when unset.
 * @param {unknown} style
 * @returns {string | null}
 */
export const normalizeStyleClass = (style) => {
  if (style === undefined || style === null) {
    return null;
  }
  const value = String(style).trim();
  if (!value) {
    return null;
  }
  return value.split(".").join("_dot_");
};

/**
 * Normalize a grid uniform-group identifier, preserving numeric identifiers.
 * @param {unknown} value
 * @returns {string | null}
 */
export const normalizeUniform = (value) => {
  if (value === undefined || value === null) {
    return null;
  }
  const trimmed = String(value).trim();
  return trimmed ? trimmed : null;
};

/**
 * Coerce bridge numeric values without allowing NaN or infinities into CSS.
 * @param {unknown} value
 * @returns {number | null} Null for missing or non-finite values.
 */
export const resolveFiniteNumber = (value) => {
  if (value === undefined || value === null) {
    return null;
  }
  const numeric = Number(value);
  return Number.isFinite(numeric) ? numeric : null;
};

/**
 * Convert padding to numbers without expanding scalar or shorthand values.
 * @param {PaddingValue | undefined} value
 * @returns {number[] | null}
 */
export const resolvePadding = (value) => {
  if (value === undefined || value === null) {
    return null;
  }
  if (Array.isArray(value)) {
    return value.map((item) => Number(item));
  }
  return [Number(value)];
};

/**
 * Expand scalar spacing to a start/end pair; retain supplied array lengths.
 * @param {SpacingValue | number[] | undefined} value
 * @returns {number[] | null}
 */
export const resolveSpacing = (value) => {
  if (value === undefined || value === null) {
    return null;
  }
  if (Array.isArray(value)) {
    return value.map((item) => Number(item));
  }
  return [Number(value), Number(value)];
};

/**
 * Apply external Tk padding as CSS margins, leaving unset spacing unchanged. A two-
 * value array is asymmetric; other array lengths use the first value.
 * @param {HTMLElement} element
 * @param {SpacingValue | number[] | undefined} padding
 * @param {"x" | "y"} axis
 * @returns {void}
 */
export const applyPadding = (element, padding, axis) => {
  const values = resolveSpacing(padding);
  if (!values) {
    return;
  }
  const [start, end] = values.length === 2 ? values : [values[0], values[0]];
  if (axis === "x") {
    element.style.marginLeft = `${start}px`;
    element.style.marginRight = `${end}px`;
  }
  if (axis === "y") {
    element.style.marginTop = `${start}px`;
    element.style.marginBottom = `${end}px`;
  }
};
