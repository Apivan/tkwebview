/// <reference path="./typedef.d.ts" />

import { resolveListboxEventPayload } from "./listbox.js";
import { resolveRangeValue } from "./range.js";
import { resolveTreeviewEventPayload, updateTreeviewSelection } from "./treeview.js";

const focusableTags = new Set(["INPUT", "SELECT", "TEXTAREA", "BUTTON"]);
const controlEventTargets = new Set([
  "change",
  "input",
  "focusin",
  "focusout",
  "keydown",
  "keyup",
  "keypress",
]);

/**
 * Narrow a native list control without losing renderer-owned metadata.
 * @param {WidgetElement} element
 * @returns {element is ListboxElement}
 */
const isListboxElement = (element) => element instanceof HTMLSelectElement;

/** @type {Record<string, "alt" | "ctrl" | "shift" | "meta">} */
const modifierAliases = {
  alt: "alt",
  control: "ctrl",
  ctrl: "ctrl",
  shift: "shift",
  meta: "meta",
  command: "meta",
  cmd: "meta",
};

/**
 * Make non-native controls keyboard focusable without overriding tab order.
 * @param {HTMLElement | null} element
 * @returns {void}
 */
const ensureFocusable = (element) => {
  if (!element) {
    return;
  }
  if (focusableTags.has(element.tagName)) {
    return;
  }
  if (!element.hasAttribute("tabindex")) {
    element.tabIndex = 0;
  }
};

/**
 * Route control events to the native input inside a composite widget.
 * @param {WidgetElement | null} element
 * @param {string} eventName
 * @returns {HTMLElement | null}
 */
const resolveEventTarget = (element, eventName) => {
  if (!element) {
    return null;
  }
  if (controlEventTargets.has(eventName)) {
    const input = element.querySelector("input");
    if (input) {
      return input;
    }
    const select = element.querySelector("select");
    if (select) {
      return select;
    }
  }
  return element;
};

/**
 * Translate viewport pointer coordinates to the canvas backing surface.
 * @param {Event} event
 * @param {WidgetElement | null} element
 * @returns {EventPayload}
 */
const resolvePointerPayload = (event, element) => {
  if (!(event instanceof MouseEvent)) {
    return {};
  }
  if (!element) {
    return {};
  }
  const target = element.tkvCanvasElement || element;
  const rect = target.getBoundingClientRect();
  const elementWidth = target instanceof HTMLCanvasElement ? target.width : rect.width;
  const elementHeight =
    target instanceof HTMLCanvasElement ? target.height : rect.height;
  const scaleX = rect.width ? elementWidth / rect.width : 1;
  const scaleY = rect.height ? elementHeight / rect.height : 1;
  const x = (event.clientX - rect.left) * scaleX;
  const y = (event.clientY - rect.top) * scaleY;
  /** @type {EventPayload} */
  const payload = {
    x,
    y,
    x_root: event.clientX,
    y_root: event.clientY,
    button: event.button,
    buttons: event.buttons,
    detail: event.detail,
    ctrl: event.ctrlKey,
    shift: event.shiftKey,
    alt: event.altKey,
    meta: event.metaKey,
  };
  if (event instanceof WheelEvent) {
    payload.delta_x = event.deltaX;
    payload.delta_y = event.deltaY;
  }
  return payload;
};

/**
 * Extract keyboard details without assuming every event is a key event.
 * @param {Event} event
 * @returns {EventPayload}
 */
const resolveKeyPayload = (event) => {
  if (!(event instanceof KeyboardEvent)) {
    return {};
  }
  return {
    key: event.key,
    code: event.code,
    key_code: event.keyCode,
    repeat: event.repeat,
    ctrl: event.ctrlKey,
    shift: event.shiftKey,
    alt: event.altKey,
    meta: event.metaKey,
  };
};

/**
 * Translate Tk key aliases to DOM keyboard names.
 * @param {unknown} token
 * @returns {string}
 */
