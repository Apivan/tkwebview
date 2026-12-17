/// <reference path="./typedef.d.ts" />

import { resolveFiniteNumber } from "./utility.js";

const DEFAULT_Z_INDEX = 1500;

let zIndexCounter = DEFAULT_Z_INDEX;

/**
 * Check optional pointer-event support before narrowing.
 * @param {Event} event
 * @returns {event is PointerEvent}
 */
const isPointerEvent = (event) =>
  typeof PointerEvent !== "undefined" && event instanceof PointerEvent;

/**
 * Check optional touch-event support before narrowing.
 * @param {Event} event
 * @returns {event is TouchEvent}
 */
const isTouchEvent = (event) =>
  typeof TouchEvent !== "undefined" && event instanceof TouchEvent;

/**
 * Raise a window and keep its optional modal backdrop immediately beneath it.
 * @param {ToplevelElement | null} element
 * @returns {void}
 */
const bringToFront = (element) => {
  if (!element) {
    return;
  }
  zIndexCounter += 2;
  element.style.zIndex = `${zIndexCounter}`;
  if (element.tkvBackdrop) {
    element.tkvBackdrop.style.zIndex = `${zIndexCounter - 1}`;
  }
};

/**
 * Create or reuse the overlay owned by a modal browser window.
 * @param {ToplevelElement} element
 * @returns {HTMLDivElement}
 */
const ensureBackdrop = (element) => {
  if (element.tkvBackdrop) {
    return element.tkvBackdrop;
  }
  const backdrop = document.createElement("div");
  backdrop.classList.add("tkv-toplevel-backdrop");
  document.body.appendChild(backdrop);
  element.tkvBackdrop = backdrop;
  return backdrop;
};

/**
 * Remove a modal overlay without retaining a detached DOM reference.
 * @param {ToplevelElement | null} element
 * @returns {void}
 */
const clearBackdrop = (element) => {
  if (!element || !element.tkvBackdrop) {
    return;
  }
  element.tkvBackdrop.remove();
  delete element.tkvBackdrop;
};

/**
 * Translate Tk resize modes to CSS while controlling window overflow.
 * @param {ToplevelElement} element
 * @param {unknown} mode
 * @returns {void}
 */
const applyResizable = (element, mode) => {
  const value = String(mode || "").toLowerCase();
  let resize = "none";
  if (value === "both") {
    resize = "both";
  } else if (value === "horizontal" || value === "x") {
    resize = "horizontal";
  } else if (value === "vertical" || value === "y") {
    resize = "vertical";
  }
  element.style.resize = resize;
  element.style.overflow = resize === "none" ? "hidden" : "auto";
};

/**
 * Use finite explicit coordinates or center a window that has not been moved.
 * @param {ToplevelElement} element
 * @param {unknown} x
 * @param {unknown} y
 * @returns {void}
 */
const applyPosition = (element, x, y) => {
  const nextX = resolveFiniteNumber(x);
  const nextY = resolveFiniteNumber(y);
  if (nextX !== null) {
    element.style.left = `${nextX}px`;
  }
  if (nextY !== null) {
    element.style.top = `${nextY}px`;
  }
  if (nextX !== null || nextY !== null) {
    element.style.transform = "translate(0, 0)";
    element.dataset.tkvPositioned = "true";
  } else if (!element.dataset.tkvPositioned) {
    element.style.left = "50%";
    element.style.top = "50%";
    element.style.transform = "translate(-50%, -50%)";
  }
};

/**
 * Find the active touch identifier, falling back to the first available touch.
 * @param {TouchEvent} event
 * @param {number | null | undefined} touchId
 * @returns {Touch | null}
 */
const resolveTouchPoint = (event, touchId) => {
  if (!event) {
    return null;
  }
  const list =
    event.touches && event.touches.length ? event.touches : event.changedTouches;
  if (!list || !list.length) {
    return null;
  }
  if (touchId === null || touchId === undefined) {
    return list[0];
  }
  for (const touch of list) {
    if (touch.identifier === touchId) {
      return touch;
    }
  }
  return list[0];
};

/**
 * Read mouse or touch client coordinates without assuming event subclasses.
 * @param {Event} event
 * @param {number | null | undefined} touchId
 * @returns {Point}
 */
const resolvePointerPosition = (event, touchId) => {
  if (!event) {
    return { x: 0, y: 0 };
  }
  if (event instanceof MouseEvent) {
    return { x: event.clientX, y: event.clientY };
  }
  const touch = isTouchEvent(event) ? resolveTouchPoint(event, touchId) : null;
  if (touch) {
    return { x: touch.clientX, y: touch.clientY };
  }
  return { x: 0, y: 0 };
};

