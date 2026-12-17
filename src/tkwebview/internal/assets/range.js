/// <reference path="./typedef.d.ts" />

import { resolveFiniteNumber } from "./utility.js";

/**
 * Narrow native range inputs before reading bounds or inversion metadata.
 * @param {HTMLElement} element
 * @returns {element is HTMLInputElement}
 */
const isRangeElement = (element) =>
  element instanceof HTMLInputElement && element.type === "range";

/**
 * Preserve original inverted Tk bounds while normalizing native slider limits.
 * @param {HTMLElement} element
 * @param {number | null} min
 * @param {number | null} max
 * @returns {{min: number | null, max: number | null}}
 */
const applyRangeBounds = (element, min, max) => {
  if (!isRangeElement(element)) {
    return { min, max };
  }
  const minValue = resolveFiniteNumber(min);
  const maxValue = resolveFiniteNumber(max);
  if (minValue === null || maxValue === null) {
    return { min, max };
  }
  element.dataset.tkvRangeMin = String(minValue);
  element.dataset.tkvRangeMax = String(maxValue);
  if (minValue > maxValue) {
    element.dataset.tkvRangeInverted = "true";
    return { min: maxValue, max: minValue };
  }
  delete element.dataset.tkvRangeInverted;
  return { min: minValue, max: maxValue };
};

/**
 * Mirror an inverted slider's value between its original Tk bounds.
 * @template T
 * @param {HTMLElement} element
 * @param {T} value
 * @returns {T | number} The original value for non-range or invalid inputs.
 */
export const resolveRangeValue = (element, value) => {
  if (!isRangeElement(element)) {
    return value;
  }
  if (element.dataset.tkvRangeInverted !== "true") {
    return value;
  }
  const minValue = resolveFiniteNumber(element.dataset.tkvRangeMin);
  const maxValue = resolveFiniteNumber(element.dataset.tkvRangeMax);
  const numericValue = resolveFiniteNumber(value);
  if (minValue === null || maxValue === null || numericValue === null) {
    return value;
  }
  return minValue + maxValue - numericValue;
};

/**
 * Apply Tk numeric bounds, storing inversion metadata for range inputs.
 * @param {HTMLElement} element
 * @param {number | null} [min]
 * @param {number | null} [max]
 * @param {number | null} [step]
 * @returns {void}
 */
export const applyInputRange = (element, min, max, step) => {
  if (!(element instanceof HTMLInputElement)) {
    return;
  }
  const bounds = applyRangeBounds(
    element,
    resolveFiniteNumber(min),
    resolveFiniteNumber(max),
  );
  if (bounds.min !== undefined && bounds.min !== null) {
    element.min = String(bounds.min);
  }
  if (bounds.max !== undefined && bounds.max !== null) {
    element.max = String(bounds.max);
  }
  const resolvedStep = resolveFiniteNumber(step);
  if (resolvedStep !== null) {
    element.step = String(resolvedStep);
  }
};

/**
 * Store orientation and toggle the matching layout class.
 * @param {HTMLElement} element
 * @param {string | null} [orient]
 * @returns {void}
 */
export const applyOrientation = (element, orient) => {
  if (orient === undefined || orient === null) {
    return;
  }
  const value = String(orient).toLowerCase();
  element.dataset.tkvOrient = value;
  const vertical = value === "vertical";
  element.classList.toggle("tkv-vertical", vertical);
  element.classList.toggle("tkv-horizontal", !vertical);
};