const normalizeKeyToken = (token) => {
  const trimmed = String(token || "").trim();
  if (!trimmed) {
    return "";
  }
  const lower = trimmed.toLowerCase();
  if (lower === "return") {
    return "Enter";
  }
  if (lower === "escape" || lower === "esc") {
    return "Escape";
  }
  if (lower === "space") {
    return " ";
  }
  return trimmed;
};

/**
 * Parse Tk modifier combinations into keyboard filters.
 * @param {string} raw
 * @returns {BindingSpec | null}
 */
const resolveModifierBinding = (raw) => {
  const tokens = String(raw || "").split("-");
  if (tokens.length < 2) {
    return null;
  }
  /** @type {BindingSpec} */
  const modifiers = {};
  let index = 0;
  for (; index < tokens.length; index += 1) {
    const token = tokens[index];
    const alias = modifierAliases[String(token || "").toLowerCase()];
    if (!alias) {
      break;
    }
    modifiers[alias] = true;
  }
  const remaining = tokens.slice(index);
  if (!Object.keys(modifiers).length || remaining.length !== 1) {
    return null;
  }
  const key = normalizeKeyToken(remaining[0]);
  if (!key) {
    return null;
  }
  return {
    domEvent: "keydown",
    focusable: true,
    key,
    ...modifiers,
  };
};

const blockedDetailKeys = new Set(["__proto__", "constructor", "prototype"]);

/**
 * Merge custom event details without replacing reserved payload fields.
 * @param {EventPayload} payload
 * @param {Event} event
 * @returns {void}
 */
const applyCustomDetail = (payload, event) => {
  if (!(event instanceof CustomEvent)) {
    return;
  }
  /** @type {unknown} */
  const detail = event.detail;
  if (detail === undefined) {
    return;
  }
  if (detail && typeof detail === "object" && !Array.isArray(detail)) {
    Object.entries(detail).forEach(([key, value]) => {
      if (blockedDetailKeys.has(key)) {
        return;
      }
      if (payload[key] === undefined) {
        payload[key] = value;
      }
    });
    return;
  }
  if (payload.data === undefined) {
    payload.data = detail;
  }
};

/**
 * Measure widget geometry relative to its layout parent.
 * @param {WidgetElement | null} element
 * @returns {EventPayload | null}
 */
const resolveConfigurePayload = (element) => {
  if (!element) {
    return null;
  }
  const rect = element.getBoundingClientRect();
  let x = rect.left;
  let y = rect.top;
  const parent = element.offsetParent || element.parentElement;
  if (parent && parent.getBoundingClientRect) {
    const parentRect = parent.getBoundingClientRect();
    x -= parentRect.left;
    y -= parentRect.top;
  }
  const width = rect.width;
  const height = rect.height;
  if (!Number.isFinite(width) || !Number.isFinite(height)) {
    return null;
  }
  return {
    type: "configure",
    x: Math.round(x * 100) / 100,
    y: Math.round(y * 100) / 100,
    width: Math.round(width * 100) / 100,
    height: Math.round(height * 100) / 100,
  };
};

/**
 * Translate Tk binding syntax into a DOM event and modifier filters.
 * @param {string | null} eventName
 * @returns {BindingSpec | null} Null for unsupported or empty Tk bindings.
 */