/**
 * Permit primary mouse/pointer input and touch gestures for header dragging.
 * @param {Event} event
 * @returns {boolean}
 */
const isPrimaryDrag = (event) => {
  if (!event) {
    return false;
  }
  if (isPointerEvent(event) && event.pointerType === "touch") {
    return true;
  }
  if (event instanceof MouseEvent) {
    return event.button === 0;
  }
  return true;
};

/**
 * Exclude the close button from gestures that move the window.
 * @param {Event} event
 * @returns {boolean}
 */
const shouldIgnoreDragStart = (event) => {
  if (!event) {
    return true;
  }
  const target = event.target;
  if (target instanceof Element) {
    return Boolean(target.closest(".tkv-toplevel-close"));
  }
  return false;
};

/**
 * Track pointer movement and release drag listeners when the gesture ends.
 * @param {ToplevelElement} element
 * @param {Event} startEvent
 * @returns {void}
 */
const startHeaderDrag = (element, startEvent) => {
  if (!element || !startEvent) {
    return;
  }
  const isPointer = startEvent.type === "pointerdown";
  const isTouch = startEvent.type === "touchstart";
  const moveEvent = isTouch ? "touchmove" : isPointer ? "pointermove" : "mousemove";
  const upEvent = isTouch ? "touchend" : isPointer ? "pointerup" : "mouseup";
  const cancelEvent = isTouch ? "touchcancel" : isPointer ? "pointercancel" : null;
  const touchId =
    isTouch && isTouchEvent(startEvent) && startEvent.touches[0]
      ? startEvent.touches[0].identifier
      : null;
  const pointerId =
    isPointer && isPointerEvent(startEvent) ? startEvent.pointerId : null;
  const { x: startX, y: startY } = resolvePointerPosition(startEvent, touchId);
  const rect = element.getBoundingClientRect();
  const startLeft = rect.left;
  const startTop = rect.top;
  const previousUserSelect = document.body.style.userSelect;
  element.style.left = `${startLeft}px`;
  element.style.top = `${startTop}px`;
  element.style.transform = "translate(0, 0)";
  element.dataset.tkvPositioned = "true";
  element.classList.add("tkv-dragging");
  document.body.style.userSelect = "none";

  /**
   * Update window position for the active gesture only.
   * @param {Event} moveEventValue
   * @returns {void}
   */
  const move = (moveEventValue) => {
    if (
      pointerId !== null &&
      (!isPointerEvent(moveEventValue) || moveEventValue.pointerId !== pointerId)
    ) {
      return;
    }
    if (moveEventValue.cancelable) {
      moveEventValue.preventDefault();
    }
    const { x, y } = resolvePointerPosition(moveEventValue, touchId);
    element.style.left = `${startLeft + (x - startX)}px`;
    element.style.top = `${startTop + (y - startY)}px`;
  };

  /**
   * Restore selection and remove gesture listeners.
   * @param {Event} endEventValue
   * @returns {void}
   */
  const stop = (endEventValue) => {
    if (
      pointerId !== null &&
      (!isPointerEvent(endEventValue) || endEventValue.pointerId !== pointerId)
    ) {
      return;
    }
    window.removeEventListener(moveEvent, move, false);
    window.removeEventListener(upEvent, stop, false);
    if (cancelEvent) {
      window.removeEventListener(cancelEvent, stop, false);
    }
    element.classList.remove("tkv-dragging");
    document.body.style.userSelect = previousUserSelect;
  };

  if (startEvent.cancelable) {
    startEvent.preventDefault();
  }
  const moveOptions = isTouch ? { passive: false } : false;
  window.addEventListener(moveEvent, move, moveOptions);
  window.addEventListener(upEvent, stop, false);
  if (cancelEvent) {
    window.addEventListener(cancelEvent, stop, false);
  }
};

/**
 * Register pointer dragging with mouse and touch fallbacks.
 * @param {ToplevelElement} element
 * @param {HTMLElement} header
 * @returns {void}
 */
const enableHeaderDrag = (element, header) => {
  if (!element || !header) {
    return;
  }
  /**
   * Raise the window and begin dragging from a valid header target.
   * @param {Event} event
   * @returns {void}
   */
  const handleStart = (event) => {
    if (!isPrimaryDrag(event) || shouldIgnoreDragStart(event)) {
      return;
    }
    bringToFront(element);
    startHeaderDrag(element, event);
  };
  if (window.PointerEvent) {
    header.addEventListener("pointerdown", handleStart);
    return;
  }
  header.addEventListener("mousedown", handleStart);
  header.addEventListener("touchstart", handleStart, { passive: false });
};

