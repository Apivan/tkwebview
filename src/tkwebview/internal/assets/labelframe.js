/// <reference path="./typedef.d.ts" />

/**
 * Create a fieldset with a legend for its Tk caption.
 * @returns {HTMLFieldSetElement}
 */
export const createLabelframeElement = () => {
  const element = document.createElement("fieldset");
  const legend = document.createElement("legend");
  element.appendChild(legend);
  return element;
};
