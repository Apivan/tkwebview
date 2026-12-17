/// <reference path="./typedef.d.ts" />

/**
 * Choose a caption-compatible image host, excluding native form controls.
 * @param {HTMLElement | null} element
 * @returns {HTMLElement | null}
 */
const resolveImageHost = (element) => {
  if (!element) {
    return null;
  }
  if (element.classList.contains("tkv-menubutton")) {
    return element.querySelector("summary");
  }
  if (["INPUT", "SELECT", "TEXTAREA", "OPTION"].includes(element.tagName)) {
    return null;
  }
  return element;
};

/**
 * Wrap an existing caption in separate image and text spans once.
 * @param {HTMLElement | null} host
 * @returns {HTMLElement | null}
 */
const ensureContentContainer = (host) => {
  if (!host) {
    return null;
  }
  const existing = host.querySelector("span.tkv-content");
  if (existing instanceof HTMLElement) {
    return existing;
  }
  const content = document.createElement("span");
  content.classList.add("tkv-content");
  const image = document.createElement("img");
  image.classList.add("tkv-image");
  image.alt = "";
  const text = document.createElement("span");
  text.classList.add("tkv-text");
  content.append(image, text);

  let existingText;
  const children = Array.from(host.children);
  const textSpan = children.find(
    (child) =>
      child.tagName === "SPAN" &&
      !child.classList.contains("tkv-content") &&
      !child.classList.contains("tkv-text"),
  );
  if (textSpan) {
    existingText = textSpan.textContent || "";
    textSpan.replaceWith(content);
  } else {
    existingText = host.textContent || "";
    host.textContent = "";
    host.appendChild(content);
  }
  if (existingText && !text.textContent) {
    text.textContent = existingText;
  }
  if (host.tagName === "LABEL" && host.querySelector("input")) {
    content.classList.add("tkv-indicator-content");
  }
  return content;
};

/**
 * Normalize string image sources while preserving structured image metadata.
 * @param {WidgetProps["image"]} image
 * @returns {ImagePayload | null}
 */
const resolveImagePayload = (image) => {
  if (!image) {
    return null;
  }
  if (typeof image === "string") {
    return { src: image };
  }
  if (typeof image === "object") {
    return {
      src: image.src || "",
      width: image.width,
      height: image.height,
      alt: image.alt,
    };
  }
  return null;
};

/**
 * Normalize Tk image/caption placement, defaulting empty values to none.
 * @param {unknown} compound
 * @returns {string | null}
 */
const normalizeCompound = (compound) => {
  if (compound === undefined || compound === null) {
    return null;
  }
  const value = String(compound).trim().toLowerCase();
  return value || null;
};

const compoundClasses = [
  "tkv-compound-left",
  "tkv-compound-right",
  "tkv-compound-top",
  "tkv-compound-bottom",
  "tkv-compound-center",
  "tkv-image-only",
  "tkv-text-only",
];

/**
 * Replace only compound-placement classes while preserving other styling.
 * @param {HTMLElement} content
 * @param {string | null} compound
 * @param {boolean} hasImage
 * @returns {void}
 */
const applyCompoundLayout = (content, compound, hasImage) => {
  if (!content) {
    return;
  }
  compoundClasses.forEach((name) => content.classList.remove(name));
  if (!hasImage) {
    content.classList.add("tkv-text-only");
    return;
  }
  if (!compound || compound === "none" || compound === "image") {
    content.classList.add("tkv-image-only");
    return;
  }
  if (compound === "text") {
    content.classList.add("tkv-text-only");
    return;
  }
  if (["left", "right", "top", "bottom", "center"].includes(compound)) {
    content.classList.add(`tkv-compound-${compound}`);
    return;
  }
  content.classList.add("tkv-compound-left");
};

/**
 * Apply an image payload and Tk compound placement without parsing user HTML.
 * Unsupported native controls are left unchanged; null removes the image.
 * @param {HTMLElement | null} element
 * @param {WidgetProps} props
 * @returns {void}
 */
export const applyImageProps = (element, props) => {
  if (!element) {
    return;
  }
  const host = resolveImageHost(element);
  if (!host) {
    return;
  }
  const content = ensureContentContainer(host);
  if (!content) {
    return;
  }
  const imageElement = content.querySelector("img.tkv-image");
  if (!(imageElement instanceof HTMLImageElement)) return;
  let hasImage = Boolean(imageElement.getAttribute("src"));
  if (props.image !== undefined) {
    if (!props.image) {
      imageElement.removeAttribute("src");
      imageElement.removeAttribute("width");
      imageElement.removeAttribute("height");
      hasImage = false;
    } else {
      const payload = resolveImagePayload(props.image);
      if (payload && payload.src) {
        imageElement.src = payload.src;
        if (payload.width !== undefined && payload.width !== null) {
          imageElement.width = Number(payload.width);
        } else {
          imageElement.removeAttribute("width");
        }
        if (payload.height !== undefined && payload.height !== null) {
          imageElement.height = Number(payload.height);
        } else {
          imageElement.removeAttribute("height");
        }
        imageElement.alt =
          payload.alt !== undefined && payload.alt !== null ? String(payload.alt) : "";
        hasImage = true;
      } else {
        imageElement.removeAttribute("src");
        hasImage = false;
      }
    }
  }
  const nextCompound =
    props.compound !== undefined ? normalizeCompound(props.compound) : null;
  if (props.compound !== undefined) {
    if (nextCompound) {
      content.dataset.tkvCompound = nextCompound;
    } else {
      delete content.dataset.tkvCompound;
    }
  }
  const storedCompound = content.dataset.tkvCompound || null;
  const compound = props.compound !== undefined ? nextCompound : storedCompound;
  applyCompoundLayout(content, compound, hasImage);
};
