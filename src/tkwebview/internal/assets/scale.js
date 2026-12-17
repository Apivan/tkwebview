/// <reference path="./typedef.d.ts" />

/**
 * Create the native slider used for Tk scales.
 * @returns {HTMLInputElement}
 */
export const createScaleElement = () => {
  const element = document.createElement("input");
  element.type = "range";
  return element;
};
