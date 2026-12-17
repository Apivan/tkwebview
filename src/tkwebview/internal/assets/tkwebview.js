/// <reference path="./typedef.d.ts" />
import { bindWidgetEvent } from "./bindings.js";
import { createButtonElement } from "./button.js";
import { applyCanvasProps, createCanvasElement } from "./canvas.js";
import { createCheckbuttonElement } from "./checkbutton.js";
import { createComboboxElement } from "./combobox.js";
import { createDivElement } from "./div.js";
import { createEntryElement } from "./entry.js";
import { createTextElement } from "./text.js";
import { createFrameElement } from "./frame.js";
import { applyGridConfig, applyGridLayout, applyGridSizing } from "./grid.js";
import { applyImageProps } from "./image.js";
import { createLabelElement } from "./label.js";
import { applyListboxProps, createListboxElement } from "./listbox.js";
import { createLabelframeElement } from "./labelframe.js";
import { applyMenuItems, createMenubuttonElement } from "./menubutton.js";
import {
  createMatplotlibElement,
  renderMatplotlibFrame,
  updateMatplotlibRubberband,
} from "./matplotlib.js";
import { applyNotebookProps, createNotebookElement } from "./notebook.js";
import { createOptionmenuElement } from "./optionmenu.js";
import { applyPackLayout, removePackedElement } from "./pack.js";
import { createPanedwindowElement } from "./panedwindow.js";
import { applyPlaceLayout } from "./place.js";
import { createProgressbarElement } from "./progressbar.js";
import { createRadiobuttonElement } from "./radiobutton.js";
import { applyInputRange, applyOrientation, resolveRangeValue } from "./range.js";
import { createScaleElement } from "./scale.js";
import { createSocketBridge } from "./socket.js";
import { createScrollbarElement } from "./scrollbar.js";
import { createSeparatorElement } from "./separator.js";
import { applySelectOptions } from "./select.js";
import { createSizegripElement } from "./sizegrip.js";
import { createSpinboxElement } from "./spinbox.js";
import { applyTreeviewProps, createTreeviewElement } from "./treeview.js";
import {
  applyToplevelProps,
  cleanupToplevel,
  createToplevelElement,
  setToplevelGrab,
  setToplevelTransient,
} from "./toplevel.js";
import {
  normalizeStyleClass,
  resolvePadding,
  resolveSizeUnits,
  resolveTextTarget,
} from "./utility.js";
import { handleDialogMessage } from "./dialog.js";
import { executeTrustedScript } from "./script.js";

/** @type {Map<string, WidgetElement>} */
const registry = new Map();
/** @type {WidgetElement | null} */
const rootElement = document.getElementById("root");
if (!rootElement) {
  throw new Error("TkWebview requires a #root element before its renderer loads.");
}
rootElement.classList.add("tkv-root");
rootElement.style.display = "flex";
rootElement.style.flexDirection = "column";
rootElement.style.height = "100%";
rootElement.style.width = "100%";
registry.set("root", rootElement);

/** @type {Record<string, string>} */
const reliefStyles = {
  flat: "none",
  groove: "groove",
  ridge: "ridge",
  raised: "outset",
  sunken: "inset",
  solid: "solid",
};

/**
 * Apply Tk text/pixel dimensions and mark explicitly requested axes.
 * @param {WidgetElement} element
 * @param {number | null | undefined} width
 * @param {number | null | undefined} height
 * @returns {void}
 */
const applySize = (element, width, height) => {
  if (width !== undefined && width !== null) {
    const unit = resolveSizeUnits(element).width;
    element.style.width = `${Number(width)}${unit}`;
    element.dataset.tkvExplicitWidth = "true";
  }
  if (height !== undefined && height !== null) {
    const unit = resolveSizeUnits(element).height;
    element.style.height = `${Number(height)}${unit}`;
    element.dataset.tkvExplicitHeight = "true";
  }
};

/**
 * Map Tk relief names to CSS borders.
 * @param {HTMLElement} element
 * @param {string | null | undefined} relief
 * @param {number | null | undefined} borderwidth
 * @returns {void}
 */
