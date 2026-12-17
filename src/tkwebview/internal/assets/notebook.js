/// <reference path="./typedef.d.ts" />

/**
 * Create or reuse separate containers for tab chrome and pane content.
 * @param {NotebookElement} element
 * @returns {{tabs: HTMLDivElement, content: HTMLDivElement}}
 */
const ensureNotebookStructure = (element) => {
  let tabs = element.tkvNotebookTabs || element.querySelector(".tkv-notebook-tabs");
  if (!(tabs instanceof HTMLDivElement)) {
    tabs = document.createElement("div");
    tabs.classList.add("tkv-notebook-tabs");
    element.appendChild(tabs);
  }
  let content =
    element.tkvNotebookContent || element.querySelector(".tkv-notebook-content");
  if (!(content instanceof HTMLDivElement)) {
    content = document.createElement("div");
    content.classList.add("tkv-notebook-content");
    element.appendChild(content);
  }
  element.tkvNotebookTabs = tabs;
  element.tkvNotebookContent = content;
  return { tabs, content };
};

/**
 * Mount a registered pane and show it only when it is the active tab.
 * @param {HTMLDivElement} content
 * @param {WidgetRegistry | undefined} registry
 * @param {string} tabId
 * @param {boolean} isActive
 * @returns {void}
 */
const mountNotebookPane = (content, registry, tabId, isActive) => {
  const pane = registry ? registry.get(tabId) : null;
  if (!pane) {
    return;
  }
  pane.classList.add("tkv-notebook-pane");
  if (pane.parentElement !== content) {
    content.appendChild(pane);
  }
  if (isActive) {
    if (pane.dataset.tkvPrevDisplay !== undefined) {
      pane.style.display = pane.dataset.tkvPrevDisplay;
      delete pane.dataset.tkvPrevDisplay;
    } else if (pane.style.display === "none") {
      pane.style.display = "";
    }
  } else {
    if (pane.style.display !== "none") {
      pane.dataset.tkvPrevDisplay = pane.style.display || "";
    }
    pane.style.display = "none";
  }
};

/**
 * Toggle the active tab class and pane visibility without rebuilding the
 * tab strip, preserving button identity and focus across selections.
 * @param {NotebookElement} element
 * @param {WidgetRegistry | undefined} registry
 * @returns {void}
 */
const updateNotebookActive = (element, registry) => {
  const { tabs: tabList, content } = ensureNotebookStructure(element);
  const tabs = Array.isArray(element.tkvTabs) ? element.tkvTabs : [];
  const ids = tabs.map((tab) => (tab && tab.id !== undefined ? String(tab.id) : ""));
  let activeId = element.tkvActiveTab ? String(element.tkvActiveTab) : "";
  if (!activeId && ids.length) {
    activeId = ids[0];
  }
  if (activeId && !ids.includes(activeId)) {
    activeId = ids[0] || "";
  }
  element.tkvActiveTab = activeId;
  tabList.querySelectorAll("button").forEach((button) => {
    button.classList.toggle("tkv-active", button.dataset.tkvNotebookTab === activeId);
  });
  tabs.forEach((tab, index) => {
    const tabId = tab && tab.id !== undefined ? String(tab.id) : `tab-${index}`;
    mountNotebookPane(content, registry, tabId, tabId === activeId);
  });
};

/**
 * Select a pane and optionally notify Python and virtual-event bindings.
 * @param {NotebookElement} element
 * @param {string} tabId
 * @param {boolean} notify
 * @param {WidgetRegistry} registry
 * @returns {void}
 */
const setNotebookActiveTab = (element, tabId, notify, registry) => {
  element.tkvActiveTab = tabId;
  updateNotebookActive(element, registry);
  if (notify) {
    if (window.tkvSendEvent && element.dataset.widgetId) {
      window.tkvSendEvent(element.dataset.widgetId, "tab-change", {
        id: tabId,
      });
    }
    const tabs = Array.isArray(element.tkvTabs) ? element.tkvTabs : [];
    const index = tabs.findIndex(
      (tab) => String(tab && tab.id !== undefined ? tab.id : "") === String(tabId),
    );
    /** @type {EventPayload} */
    const detail = { id: tabId };
    if (index >= 0) {
      detail.index = index;
    }
    element.dispatchEvent(new CustomEvent("NotebookTabChanged", { detail }));
  }
};

/**
 * Rebuild tab buttons, mount registered panes, and hide inactive content.
 * @param {NotebookElement} element
 * @param {WidgetRegistry} registry
 * @returns {void}
 */
const renderNotebook = (element, registry) => {
  const { tabs: tabList, content } = ensureNotebookStructure(element);
  const tabs = Array.isArray(element.tkvTabs) ? element.tkvTabs : [];
  const ids = tabs.map((tab) => (tab && tab.id !== undefined ? String(tab.id) : ""));
  let activeId = element.tkvActiveTab ? String(element.tkvActiveTab) : "";
  if (!activeId && ids.length) {
    activeId = ids[0];
  }
  if (activeId && !ids.includes(activeId)) {
    activeId = ids[0] || "";
  }
  element.tkvActiveTab = activeId;
  tabList.replaceChildren();
  tabs.forEach((tab, index) => {
    const tabId = tab && tab.id !== undefined ? String(tab.id) : `tab-${index}`;
    const label = tab && tab.text !== undefined ? String(tab.text) : `Tab ${index + 1}`;
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    button.dataset.tkvNotebookTab = tabId;
    if (tabId === activeId) {
      button.classList.add("tkv-active");
    }
    button.addEventListener("click", () =>
      setNotebookActiveTab(element, tabId, true, registry),
    );
    tabList.appendChild(button);
    mountNotebookPane(content, registry, tabId, tabId === activeId);
  });
};

/**
 * Update notebook tabs and reparent registered panes into its content host.
 * @param {NotebookElement} element
 * @param {WidgetProps} props
 * @param {Map<string, HTMLElement>} registry
 * @returns {void}
 */
export const applyNotebookProps = (element, props, registry) => {
  if (!element.classList.contains("tkv-notebook")) {
    return;
  }
  if (props.tabs !== undefined) {
    element.tkvTabs = props.tabs;
  }
  if (props.active !== undefined) {
    element.tkvActiveTab = props.active;
  }
  renderNotebook(element, registry);
};

/**
 * Create a notebook with separate tab and pane containers.
 * @returns {NotebookElement}
 */
export const createNotebookElement = () => {
  const element = document.createElement("div");
  element.style.display = "flex";
  element.style.flexDirection = "column";
  element.style.minWidth = "0";
  element.style.minHeight = "0";
  const { content } = ensureNotebookStructure(element);
  content.style.flex = "1";
  content.style.minWidth = "0";
  content.style.minHeight = "0";
  content.style.display = "flex";
  content.style.flexDirection = "column";
  return element;
};
