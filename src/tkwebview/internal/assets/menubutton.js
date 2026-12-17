/// <reference path="./typedef.d.ts" />

/**
 * Create a disclosure menu with its caption and items host.
 * @returns {HTMLDetailsElement}
 */
export const createMenubuttonElement = () => {
  const element = document.createElement("details");
  const summary = document.createElement("summary");
  summary.classList.add("tkv-menubutton-summary");
  element.appendChild(summary);
  const menu = document.createElement("div");
  menu.classList.add("tkv-menubutton-menu");
  element.appendChild(menu);
  return element;
};

/**
 * Replace menu entries with text-only buttons and separators.
 * @param {HTMLElement} element
 * @param {WidgetProps["items"] | null} items
 * @returns {void}
 */
export const applyMenuItems = (element, items) => {
  if (!element.classList.contains("tkv-menubutton")) {
    return;
  }
  const menu = element.querySelector(".tkv-menubutton-menu");
  if (!menu) {
    return;
  }
  menu.replaceChildren();
  const normalized = Array.isArray(items) ? items : [];
  normalized.forEach((item, index) => {
    if (!item || typeof item !== "object") {
      return;
    }
    if (item.separator) {
      const separator = document.createElement("div");
      separator.classList.add("tkv-menubutton-separator");
      menu.appendChild(separator);
      return;
    }
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = item.label !== undefined ? item.label : "";
    button.addEventListener("click", () => {
      if (!element.dataset.widgetId) return;
      window.tkvSendEvent(element.dataset.widgetId, "select", {
        index,
        label: button.textContent,
      });
      element.removeAttribute("open");
    });
    menu.appendChild(button);
  });
};