const applyRelief = (element, relief, borderwidth) => {
  let resolvedRelief = null;
  if (relief !== undefined && relief !== null) {
    const key = String(relief).toLowerCase();
    resolvedRelief = reliefStyles[key] || key;
  }
  if (borderwidth !== undefined && borderwidth !== null) {
    const widthValue = Number(borderwidth);
    element.style.borderWidth = `${widthValue}px`;
    if (!resolvedRelief && widthValue > 0) {
      resolvedRelief = "solid";
    }
    if (widthValue === 0) {
      resolvedRelief = "none";
    }
  }
  if (resolvedRelief) {
    element.style.borderStyle = resolvedRelief;
    if (resolvedRelief !== "none") {
      element.style.borderColor = "var(--tkv-frame-border)";
    } else {
      element.style.borderColor = "";
    }
  }
};

/**
 * Freeze or release size propagation.
 * @param {HTMLElement} element
 * @param {boolean | null} propagate
 * @returns {void}
 */
const applyGridPropagate = (element, propagate) => {
  const shouldPropagate = Boolean(propagate);
  if (shouldPropagate) {
    if (element.dataset.tkvPropagateWidth) {
      element.style.width = "";
      delete element.dataset.tkvPropagateWidth;
    }
    if (element.dataset.tkvPropagateHeight) {
      element.style.height = "";
      delete element.dataset.tkvPropagateHeight;
    }
    return;
  }
  if (!element.dataset.tkvExplicitWidth) {
    const width = element.getBoundingClientRect().width;
    if (width) {
      element.style.width = `${width}px`;
      element.dataset.tkvPropagateWidth = "true";
    }
  }
  if (!element.dataset.tkvExplicitHeight) {
    const height = element.getBoundingClientRect().height;
    if (height) {
      element.style.height = `${height}px`;
      element.dataset.tkvPropagateHeight = "true";
    }
  }
};

/**
 * Apply disabled state to a nested control or menu.
 * @param {HTMLElement} element
 * @param {boolean | null | undefined} disabled
 * @returns {void}
 */
const applyDisabled = (element, disabled) => {
  if (disabled === undefined || disabled === null) {
    return;
  }
  const control =
    element.querySelector("input") || element.querySelector("select") || element;
  const isDisabled = Boolean(disabled);
  if (control && "disabled" in control) {
    control.disabled = isDisabled;
  }
  if (element.classList.contains("tkv-menubutton")) {
    element.classList.toggle("tkv-disabled", isDisabled);
  }
};

/**
 * Apply read-only state where supported.
 * @param {HTMLElement} element
 * @param {boolean | null | undefined} readonly
 * @returns {void}
 */
const applyReadonly = (element, readonly) => {
  if (readonly === undefined || readonly === null) {
    return;
  }
  const control =
    element.tagName === "INPUT" || element.tagName === "TEXTAREA"
      ? element
      : element.querySelector("input, textarea");
  if (control && "readOnly" in control) {
    control.readOnly = Boolean(readonly);
  }
};

/**
 * Set a checkbox's indeterminate state.
 * @param {HTMLElement} element
 * @param {boolean | null | undefined} alternate
 * @returns {void}
 */
const applyAlternate = (element, alternate) => {
  if (alternate === undefined || alternate === null) {
    return;
  }
  const checkbox = element.querySelector("input");
  if (checkbox && "indeterminate" in checkbox) {
    checkbox.indeterminate = Boolean(alternate);
  }
  element.classList.toggle("tkv-alternate", Boolean(alternate));
};

/**
 * Synchronize the widget's validation styling.
 * @param {HTMLElement} element
 * @param {boolean | null | undefined} invalid
 * @returns {void}
 */
const applyInvalid = (element, invalid) => {
  if (invalid === undefined || invalid === null) {
    return;
  }
  element.classList.toggle("tkv-invalid", Boolean(invalid));
};

/**
 * Apply horizontal caption alignment.
 * @param {HTMLElement} element
 * @param {string | null | undefined} justify
 * @returns {void}
 */
const applyJustify = (element, justify) => {
  if (justify === undefined || justify === null) {
    return;
  }
  const value = String(justify).toLowerCase();
  if (["left", "center", "right"].includes(value)) {
    element.style.textAlign = value;
  }
};

