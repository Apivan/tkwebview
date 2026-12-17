const dialogRoot = document.createElement("div");
dialogRoot.classList.add("tkv-dialog-root");
document.body.appendChild(dialogRoot);

let dialogZIndex = 3000;

/**
 * Reserve a dialog layer above its backdrop and any previous dialogs.
 * @returns {number}
 */
const nextDialogZIndex = () => {
  dialogZIndex += 2;
  return dialogZIndex;
};

/**
 * Create the dismissible overlay immediately below the next dialog layer.
 * @returns {HTMLDivElement}
 */
const createBackdrop = () => {
  const backdrop = document.createElement("div");
  backdrop.classList.add("tkv-dialog-backdrop");
  const zIndex = nextDialogZIndex();
  backdrop.style.zIndex = `${zIndex - 1}`;
  return backdrop;
};

/**
 * Build dialog chrome with separate title, content, and action containers.
 * @param {string | null | undefined} title
 * @param {string} kind
 * @returns {DialogNodes}
 */
const createDialog = (title, kind) => {
  const dialog = document.createElement("div");
  dialog.classList.add("tkv-dialog");
  if (kind) {
    dialog.classList.add(`tkv-dialog-${kind}`);
  }
  dialog.tabIndex = -1;

  const header = document.createElement("div");
  header.classList.add("tkv-dialog-header");
  const titleEl = document.createElement("div");
  titleEl.classList.add("tkv-dialog-title");
  titleEl.textContent = title || "";
  header.appendChild(titleEl);

  const body = document.createElement("div");
  body.classList.add("tkv-dialog-body");

  const actions = document.createElement("div");
  actions.classList.add("tkv-dialog-actions");

  dialog.appendChild(header);
  dialog.appendChild(body);
  dialog.appendChild(actions);

  return { dialog, body, actions, titleEl };
};

/**
 * Remove a dialog overlay and deactivate the root when no dialogs remain.
 * @param {HTMLElement | null} backdrop
 * @returns {void}
 */
const closeDialog = (backdrop) => {
  if (!backdrop) {
    return;
  }
  backdrop.remove();
  if (dialogRoot.childElementCount === 0) {
    dialogRoot.classList.remove("tkv-dialog-root-active");
  }
};

/** @type {Map<string, {backdrop: HTMLDivElement, menu: HTMLDivElement}>} */
const menuPopups = new Map();
/** @type {string | null} */
let activeMenuId = null;

/**
 * Release a menu popup and notify Python only for a dismissed selection.
 * @param {string} id
 * @param {string} [reason]
 * @returns {void}
 */
const closeMenuPopup = (id, reason = "dismiss") => {
  const entry = menuPopups.get(id);
  if (!entry) {
    return;
  }
  menuPopups.delete(id);
  if (activeMenuId === id) {
    activeMenuId = null;
  }
  closeDialog(entry.backdrop);
  if (reason === "dismiss") {
    window.tkvSendEvent(id, "menu-dismiss", { reason });
  }
};

/**
 * Build a text-only popup menu, replacing any previously active popup.
 * @param {string} id
 * @param {DialogPayload} payload
 * @returns {void}
 */
