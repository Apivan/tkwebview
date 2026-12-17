/// <reference path="./typedef.d.ts" />

/**
 * Create a radio control with a separate caption span.
 * @returns {HTMLLabelElement}
 */
export const createRadiobuttonElement = () => {
  const element = document.createElement("label");
  element.style.display = "inline-flex";
  element.style.alignItems = "center";
  const radio = document.createElement("input");
  radio.type = "radio";
  element.appendChild(radio);
  element.appendChild(document.createElement("span"));
  return element;
};