/**
 * Constrain caption wrapping without replacing child widgets.
 * @param {HTMLElement} element
 * @param {number | null | undefined} wraplength
 * @returns {void}
 */
const applyWrapLength = (element, wraplength) => {
  if (wraplength === undefined) {
    return;
  }
  const target = resolveTextTarget(element);
  if (!(target instanceof HTMLElement)) {
    return;
  }
  const length = Number(wraplength);
  if (!Number.isFinite(length) || length <= 0) {
    target.style.maxWidth = "";
    target.style.whiteSpace = "";
    target.style.overflowWrap = "";
    target.style.wordBreak = "";
    if (target.tagName === "SPAN") {
      target.style.display = "";
    }
    return;
  }
  target.style.maxWidth = `${length}px`;
  target.style.whiteSpace = "pre-wrap";
  target.style.overflowWrap = "break-word";
  target.style.wordBreak = "normal";
  if (target.tagName === "SPAN") {
    target.style.display = "inline-block";
  }
};

/**
 * Map Tk text-wrap modes to textarea behavior.
 * @param {HTMLElement} element
 * @param {string | null | undefined} wrap
 * @returns {void}
 */
const applyTextWrap = (element, wrap) => {
  if (wrap === undefined || wrap === null) {
    return;
  }
  if (!(element instanceof HTMLTextAreaElement)) {
    return;
  }
  const value = String(wrap).toLowerCase();
  if (value === "none") {
    element.wrap = "off";
    element.style.whiteSpace = "pre";
    element.style.overflowWrap = "normal";
    element.style.wordBreak = "normal";
    return;
  }
  element.wrap = "soft";
  element.style.whiteSpace = "pre-wrap";
  if (value === "char") {
    element.style.overflowWrap = "anywhere";
    element.style.wordBreak = "break-all";
    return;
  }
  element.style.overflowWrap = "break-word";
  element.style.wordBreak = "normal";
};

/**
 * Replace only the previous Tk style class.
 * @param {HTMLElement} element
 * @param {string | null | undefined} style
 * @returns {void}
 */
const applyStyleClass = (element, style) => {
  if (style === undefined) {
    return;
  }
  const previous = element.dataset.tkvStyleClass;
  if (previous) {
    element.classList.remove(previous);
  }
  const resolved = normalizeStyleClass(style);
  if (resolved) {
    element.classList.add(resolved);
    element.dataset.tkvStyleClass = resolved;
  } else {
    delete element.dataset.tkvStyleClass;
  }
};

/**
 * Apply explicit Tk font overrides.
 * @param {HTMLElement} element
 * @param {WidgetProps} props
 * @returns {void}
 */
const applyFontProps = (element, props) => {
  if (props.font_size !== undefined && props.font_size !== null) {
    element.style.fontSize = `${Number(props.font_size)}px`;
  }
  if (props.font_weight !== undefined && props.font_weight !== null) {
    element.style.fontWeight = String(props.font_weight);
  }
  if (props.font_family !== undefined && props.font_family !== null) {
    element.style.fontFamily = String(props.font_family);
  }
};

/**
 * Expand Tk's one-, two-, or four-value internal padding shorthand.
 * @param {HTMLElement} element
 * @param {PaddingValue} padding
 * @returns {void}
 */
const applyWidgetPadding = (element, padding) => {
  const values = resolvePadding(padding);
  if (!values) {
    return;
  }
  if (values.length === 1) {
    element.style.padding = `${values[0]}px`;
    return;
  }
  if (values.length === 2) {
    const [x, y] = values;
    element.style.padding = `${y}px ${x}px`;
    return;
  }
  if (values.length === 4) {
    const [left, top, right, bottom] = values;
    element.style.padding = `${top}px ${right}px ${bottom}px ${left}px`;
    return;
  }
  element.style.padding = `${values[0]}px`;
};

/**
 * Apply partial bridge properties without resetting omitted widget options. Widget-
 * specific renderers own their data/state; this adapter owns DOM controls.
 * @param {WidgetElement} element
 * @param {WidgetProps | null | undefined} props
 * @returns {void}
 */
