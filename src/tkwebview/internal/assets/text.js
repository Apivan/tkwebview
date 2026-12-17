/// <reference path="./typedef.d.ts" />

/**
 * Create a multiline text editor without browser resizing.
 * @returns {HTMLTextAreaElement}
 */
export const createTextElement = () => {
  const element = document.createElement("textarea");
  element.rows = 1;
  element.wrap = "soft";
  return element;
};