/**
 * Create an in-browser window with draggable header and close action.
 * @returns {ToplevelElement}
 */
export const createToplevelElement = () => {
  /** @type {ToplevelElement} */
  const container = document.createElement("div");
  container.classList.add("tkv-toplevel");
  container.style.display = "flex";
  container.style.flexDirection = "column";
  container.style.position = "fixed";
  container.style.left = "50%";
  container.style.top = "50%";
  container.style.transform = "translate(-50%, -50%)";

  const header = document.createElement("div");
  header.classList.add("tkv-toplevel-header");

  const title = document.createElement("div");
  title.classList.add("tkv-toplevel-title");

  const closeButton = document.createElement("button");
  closeButton.type = "button";
  closeButton.classList.add("tkv-toplevel-close");
  closeButton.textContent = "x";

  header.appendChild(title);
  header.appendChild(closeButton);

  const body = document.createElement("div");
  body.classList.add("tkv-toplevel-body");
  body.style.display = "flex";
  body.style.flexDirection = "column";
  body.style.minHeight = "0";

  container.appendChild(header);
  container.appendChild(body);

  container.tkvToplevelContent = body;
  container.tkvToplevelTitle = title;
  container.tkvToplevelHeader = header;

  closeButton.addEventListener("click", () => {
    const id = container.dataset.widgetId;
    if (id) {
      window.tkvSendEvent(id, "WM_DELETE_WINDOW", { source: "close" });
    }
  });

  enableHeaderDrag(container, header);

  container.addEventListener("mousedown", () => bringToFront(container));
  bringToFront(container);
  return container;
};

/**
 * Apply title, visibility, resize limits, and explicit window position.
 * @param {ToplevelElement | null} element
 * @param {WidgetProps | null} props
 * @returns {void}
 */
export const applyToplevelProps = (element, props) => {
  if (!element || !props) {
    return;
  }
  if (props.title !== undefined && element.tkvToplevelTitle) {
    element.tkvToplevelTitle.textContent = props.title ?? "";
  }
  if (props.background !== undefined) {
    element.style.background = props.background ? String(props.background) : "";
  }
  if (props.overrideredirect !== undefined) {
    element.classList.toggle("tkv-override-redirect", Boolean(props.overrideredirect));
  }
  if (props.resizable !== undefined) {
    applyResizable(element, props.resizable);
  }
  if (props.min_width !== undefined) {
    element.style.minWidth = props.min_width ? `${Number(props.min_width)}px` : "";
  }
  if (props.min_height !== undefined) {
    element.style.minHeight = props.min_height ? `${Number(props.min_height)}px` : "";
  }
  if (props.max_width !== undefined) {
    element.style.maxWidth = props.max_width ? `${Number(props.max_width)}px` : "";
  }
  if (props.max_height !== undefined) {
    element.style.maxHeight = props.max_height ? `${Number(props.max_height)}px` : "";
  }
  if (props.visible !== undefined) {
    const isVisible = Boolean(props.visible);
    element.style.display = isVisible ? "flex" : "none";
    if (!isVisible) {
      clearBackdrop(element);
    }
  }
  if (props.x !== undefined || props.y !== undefined) {
    applyPosition(element, props.x, props.y);
  }
};

/**
 * Add or remove a modal backdrop and raise the window above it.
 * @param {ToplevelElement | null} element
 * @param {boolean} enabled
 * @returns {void}
 */
export const setToplevelGrab = (element, enabled) => {
  if (!element) {
    return;
  }
  if (!enabled) {
    clearBackdrop(element);
    return;
  }
  const backdrop = ensureBackdrop(element);
  bringToFront(element);
  backdrop.style.zIndex = `${Number(element.style.zIndex || zIndexCounter) - 1}`;
};

/**
 * Store the logical transient parent and bring the child window forward.
 * @param {ToplevelElement | null} element
 * @param {string | null | undefined} parentId
 * @returns {void}
 */
export const setToplevelTransient = (element, parentId) => {
  if (!element) {
    return;
  }
  if (parentId) {
    element.dataset.tkvTransientFor = String(parentId);
  } else {
    delete element.dataset.tkvTransientFor;
  }
  bringToFront(element);
};

/**
 * Release the modal backdrop before removing a window.
 * @param {ToplevelElement | null} element
 * @returns {void}
 */
export const cleanupToplevel = (element) => {
  clearBackdrop(element);
};
