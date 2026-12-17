/// <reference path="./typedef.d.ts" />

/**
 * Create a checkbox with a separate caption span.
 * @returns {HTMLLabelElement}
 */
export const createCheckbuttonElement = () => {
  const element = document.createElement("label");
  element.style.display = "inline-flex";
  element.style.alignItems = "center";
  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  element.appendChild(checkbox);
  element.appendChild(document.createElement("span"));
  return element;
};