const showMenuPopup = (id, payload) => {
  if (menuPopups.has(id)) {
    closeMenuPopup(id, "dismiss");
  }
  if (activeMenuId && activeMenuId !== id) {
    closeMenuPopup(activeMenuId, "dismiss");
  }
  const items = Array.isArray(payload.items) ? payload.items : [];
  const rawX = payload.x ?? 0;
  const rawY = payload.y ?? 0;
  const x = Number(rawX);
  const y = Number(rawY);

  const backdrop = createBackdrop();
  backdrop.classList.add("tkv-menu-backdrop");
  backdrop.style.alignItems = "flex-start";
  backdrop.style.justifyContent = "flex-start";

  const menu = document.createElement("div");
  menu.classList.add("tkv-menu-popup");
  menu.tabIndex = -1;
  menu.style.position = "absolute";

  items.forEach((item, index) => {
    if (item && item.separator) {
      const separator = document.createElement("div");
      separator.classList.add("tkv-menu-separator");
      menu.appendChild(separator);
      return;
    }
    const button = document.createElement("button");
    button.type = "button";
    button.classList.add("tkv-menu-item");
    button.textContent = item && item.label !== undefined ? item.label : "";
    button.addEventListener("click", () => {
      window.tkvSendEvent(id, "select", {
        index,
        label: button.textContent,
      });
      closeMenuPopup(id, "select");
    });
    menu.appendChild(button);
  });

  /**
   * Dismiss clicks outside the menu.
   * @param {Event} event
   * @returns {void}
   */
  const handleBackdropClick = (event) => {
    if (!(event.target instanceof Node) || !menu.contains(event.target)) {
      closeMenuPopup(id, "dismiss");
    }
  };

  backdrop.addEventListener("mousedown", handleBackdropClick);
  backdrop.addEventListener("contextmenu", (event) => {
    if (!(event.target instanceof Node) || !menu.contains(event.target)) {
      event.preventDefault();
      closeMenuPopup(id, "dismiss");
    }
  });

  menu.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      event.preventDefault();
      closeMenuPopup(id, "dismiss");
    }
  });

  backdrop.appendChild(menu);
  dialogRoot.appendChild(backdrop);
  dialogRoot.classList.add("tkv-dialog-root-active");

  /**
   * Fit the popup within the CSS viewport.
   * @returns {void}
   */
  const positionMenu = () => {
    const rect = menu.getBoundingClientRect();
    const viewportWidth = window.innerWidth || document.documentElement.clientWidth;
    const viewportHeight = window.innerHeight || document.documentElement.clientHeight;
    const margin = 8;
    let left = Number.isFinite(x) ? x : 0;
    let top = Number.isFinite(y) ? y : 0;
    if (left + rect.width > viewportWidth - margin) {
      left = viewportWidth - rect.width - margin;
    }
    if (top + rect.height > viewportHeight - margin) {
      top = viewportHeight - rect.height - margin;
    }
    if (left < margin) {
      left = margin;
    }
    if (top < margin) {
      top = margin;
    }
    menu.style.left = `${left}px`;
    menu.style.top = `${top}px`;
  };

  requestAnimationFrame(positionMenu);
  menu.focus();

  menuPopups.set(id, { backdrop, menu });
  activeMenuId = id;
};

/**
 * Focus the preferred action when a message box supplies one.
 * @param {HTMLButtonElement | null} button
 * @returns {void}
 */
const focusDefault = (button) => {
  if (button && button.focus) {
    button.focus();
  }
};

/**
 * Translate Tk file globs into the browser input accept attribute.
 * @param {DialogPayload["filetypes"]} filetypes
 * @returns {string}
 */
const resolveAccept = (filetypes) => {
  if (!Array.isArray(filetypes)) {
    return "";
  }
  /** @type {string[]} */
  const extensions = [];
  filetypes.forEach((entry) => {
    if (!Array.isArray(entry) || entry.length < 2) {
      return;
    }
    const pattern = String(entry[1] || "");
    pattern.split(/[;\s]+/).forEach((token) => {
      const trimmed = token.trim();
      if (!trimmed || trimmed === "*.*" || trimmed === "*") {
        return;
      }
      if (trimmed.startsWith("*")) {
        extensions.push(trimmed.slice(1));
      } else if (trimmed.startsWith(".")) {
        extensions.push(trimmed);
      }
    });
  });
  return extensions.join(",");
};

/**
 * Append a selected file name while preserving the base path separator style.
 * @param {string} base
 * @param {string} entry
 * @returns {string}
 */
const joinPath = (base, entry) => {
  if (!base) {
    return entry;
  }
  const separator = base.includes("\\") ? "\\" : "/";
  if (base.endsWith(separator)) {
    return `${base}${entry}`;
  }
  return `${base}${separator}${entry}`;
};

/**
 * Prefer shell-provided paths, then relative directory and file names.
 * @param {BrowserFile | null} file
 * @param {string} initialdir
 * @returns {string}
 */
const resolveFilePath = (file, initialdir) => {
  if (!file) {
    return "";
  }
  if (file.path) {
    return String(file.path);
  }
  if (file.webkitRelativePath) {
    if (initialdir) {
      return joinPath(initialdir, file.webkitRelativePath);
    }
    return file.webkitRelativePath;
  }
  if (initialdir) {
    return joinPath(initialdir, file.name);
  }
  return file.name || "";
};

/**
 * Normalize a save-dialog suffix to a leading-dot extension.
 * @param {unknown} value
 * @returns {string}
 */
const normalizeDefaultExtension = (value) => {
  if (!value) {
    return "";
  }
  const text = String(value).trim();
  if (!text) {
    return "";
  }
  return text.startsWith(".") ? text : `.${text}`;
};

/**
 * Render a modal message with explicit default and cancellation actions.
 * @param {string} id
 * @param {DialogPayload} payload
 * @returns {void}
 */
