/// <reference path="./typedef.d.ts" />

/**
 * Create the decorative Tk size-grip indicator.
 * @returns {HTMLDivElement}
 */
export const createSizegripElement = () => {
  const element = document.createElement("div");

  element.style.display = "none";
  return element;
};
