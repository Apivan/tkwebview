/// <reference path="./typedef.d.ts" />

/**
 * Create a single-line text entry control.
 * @returns {HTMLInputElement}
 */
export const createEntryElement = () => {
  const element = document.createElement("input");
  element.type = "text";
  return element;
};
