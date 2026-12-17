/// <reference path="./typedef.d.ts" />

/**
 * Create a numeric input for Tk spinboxes.
 * @returns {HTMLInputElement}
 */
export const createSpinboxElement = () => {
  const element = document.createElement("input");
  element.type = "number";
  return element;
};