const resolveTkBinding = (eventName) => {
  if (!eventName) {
    return null;
  }
  const trimmed = String(eventName).trim();
  if (!trimmed.startsWith("<") || !trimmed.endsWith(">")) {
    return null;
  }
  const inner = trimmed.slice(1, -1).trim();
  if (!inner) {
    return null;
  }
  const raw = inner.replace(/\s+/g, "");
  if (!raw) {
    return null;
  }
  const normalized = raw.toLowerCase();
  if (raw.startsWith("<") && raw.endsWith(">")) {
    const virtual = raw.slice(1, -1);
    const virtualLower = virtual.toLowerCase();
    if (virtualLower === "listboxselect") {
      return { domEvent: "change" };
    }
    if (virtualLower === "comboboxselected") {
      return { domEvent: "change" };
    }
    if (virtualLower === "notebooktabchanged") {
      return { domEvent: "NotebookTabChanged" };
    }
    if (virtualLower === "treeviewselect") {
      return { domEvent: "TreeviewSelect" };
    }
    return { domEvent: virtual };
  }
  const modifierBinding = resolveModifierBinding(raw);
  if (modifierBinding) {
    return modifierBinding;
  }
  if (normalized === "enter") {
    return { domEvent: "mouseenter" };
  }
  if (normalized === "leave") {
    return { domEvent: "mouseleave" };
  }
  if (normalized === "motion") {
    return { domEvent: "mousemove" };
  }
  if (normalized === "focusin") {
    return { domEvent: "focusin", focusable: true };
  }
  if (normalized === "focusout") {
    return { domEvent: "focusout", focusable: true };
  }
  if (normalized === "key") {
    return { domEvent: "keydown", focusable: true };
  }
  if (normalized === "keyrelease") {
    return { domEvent: "keyup", focusable: true };
  }
  const keyReleaseMatch = raw.match(/^KeyRelease-(.+)$/i);
  if (keyReleaseMatch) {
    const key = normalizeKeyToken(keyReleaseMatch[1]);
    if (!key) {
      return null;
    }
    return { domEvent: "keyup", focusable: true, key };
  }
  if (normalized === "return") {
    return { domEvent: "keydown", focusable: true, key: "Enter" };
  }
  if (normalized === "escape") {
    return { domEvent: "keydown", focusable: true, key: "Escape" };
  }
  if (normalized === "configure") {
    return { type: "configure" };
  }
  if (normalized === "destroy") {
    return { domEvent: "destroy" };
  }
  const buttonReleaseMatch = normalized.match(/^buttonrelease-(\d+)$/);
  if (buttonReleaseMatch) {
    const buttonIndex = Number(buttonReleaseMatch[1]);
    if (!Number.isFinite(buttonIndex)) {
      return null;
    }
    return { domEvent: "mouseup", button: buttonIndex - 1 };
  }
  const buttonMatch = normalized.match(/^button-(\d+)$/);
  if (buttonMatch) {
    const buttonIndex = Number(buttonMatch[1]);
    if (!Number.isFinite(buttonIndex)) {
      return null;
    }
    if (buttonIndex === 1) {
      return { domEvent: "click", button: 0 };
    }
    if (buttonIndex === 2) {
      return { domEvent: "mousedown", button: 1 };
    }
    if (buttonIndex === 3) {
      return { domEvent: "contextmenu", button: 2, preventDefault: true };
    }
    return { domEvent: "mousedown", button: buttonIndex - 1 };
  }
  const doubleMatch = normalized.match(/^double-(button-)?(\d+)$/);
  if (doubleMatch) {
    const buttonIndex = Number(doubleMatch[2]);
    if (!Number.isFinite(buttonIndex)) {
      return { domEvent: "dblclick" };
    }
    return { domEvent: "dblclick", button: buttonIndex - 1 };
  }
  return null;
};

/**
 * Resolve Tk notation or fall back to a literal DOM/custom event name.
 * @param {string | null} eventName
 * @returns {BindingSpec | null}
 */
const resolveBindingSpec = (eventName) => {
  const tkSpec = resolveTkBinding(eventName);
  if (tkSpec) {
    return tkSpec;
  }
  const domEvent = String(eventName || "").trim();
  if (!domEvent) {
    return null;
  }
  return { domEvent };
};

