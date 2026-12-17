/// <reference path="./typedef.d.ts" />

/**
 * Normalize Tk selection aliases and default an unset mode to browse.
 * @param {ListboxElement} element
 * @returns {string}
 */
const resolveSelectmode = (element) => {
  const raw = element.tkvSelectmode;
  if (raw === undefined || raw === null || raw === "") {
    return "browse";
  }
  const value = String(raw).toLowerCase();
  if (value === "single") {
    return "browse";
  }
  if (["browse", "extended", "multiple", "none"].includes(value)) {
    return value;
  }
  return "browse";
};

/**
 * Coerce stored selection indices and discard non-finite entries.
 * @param {ListboxElement} element
 * @returns {number[]}
 */
const normalizeListboxSelection = (element) => {
  const selection = Array.isArray(element.tkvSelection) ? element.tkvSelection : [];
  return selection
    .map((item) => Number(item))
    .filter((value) => Number.isFinite(value));
};

/**
 * Return stored list items or an empty collection before initialization.
 * @param {ListboxElement} element
 * @returns {NonNullable<WidgetProps["items"]>}
 */
const resolveListboxItems = (element) =>
  Array.isArray(element.tkvItems) ? element.tkvItems : [];

/**
 * Synchronize native option selection from Tk item indices.
 * @param {ListboxElement} element
 * @param {number[]} selection
 * @returns {void}
 */
const applyListboxSelection = (element, selection) => {
  const options = element.options || [];
  const selectionSet = new Set(selection);
  for (let index = 0; index < options.length; index += 1) {
    options[index].selected = selectionSet.has(index);
  }
};

/**
 * Apply the requested visible row count and corresponding CSS size.
 * @param {ListboxElement} element
 * @returns {void}
 */
const applyListboxHeight = (element) => {
  const height = element.tkvHeight;
  if (height !== undefined && height !== null) {
    const resolved = Number(height);
    if (Number.isFinite(resolved) && resolved > 0) {
      element.size = resolved;
      element.dataset.tkvListboxHeight = "true";
    }
    return;
  }
  if (!element.dataset.tkvListboxHeight) {
    element.size = 10;
  }
};

/**
 * Check whether two list payloads differ in value.
 * @param {unknown} a
 * @param {unknown} b
 * @returns {boolean}
 */
const listboxItemsDiffer = (a, b) => {
  if (!Array.isArray(a) || !Array.isArray(b)) {
    return true;
  }
  if (a.length !== b.length) {
    return true;
  }
  return a.some((item, index) => String(item) !== String(b[index]));
};

/**
 * Rebuild text-only options, then reconcile selection and row count.
 * @param {ListboxElement} element
 * @returns {void}
 */
const renderListbox = (element) => {
  const items = resolveListboxItems(element);
  element.replaceChildren();
  items.forEach((item) => {
    const option = document.createElement("option");
    option.value = String(item);
    option.textContent = String(item);
    element.appendChild(option);
  });
  reconcileListboxState(element);
};

/**
 * Re-apply select mode, the normalized Tk selection, and the visible row
 * count without rebuilding option elements.
 * @param {ListboxElement} element
 * @returns {void}
 */
const reconcileListboxState = (element) => {
  const items = resolveListboxItems(element);
  const selection = normalizeListboxSelection(element).filter(
    (index) => index >= 0 && index < items.length,
  );
  const selectmode = resolveSelectmode(element);
  element.multiple = selectmode === "extended" || selectmode === "multiple";
  element.tkvSelection = selection;
  applyListboxSelection(element, selection);
  applyListboxHeight(element);
};

/**
 * Create the native multi-row list control.
 * @returns {ListboxElement}
 */
export const createListboxElement = () => document.createElement("select");

/**
 * Render list items, selection mode, and the requested visible row count.
 * @param {ListboxElement} element
 * @param {WidgetProps} props
 * @returns {void}
 */
export const applyListboxProps = (element, props) => {
  if (!element.classList.contains("tkv-listbox")) {
    return;
  }
  const itemsChanged =
    props.items !== undefined && listboxItemsDiffer(props.items, element.tkvItems);
  if (props.items !== undefined) {
    element.tkvItems = props.items;
  }
  if (props.selection !== undefined) {
    element.tkvSelection = props.selection;
  }
  if (props.selectmode !== undefined) {
    element.tkvSelectmode = props.selectmode;
  }
  if (props.height !== undefined) {
    element.tkvHeight = props.height;
  }
  if (itemsChanged) {
    renderListbox(element);
    return;
  }
  reconcileListboxState(element);
};

/**
 * Read selected option indices in their visible list order.
 * @param {ListboxElement} element
 * @returns {number[]}
 */
const resolveSelectionFromElement = (element) => {
  const options = element.options || [];
  const selection = [];
  for (let index = 0; index < options.length; index += 1) {
    if (options[index].selected) {
      selection.push(index);
    }
  }
  return selection;
};

/**
 * Read selected indices, enforcing disabled-selection and browse modes.
 * @param {ListboxElement | null} element
 * @returns {EventPayload | null}
 */
export const resolveListboxEventPayload = (element) => {
  if (!element || !element.classList.contains("tkv-listbox")) {
    return null;
  }
  const selectmode = resolveSelectmode(element);
  const previous = normalizeListboxSelection(element);
  let selection = resolveSelectionFromElement(element);
  if (selectmode === "none") {
    selection = previous;
    applyListboxSelection(element, selection);
  } else if (selectmode === "browse") {
    selection = selection.slice(0, 1);
    applyListboxSelection(element, selection);
  }
  element.tkvSelection = selection;
  const index = selection.length ? selection[0] : -1;
  const option = index >= 0 && element.options ? element.options[index] : null;
  return {
    selection,
    index: index >= 0 ? index : undefined,
    value: option ? option.value : undefined,
  };
};