const showMessagebox = (id, payload) => {
  const backdrop = createBackdrop();
  const { dialog, body, actions } = createDialog(payload.title, payload.icon || "info");
  /** @type {Record<string, string>} */
  const iconMap = {
    info: "i",
    warning: "!",
    error: "x",
    question: "?",
  };
  const iconValue = iconMap[payload.icon || "info"] || "i";
  const content = document.createElement("div");
  content.classList.add("tkv-dialog-content");
  const icon = document.createElement("div");
  icon.classList.add("tkv-dialog-icon");
  icon.textContent = iconValue;
  const message = document.createElement("div");
  message.classList.add("tkv-dialog-message");
  message.textContent = payload.message || "";
  content.appendChild(icon);
  content.appendChild(message);
  body.appendChild(content);

  /** @type {HTMLButtonElement | null} */
  let defaultButton = null;
  const cancelId = payload.cancel || null;
  (payload.buttons || []).forEach((button) => {
    const buttonEl = document.createElement("button");
    buttonEl.type = "button";
    buttonEl.classList.add("tkv-dialog-button");
    buttonEl.textContent = button.label || "OK";
    actions.appendChild(buttonEl);
    if (payload.default && button.id === payload.default) {
      buttonEl.classList.add("tkv-dialog-primary");
      defaultButton = buttonEl;
    }
    if (!payload.default && !defaultButton) {
      defaultButton = buttonEl;
    }
    buttonEl.addEventListener("click", () => {
      window.tkvSendEvent(id, "dialog-response", { response: button.id });
      closeDialog(backdrop);
    });
  });

  dialog.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      const response = cancelId || payload.buttons?.[0]?.id || "cancel";
      window.tkvSendEvent(id, "dialog-response", { response });
      closeDialog(backdrop);
    }
    if (event.key === "Enter" && defaultButton) {
      defaultButton.click();
    }
  });

  backdrop.appendChild(dialog);
  dialogRoot.appendChild(backdrop);
  dialogRoot.classList.add("tkv-dialog-root-active");
  dialog.focus();
  focusDefault(defaultButton);
};

/**
 * Resolve the native color picker once, including focus-return cancellation.
 * @param {string} id
 * @param {DialogPayload} payload
 * @returns {void}
 */
const showColorChooser = (id, payload) => {
  const input = document.createElement("input");
  input.type = "color";
  input.value = payload.color || "#2563eb";
  input.style.position = "fixed";
  input.style.opacity = "0";
  input.style.pointerEvents = "none";
  input.style.width = "0";
  input.style.height = "0";
  document.body.appendChild(input);
  let resolved = false;
  let touched = false;

  /**
   * Release the native picker and focus listener.
   * @returns {void}
   */
  const cleanup = () => {
    input.remove();
    window.removeEventListener("focus", handleFocus, true);
  };

  /**
   * Return RGB and hex values, or cancellation.
   * @param {string | null} hexValue
   * @returns {void}
   */
  const respond = (hexValue) => {
    if (resolved) {
      return;
    }
    resolved = true;
    if (!hexValue) {
      window.tkvSendEvent(id, "dialog-response", { rgb: null, hex: null });
      cleanup();
      return;
    }
    const normalized = String(hexValue).trim();
    const hex = normalized.startsWith("#") ? normalized : `#${normalized}`;
    const value = hex.replace("#", "");
    if (value.length < 6) {
      window.tkvSendEvent(id, "dialog-response", { rgb: null, hex: null });
      cleanup();
      return;
    }
    const r = parseInt(value.slice(0, 2), 16);
    const g = parseInt(value.slice(2, 4), 16);
    const b = parseInt(value.slice(4, 6), 16);
    window.tkvSendEvent(id, "dialog-response", { rgb: [r, g, b], hex });
    cleanup();
  };

  /**
   * Resolve cancellation after focus returns from the picker.
   * @returns {void}
   */
  const handleFocus = () => {
    setTimeout(() => {
      if (!resolved) {
        if (!touched) {
          respond(null);
        } else {
          respond(input.value);
        }
      }
    }, 0);
  };

  input.addEventListener("input", () => {
    touched = true;
  });
  input.addEventListener("change", () => {
    touched = true;
    respond(input.value);
  });
  window.addEventListener("focus", handleFocus, true);

  try {
    input.click();
  } catch (error) {
    respond(null);
  }
};

/**
 * Use supported file-picker APIs, falling back to a hidden file input.
 * @param {string} id
 * @param {DialogPayload} payload
 * @returns {void}
 */