/**
 * Attach a listener, replacing any previous listener for the same Tk event.
 * Matches Tkinter bind semantics where a rebind without add="+" supersedes
 * the previous handler instead of stacking or being dropped.
 * @param {WidgetElement} element
 * @param {string} bindKey Tk event name identifying the binding.
 * @param {EventTarget} target
 * @param {string} domEvent
 * @param {EventListener} handler
 * @param {boolean | AddEventListenerOptions} options
 * @returns {void}
 */
const attachBindingListener = (
  element,
  bindKey,
  target,
  domEvent,
  handler,
  options,
) => {
  /** @type {Map<string, TkEventBindingEntry>} */
  const registry = element.tkvEventBindings || new Map();
  const previous = registry.get(bindKey);
  if (previous) {
    previous.target.removeEventListener(previous.domEvent, previous.handler);
  }
  target.addEventListener(domEvent, handler, options);
  registry.set(bindKey, { target, domEvent, handler });
  element.tkvEventBindings = registry;
};

/**
 * Reject events that do not satisfy the requested button, key, or modifiers.
 * @param {Event} event
 * @param {BindingSpec | null} binding
 * @returns {boolean}
 */
const shouldSkipEvent = (event, binding) => {
  if (!binding) {
    return true;
  }
  if (binding.button !== undefined && binding.button !== null) {
    if (!(event instanceof MouseEvent)) {
      return true;
    }
    if (event.button !== binding.button) {
      return true;
    }
  }
  if (binding.key !== undefined && binding.key !== null) {
    if (!(event instanceof KeyboardEvent)) {
      return true;
    }
    if (event.key !== binding.key && event.code !== binding.key) {
      return true;
    }
  }
  if (binding.ctrl && (!("ctrlKey" in event) || !event.ctrlKey)) {
    return true;
  }
  if (binding.shift && (!("shiftKey" in event) || !event.shiftKey)) {
    return true;
  }
  if (binding.alt && (!("altKey" in event) || !event.altKey)) {
    return true;
  }
  if (binding.meta && (!("metaKey" in event) || !event.metaKey)) {
    return true;
  }
  return false;
};

/**
 * Observe geometry changes and avoid emitting duplicate configure events.
 * @param {WidgetElement} element
 * @param {BindMessage} message
 * @returns {void}
 */
const bindConfigureEvent = (element, message) => {
  if (!element || element.tkvConfigureObserver) {
    return;
  }
  /** @type {string | null} */
  let lastRect = null;
  /**
   * Emit only after the measured rectangle changes.
   * @returns {void}
   */
  const emitIfChanged = () => {
    const payload = resolveConfigurePayload(element);
    if (!payload) {
      return;
    }
    const rectKey = `${payload.x}|${payload.y}|${payload.width}|${payload.height}`;
    if (rectKey === lastRect) {
      return;
    }
    lastRect = rectKey;
    window.tkvSendEvent(message.id, message.event, payload);
  };
  const observer = new ResizeObserver(() => {
    emitIfChanged();
  });
  observer.observe(element);
  const intervalId = window.setInterval(() => {
    if (!element.isConnected) {
      return;
    }
    emitIfChanged();
  }, 150);
  element.tkvConfigureObserver = observer;
  element.tkvConfigureInterval = intervalId;
  emitIfChanged();
};

/**
 * Bind a Python callback, normalizing control, pointer, and keyboard payloads.
 * Configure bindings own an observer/interval released by widget destruction.
 * @param {WidgetElement | null} element
 * @param {BindMessage | null} message
 * @returns {void}
 */
