/// <reference path="./typedef.d.ts" />

/**
 * Replace options using text nodes and optionally restore the selected value.
 * @param {HTMLElement} element
 * @param {Array<string | number> | null} options
 * @param {string | number | null} [selectedValue]
 * @returns {void}
 */
export const applySelectOptions = (element, options, selectedValue) => {
  if (!(element instanceof HTMLSelectElement)) {
    return;
  }
  element.replaceChildren();
  const values = Array.isArray(options) ? options : [];
  values.forEach((option) => {
    const opt = document.createElement("option");
    opt.value = String(option);
    opt.textContent = String(option);
    element.appendChild(opt);
  });
  if (selectedValue !== undefined && selectedValue !== null) {
    element.value = String(selectedValue);
  }
};
