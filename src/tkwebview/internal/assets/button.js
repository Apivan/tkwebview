/// <reference path="./typedef.d.ts" />

/**
 * Create the native control used for Tk buttons.
 * @returns {HTMLButtonElement}
 */
export const createButtonElement = () => {
  const element = document.createElement("button");
  element.type = "button";
  return element;
};