const applyWidgetProps = (element, props) => {
  if (!props) {
    return;
  }
  if (props.object_name !== undefined) {
    if (props.object_name === null) {
      delete element.dataset.objectName;
    } else {
      element.dataset.objectName = String(props.object_name);
    }
  }
  if (props.class_derived !== undefined) {
    if (props.class_derived === null) {
      delete element.dataset.classDerrived;
    } else {
      element.dataset.classDerrived = String(props.class_derived);
    }
  }
  if (props.style !== undefined) {
    applyStyleClass(element, props.style);
  }
  if (props.image !== undefined || props.compound !== undefined) {
    applyImageProps(element, props);
  }
  if (props.text !== undefined) {
    const textTarget = resolveTextTarget(element);
    if (textTarget) {
      textTarget.textContent = props.text;
    }
  }
  if (props.justify !== undefined) {
    applyJustify(element, props.justify);
  }
  if (props.wraplength !== undefined) {
    applyWrapLength(element, props.wraplength);
  }
  if (
    props.font_size !== undefined ||
    props.font_weight !== undefined ||
    props.font_family !== undefined
  ) {
    applyFontProps(element, props);
  }
  if (props.cursor !== undefined) {
    element.style.cursor = props.cursor ? String(props.cursor) : "";
  }
  if (props.min !== undefined || props.max !== undefined || props.step !== undefined) {
    applyInputRange(element, props.min, props.max, props.step);
  }
  if (props.value !== undefined) {
    if (element instanceof HTMLInputElement) {
      element.value = String(resolveRangeValue(element, props.value) ?? "");
    }
    if (element instanceof HTMLTextAreaElement) {
      element.value =
        props.value === null || props.value === undefined ? "" : String(props.value);
    }
    if (element instanceof HTMLSelectElement) {
      element.value = String(props.value);
    }
    if (element instanceof HTMLProgressElement) {
      element.value = Number(props.value);
    }
    const nestedInput = element.querySelector("input, textarea");
    if (nestedInput) {
      if (nestedInput instanceof HTMLTextAreaElement) {
        nestedInput.value =
          props.value === null || props.value === undefined ? "" : String(props.value);
      } else if (nestedInput instanceof HTMLInputElement) {
        nestedInput.value = String(resolveRangeValue(nestedInput, props.value) ?? "");
      }
    }
  }
  if (props.checked !== undefined) {
    const checkbox = element.querySelector("input");
    if (checkbox) {
      checkbox.type = element.classList.contains("tkv-radiobutton")
        ? "radio"
        : "checkbox";
      checkbox.checked = props.checked;
    }
  }
  if (props.alternate !== undefined) {
    applyAlternate(element, props.alternate);
  }
  if (props.group !== undefined) {
    const radio = element.querySelector("input");
    if (radio) {
      radio.name = String(props.group);
    }
  }
  if (
    props.placeholder !== undefined &&
    (element instanceof HTMLInputElement || element instanceof HTMLTextAreaElement)
  ) {
    element.placeholder = props.placeholder ?? "";
  }
  if (props.wrap !== undefined) {
    applyTextWrap(element, props.wrap);
  }
  if (props.options !== undefined) {
    applySelectOptions(element, props.options, props.value);
  }
  if (props.items !== undefined) {
    applyMenuItems(element, props.items);
  }
  if (
    element instanceof HTMLSelectElement &&
    (props.items !== undefined ||
      props.selection !== undefined ||
      props.selectmode !== undefined ||
      props.height !== undefined)
  ) {
    applyListboxProps(element, props);
  }
  if (props.max !== undefined && element instanceof HTMLProgressElement) {
    element.max = Number(props.max);
  }
  if (props.orient !== undefined) {
    applyOrientation(element, props.orient);
  }
  if (
    props.columns !== undefined ||
    props.headings !== undefined ||
    props.rows !== undefined ||
    props.column_widths !== undefined ||
    props.selection !== undefined ||
    props.selectmode !== undefined ||
    props.height !== undefined
  ) {
    applyTreeviewProps(element, props);
  }
  if (props.tabs !== undefined || props.active !== undefined) {
    applyNotebookProps(element, props, registry);
  }
  if (props.width !== undefined || props.height !== undefined) {
    const isListbox = element.classList.contains("tkv-listbox");
    applySize(element, props.width, isListbox ? null : props.height);
    applyGridSizing(element);
  }
  if (
    props.canvas_items !== undefined ||
    props.scroll_x !== undefined ||
    props.scroll_y !== undefined ||
    props.scrollregion !== undefined ||
    props.background !== undefined ||
    props.highlightthickness !== undefined ||
    props.width !== undefined ||
    props.height !== undefined
  ) {
    applyCanvasProps(element, props, registry);
  }
  if (props.rubberband !== undefined) {
    updateMatplotlibRubberband(element, props.rubberband);
  }
  if (props.relief !== undefined || props.borderwidth !== undefined) {
    applyRelief(element, props.relief, props.borderwidth);
  }
  if (props.padding !== undefined) {
    applyWidgetPadding(element, props.padding);
  }
  if (element.classList.contains("tkv-toplevel")) {
    applyToplevelProps(element, props);
  }
  if (props.grid_propagate !== undefined) {
    applyGridPropagate(element, props.grid_propagate);
  }
  if (props.invalid !== undefined) {
    applyInvalid(element, props.invalid);
  }
  applyDisabled(element, props.disabled);
  applyReadonly(element, props.readonly);
};

