/// <reference path="./typedef.d.ts" />

/**
 * Create the hidden Tk scrollbar compatibility placeholder.
 * @returns {HTMLDivElement}
 */
export const createScrollbarElement = () => {
  const element = document.createElement("div");
  element.style.display = "none";
  return element;
};
