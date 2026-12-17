/// <reference path="./typedef.d.ts" />

/**
 * Combine relative percentages and absolute pixels, leaving omitted axes unset.
 * @param {number | null | undefined} relative
 * @param {number | null | undefined} absolute
 * @returns {string | null}
 */
const resolvePosition = (relative, absolute) => {
  const parts = [];
  if (relative !== undefined && relative !== null) {
    parts.push(`${Number(relative) * 100}%`);
  }
  if (absolute !== undefined && absolute !== null) {
    parts.push(`${Number(absolute)}px`);
  }
  if (parts.length === 0) {
    return null;
  }
  if (parts.length === 1) {
    return parts[0];
  }
  return `calc(${parts.join(" + ")})`;
};

/**
 * Combine relative and absolute sizes without assigning omitted dimensions.
 * @param {number | null | undefined} relative
 * @param {number | null | undefined} absolute
 * @returns {string | null}
 */
const resolveSize = (relative, absolute) => {
  const parts = [];
  if (relative !== undefined && relative !== null) {
    parts.push(`${Number(relative) * 100}%`);
  }
  if (absolute !== undefined && absolute !== null) {
    parts.push(`${Number(absolute)}px`);
  }
  if (parts.length === 0) {
    return null;
  }
  if (parts.length === 1) {
    return parts[0];
  }
  return `calc(${parts.join(" + ")})`;
};

/**
 * Translate compass anchors into percentage offsets of the placed widget.
 * @param {unknown} anchor
 * @returns {Point | null}
 */
const resolveAnchorOffset = (anchor) => {
  if (!anchor) {
    return null;
  }
  const value = String(anchor).toLowerCase();
  const x = value.includes("w") ? 0 : value.includes("e") ? -100 : -50;
  const y = value.includes("n") ? 0 : value.includes("s") ? -100 : -50;
  return { x, y };
};

/**
 * Position a widget using absolute and parent-relative Tk place coordinates.
 * @param {HTMLElement | null} element
 * @param {PlaceProps | null} props
 * @returns {void}
 */
export const applyPlaceLayout = (element, props) => {
  if (!element) {
    return;
  }
  const parent = element.parentElement;
  if (parent) {
    parent.style.position = "relative";
  }
  element.style.position = "absolute";
  if (!props) {
    return;
  }
  const x = resolvePosition(props.relx, props.x);
  const y = resolvePosition(props.rely, props.y);
  if (x !== null) {
    element.style.left = x;
  }
  if (y !== null) {
    element.style.top = y;
  }
  const width = resolveSize(props.relwidth, props.width);
  const height = resolveSize(props.relheight, props.height);
  if (width !== null) {
    element.style.width = width;
  }
  if (height !== null) {
    element.style.height = height;
  }
  const anchorOffset = resolveAnchorOffset(props.anchor);
  if (anchorOffset) {
    element.style.transform = `translate(${anchorOffset.x}%, ${anchorOffset.y}%)`;
  } else {
    element.style.transform = "";
  }
};