/**
 * Focus a nested native control when a widget wraps one.
 * @param {HTMLElement | null} element
 * @returns {void}
 */
const focusElement = (element) => {
  if (!element) {
    return;
  }
  const target = element.querySelector("input, select, textarea, button") || element;
  if (target instanceof HTMLElement) {
    try {
      target.focus({ preventScroll: true });
    } catch (error) {
      target.focus();
    }
  }
};

/**
 * Mount into a notebook/window content host instead of its chrome.
 * @param {HTMLElement} node
 * @param {string | null | undefined} parentId
 * @returns {void}
 */
const mount = (node, parentId) => {
  const parent = parentId ? registry.get(parentId) : rootElement;
  if (parent) {
    const target = parent.tkvNotebookContent || parent.tkvToplevelContent || parent;
    target.appendChild(node);
  }
};

/** @type {Record<WidgetType, () => WidgetElement>} */
const widgetFactories = {
  label: createLabelElement,
  button: createButtonElement,
  entry: createEntryElement,
  text: createTextElement,
  checkbutton: createCheckbuttonElement,
  radiobutton: createRadiobuttonElement,
  spinbox: createSpinboxElement,
  combobox: createComboboxElement,
  optionmenu: createOptionmenuElement,
  listbox: createListboxElement,
  menubutton: createMenubuttonElement,
  separator: createSeparatorElement,
  scrollbar: createScrollbarElement,
  scale: createScaleElement,
  progressbar: createProgressbarElement,
  treeview: createTreeviewElement,
  sizegrip: createSizegripElement,
  notebook: createNotebookElement,
  panedwindow: createPanedwindowElement,
  labelframe: createLabelframeElement,
  frame: createFrameElement,
  matplotlib: createMatplotlibElement,
  canvas: createCanvasElement,
  div: createDivElement,
  toplevel: createToplevelElement,
};
const widgetFactoryMap = new Map(Object.entries(widgetFactories));

/**
 * Create a widget host, falling back safely for unknown widget names.
 * @param {string} type
 * @returns {WidgetElement}
 */
const createElement = (type) => {
  const factory = widgetFactoryMap.get(type) ?? createDivElement;
  const element = factory();
  element.classList.add("tkv-widget", `tkv-${type}`);
  element.dataset.widgetType = type;
  if (type === "div") {
    element.style.display = "flex";
    element.style.flexDirection = "column";
    element.style.height = "100%";
    element.style.width = "100%";
  }
  if (type === "frame") {
    element.style.display = "flex";
    element.style.flexDirection = "column";
  }
  if (type === "labelframe") {
    element.style.display = "flex";
    element.style.flexDirection = "column";
  }
  return element;
};

/**
 * Dispatch a Python bridge command against the live widget registry.
 * @param {BridgeMessage} message
 * @returns {void}
 */