export const bindWidgetEvent = (element, message) => {
  if (!element || !message) {
    return;
  }
  const binding = resolveBindingSpec(message.event);
  if (!binding) {
    return;
  }
  if (binding.type === "configure") {
    bindConfigureEvent(element, message);
    return;
  }
  const domEvent = binding.domEvent;
  if (!domEvent) {
    return;
  }
  if (
    isListboxElement(element) &&
    element.classList.contains("tkv-listbox") &&
    domEvent === "change"
  ) {
    /**
     * Forward listbox changes to the Python bridge.
     * @param {Event} event
     * @returns {void}
     */
    const handler = (event) => {
      if (binding.preventDefault && event.preventDefault) {
        event.preventDefault();
      }
      if (shouldSkipEvent(event, binding)) {
        return;
      }
      const listboxPayload = resolveListboxEventPayload(element);
      const payload = {
        type: event.type,
      };
      Object.assign(payload, resolvePointerPayload(event, element));
      Object.assign(payload, resolveKeyPayload(event));
      if (listboxPayload) {
        Object.assign(payload, listboxPayload);
      }
      applyCustomDetail(payload, event);
      window.tkvSendEvent(message.id, message.event, payload);
    };
    attachBindingListener(element, message.event, element, domEvent, handler, false);
    return;
  }
  if (
    element.classList.contains("tkv-treeview") &&
    (domEvent === "click" || domEvent === "dblclick" || domEvent === "mouseup")
  ) {
    if (domEvent === "click") {
      element.tkvTreeviewHasClickBinding = true;
    }
    const options = binding.preventDefault ? { passive: false } : false;
    /**
     * Forward treeview clicks and selection changes to the Python bridge.
     * @param {Event} event
     * @returns {void}
     */
    const handler = (event) => {
      if (binding.preventDefault && event.preventDefault) {
        event.preventDefault();
      }
      if (shouldSkipEvent(event, binding)) {
        return;
      }
      const treePayload = resolveTreeviewEventPayload(element, event);
      const pointerPayload = resolvePointerPayload(event, element);
      /** @type {EventPayload} */
      const payload = {
        type: event.type,
        ...pointerPayload,
      };
      if (treePayload) {
        if (
          (domEvent === "click" || (domEvent === "mouseup" && binding.button === 0)) &&
          treePayload.row_id
        ) {
          updateTreeviewSelection(
            element,
            treePayload.row_id,
            event instanceof MouseEvent ? event : null,
          );
        }
        const selection = Array.isArray(element.tkvSelection)
          ? element.tkvSelection.map((item) => String(item))
          : [];
        payload.selection = selection;
        Object.assign(payload, treePayload);
      }
      applyCustomDetail(payload, event);
      window.tkvSendEvent(message.id, message.event, payload);
    };
    attachBindingListener(element, message.event, element, domEvent, handler, options);
    return;
  }
  const target = resolveEventTarget(element, domEvent);
  if (!target) {
    return;
  }
  if (binding.focusable) {
    ensureFocusable(target);
  }
  const options =
    domEvent === "wheel" || binding.preventDefault ? { passive: false } : false;
  const fallback =
    element.querySelector("input") || element.querySelector("select") || element;
  /**
   * Forward widget events to the Python bridge with normalized payloads.
   * @param {Event} event
   * @returns {void}
   */
  const handler = (event) => {
    if (binding.preventDefault && event.preventDefault) {
      event.preventDefault();
    }
    if (event instanceof WheelEvent) {
      event.preventDefault();
    }
    if (shouldSkipEvent(event, binding)) {
      return;
    }
    const eventTarget = event.target;
    const control =
      eventTarget instanceof HTMLElement &&
      ("checked" in eventTarget || "value" in eventTarget)
        ? eventTarget
        : fallback;
    const resolvedValue =
      control instanceof HTMLInputElement ||
      control instanceof HTMLSelectElement ||
      control instanceof HTMLTextAreaElement
        ? resolveRangeValue(control, control.value)
        : undefined;
    const payload = {
      type: event.type,
      value: resolvedValue,
      checked: control instanceof HTMLInputElement ? control.checked : undefined,
    };
    Object.assign(payload, resolvePointerPayload(event, element));
    Object.assign(payload, resolveKeyPayload(event));
    applyCustomDetail(payload, event);
    window.tkvSendEvent(message.id, message.event, payload);
  };
  attachBindingListener(element, message.event, target, domEvent, handler, options);
};