const showFileDialog = (id, payload) => {
  const mode = String(payload.mode || "open").toLowerCase();
  const isDirectory = mode === "directory";
  const isSave = mode === "save";
  const isMultiple = Boolean(payload.multiple);
  const initialdir = payload.initialdir ? String(payload.initialdir) : "";
  const initialfile = payload.initialfile ? String(payload.initialfile) : "";

  /**
   * Send selected file names to Python.
   * @param {string[]} paths
   * @returns {void}
   */
  const respond = (paths) => {
    window.tkvSendEvent(id, "dialog-response", { paths });
  };

  if (isSave && typeof window.showSaveFilePicker === "function") {
    const ext = normalizeDefaultExtension(payload.defaultextension);
    let suggestedName = initialfile || "";
    if (!suggestedName) {
      suggestedName = ext ? `untitled${ext}` : "untitled";
    } else if (ext && !suggestedName.toLowerCase().endsWith(ext.toLowerCase())) {
      if (!suggestedName.includes(".")) {
        suggestedName = `${suggestedName}${ext}`;
      }
    }
    window
      .showSaveFilePicker({ suggestedName })
      .then((handle) => {
        const name = handle && handle.name ? String(handle.name) : "";
        respond(name ? [name] : []);
      })
      .catch(() => respond([]));
    return;
  }

  if (isDirectory && typeof window.showDirectoryPicker === "function") {
    window
      .showDirectoryPicker()
      .then((handle) => {
        const name = handle && handle.name ? String(handle.name) : "";
        respond(name ? [name] : []);
      })
      .catch(() => respond([]));
    return;
  }

  if (!isSave && typeof window.showOpenFilePicker === "function" && !isDirectory) {
    window
      .showOpenFilePicker({ multiple: isMultiple })
      .then((handles) => {
        const names = Array.isArray(handles)
          ? handles
              .map((handle) => (handle && handle.name ? String(handle.name) : ""))
              .filter(Boolean)
          : [];
        respond(names);
      })
      .catch(() => respond([]));
    return;
  }
  const fileInput = document.createElement("input");
  fileInput.type = "file";
  fileInput.style.position = "fixed";
  fileInput.style.opacity = "0";
  fileInput.style.pointerEvents = "none";
  fileInput.style.width = "0";
  fileInput.style.height = "0";
  if (isMultiple) {
    fileInput.multiple = true;
  }
  if (isDirectory) {
    fileInput.webkitdirectory = true;
  }
  const accept = resolveAccept(payload.filetypes);
  if (accept) {
    fileInput.accept = accept;
  }
  document.body.appendChild(fileInput);
  let resolved = false;

  /**
   * Remove the fallback file input and focus listener.
   * @returns {void}
   */
  const cleanup = () => {
    fileInput.remove();
    window.removeEventListener("focus", handleFocus, true);
  };

  /**
   * Resolve the fallback picker at most once.
   * @param {string[]} paths
   * @returns {void}
   */
  const respondOnce = (paths) => {
    if (resolved) {
      return;
    }
    resolved = true;
    respond(paths);
    cleanup();
  };

  /**
   * Detect a cancelled fallback file selection.
   * @returns {void}
   */
  const handleFocus = () => {
    setTimeout(() => {
      if (!resolved) {
        const files = Array.from(fileInput.files || []);
        if (!files.length) {
          respondOnce([]);
        }
      }
    }, 0);
  };

  fileInput.addEventListener("change", () => {
    const files = Array.from(fileInput.files || []);
    const selectedPaths = files
      .map((file) => resolveFilePath(file, initialdir))
      .filter(Boolean);
    respondOnce(selectedPaths);
  });

  window.addEventListener("focus", handleFocus, true);
  try {
    fileInput.click();
  } catch (error) {
    respondOnce([]);
  }
};

/**
 * Dispatch a Python dialog request to its browser implementation. Native file selection
 * still requires a browser-permitted user gesture.
 * @param {DialogMessage | null} message
 * @returns {void}
 */
export const handleDialogMessage = (message) => {
  if (!message || !message.dialog) {
    return;
  }
  if (message.dialog === "messagebox") {
    showMessagebox(message.id, message.payload || {});
    return;
  }
  if (message.dialog === "menu") {
    if (message.payload && message.payload.action === "close") {
      closeMenuPopup(message.id, "dismiss");
      return;
    }
    showMenuPopup(message.id, message.payload || {});
    return;
  }
  if (message.dialog === "colorchooser") {
    showColorChooser(message.id, message.payload || {});
    return;
  }
  if (message.dialog === "filedialog") {
    showFileDialog(message.id, message.payload || {});
  }
};