window.tkvBridge = (message) => {
  if (!message || !message.type) {
    return;
  }
  switch (message.type) {
    case "create": {
      if (message.id === "root") {
        registry.set("root", rootElement);
        break;
      }
      const element = createElement(message.widget);
      element.dataset.widgetId = message.id;
      applyWidgetProps(element, message.props);
      registry.set(message.id, element);
      mount(element, message.parent);
      break;
    }
    case "configure": {
      const element = registry.get(message.id);
      if (!element || !message.props) {
        break;
      }
      applyWidgetProps(element, message.props);
      break;
    }
    case "destroy": {
      const element = registry.get(message.id);
      if (element) {
        element.dispatchEvent(
          new CustomEvent("destroy", { detail: { id: message.id } }),
        );
        if (element.classList.contains("tkv-toplevel")) {
          cleanupToplevel(element);
        }
        const removed = removePackedElement(element);
        if (!removed) {
          element.remove();
        }
        if (element.tkvConfigureObserver) {
          element.tkvConfigureObserver.disconnect();
          delete element.tkvConfigureObserver;
        }
        if (element.tkvConfigureInterval) {
          window.clearInterval(element.tkvConfigureInterval);
          delete element.tkvConfigureInterval;
        }
        for (const key of /** @type {const} */ ([
          "tkvCanvasObserver",
          "tkvTreeviewObserver",
          "tkvMatplotlibObserver",
        ])) {
          element[key]?.disconnect();
          delete element[key];
        }
        registry.delete(message.id);
      }
      break;
    }
    case "bind": {
      const element = registry.get(message.id);
      if (element) {
        bindWidgetEvent(element, message);
      }
      break;
    }
    case "grid-config": {
      const element = registry.get(message.id);
      if (!element) {
        break;
      }
      applyGridConfig(element, {
        axis: message.axis,
        index: message.index,
        weight: message.weight,
        minsize: message.minsize,
        uniform: message.uniform,
      });
      break;
    }
    case "layout-forget": {
      const element = registry.get(message.id);
      if (!element) {
        break;
      }
      const removed = removePackedElement(element);
      if (!removed) {
        element.remove();
      }
      delete element.dataset.tkvLayoutManager;
      break;
    }
    case "layout": {
      const element = registry.get(message.id);
      if (!element) {
        break;
      }
      const isConnected = element.isConnected;
      if (!isConnected) {
        mount(element, message.parent);
      }
      element.dataset.tkvLayoutManager = message.manager;
      if (message.manager === "pack") {
        applyPackLayout(element, message.props || null);
      }
      if (message.manager === "grid") {
        applyGridLayout(element, message.props || null);
      }
      if (message.manager === "place") {
        applyPlaceLayout(element, message.props || null);
      }
      break;
    }
    case "focus": {
      const element = registry.get(message.id);
      if (element) {
        focusElement(element);
      }
      break;
    }
    case "javascript": {
      if (typeof message.script !== "string") {
        break;
      }
      try {
        executeTrustedScript(message.script);
      } catch (error) {
        console.warn("javascript error", error);
      }
      break;
    }
    case "toplevel-grab": {
      const element = registry.get(message.id);
      if (element) {
        setToplevelGrab(element, true);
      }
      break;
    }
    case "toplevel-release": {
      const element = registry.get(message.id);
      if (element) {
        setToplevelGrab(element, false);
      }
      break;
    }
    case "toplevel-transient": {
      const element = registry.get(message.id);
      if (element) {
        setToplevelTransient(element, message.parent);
      }
      break;
    }
    case "dialog": {
      handleDialogMessage(message);
      break;
    }
    default:
      console.warn("Unknown message", message);
  }
};

const wsScheme = window.location.protocol === "https:" ? "wss" : "ws";
const wsUrl = `${wsScheme}://${window.location.host}/ws`;
const socketBridge = createSocketBridge({
  url: wsUrl,
  onMessage: (message) => window.tkvBridge(message),
  onBinaryFrame: (frame) => {
    const element = registry.get(frame.id);
    if (!element) {
      return;
    }
    renderMatplotlibFrame(element, frame.width, frame.height, frame.pixels);
  },
});

/**
 * Queue a widget event through the typed websocket adapter.
 * @param {string} id
 * @param {string} event
 * @param {EventPayload=} payload
 * @returns {void}
 */
window.tkvSendEvent = (id, event, payload) => {
  socketBridge.sendEvent(id, event, payload);
};

window.addEventListener("load", () => {
  socketBridge.connect();
});
