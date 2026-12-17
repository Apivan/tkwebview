/// <reference path="./typedef.d.ts" />

/**
 * Constrain the tree host while allowing its viewport to scroll.
 * @param {TreeviewElement} element
 * @returns {void}
 */
const applyTreeviewContainerStyle = (element) => {
  if (!element) {
    return;
  }
  element.style.position = "relative";
  element.style.overflow = "hidden";
  element.style.minHeight = "0";
  element.style.minWidth = "0";
};

/**
 * Keep a scrollable viewport fitted to the available tree host bounds.
 * @param {HTMLElement | null} viewport
 * @returns {void}
 */
const applyTreeviewViewportStyle = (viewport) => {
  if (!(viewport instanceof HTMLElement)) {
    return;
  }
  viewport.style.position = "absolute";
  viewport.style.top = "0";
  viewport.style.right = "0";
  viewport.style.bottom = "0";
  viewport.style.left = "0";
  viewport.style.overflow = "auto";
  viewport.style.minHeight = "0";
  viewport.style.minWidth = "0";
};

/**
 * Create or reuse a viewport, preserving an already-rendered table.
 * @param {TreeviewElement} element
 * @returns {HTMLElement}
 */
const ensureTreeviewViewport = (element) => {
  applyTreeviewContainerStyle(element);
  const existing = element.querySelector(".tkv-treeview-viewport");
  const viewport =
    existing instanceof HTMLElement ? existing : document.createElement("div");
  if (!(existing instanceof HTMLElement)) {
    viewport.classList.add("tkv-treeview-viewport");
    applyTreeviewViewportStyle(viewport);
    const existingTable = element.querySelector("table");
    if (existingTable && existingTable.parentElement !== viewport) {
      viewport.appendChild(existingTable);
    }
    element.appendChild(viewport);
  } else {
    applyTreeviewViewportStyle(viewport);
  }
  return viewport;
};

/**
 * Create table header/body sections once and reuse them for row updates.
 * @param {TreeviewElement} element
 * @returns {HTMLTableElement}
 */
const ensureTreeviewStructure = (element) => {
  const viewport = ensureTreeviewViewport(element);
  let table = viewport.querySelector("table");
  if (!table) {
    table = document.createElement("table");
    table.classList.add("tkv-treeview-table");
    table.appendChild(document.createElement("thead"));
    table.appendChild(document.createElement("tbody"));
    viewport.appendChild(table);
  }
  return table;
};

/**
 * Install default click selection unless Python owns the click binding.
 * @param {TreeviewElement} element
 * @returns {void}
 */
const registerTreeviewSelectionHandler = (element) => {
  if (!element || element.tkvTreeviewSelectionHandler) {
    return;
  }
  /**
   * Select an unbound row using the default mouse behavior.
   * @param {MouseEvent} event
   * @returns {void}
   */
  const handler = (event) => {
    if (element.tkvTreeviewHasClickBinding) {
      return;
    }
    const payload = resolveTreeviewEventPayload(element, event);
    if (!payload || !payload.row_id) {
      return;
    }
    updateTreeviewSelection(element, payload.row_id, event);
  };
  element.tkvTreeviewSelectionHandler = handler;
  element.addEventListener("click", handler);
};

/**
 * Create a treeview viewport and track row-size changes.
 * @returns {TreeviewElement}
 */
export const createTreeviewElement = () => {
  /** @type {TreeviewElement} */
  const element = document.createElement("div");
  const table = ensureTreeviewStructure(element);
  // Row metrics change when fonts load or previously hidden tabs become visible.
  element.tkvTreeviewObserver = new ResizeObserver(() => applyTreeviewHeight(element));
  element.tkvTreeviewObserver.observe(table);
  registerTreeviewSelectionHandler(element);
  return element;
};

/**
 * Read row data defensively before the initial property message arrives.
 * @param {TreeviewElement} element
 * @returns {TreeviewRow[]}
 */
const normalizeTreeviewRows = (element) =>
  Array.isArray(element.tkvRows) ? element.tkvRows : [];

/**
 * Read configured data columns without including the implicit tree column.
 * @param {TreeviewElement} element
 * @returns {Array<string | number>}
 */
const normalizeTreeviewColumns = (element) =>
  Array.isArray(element.tkvColumns) ? element.tkvColumns : [];

/**
 * Find row metadata and display index, reporting an unknown row explicitly.
 * @param {TreeviewElement} element
 * @param {string} rowId
 * @returns {{rowIndex: number, row: TreeviewRow | null}}
 */
const resolveTreeviewRowData = (element, rowId) => {
  const rows = normalizeTreeviewRows(element);
  const rowIndex = rows.findIndex((row) => String(row.id) === rowId);
  if (rowIndex < 0) {
    return { rowIndex: -1, row: null };
  }
  return { rowIndex, row: rows[rowIndex] };
};

/**
 * Map a clicked cell to its Tk tree/data column identifier.
 * @param {TreeviewElement} element
 * @param {HTMLTableRowElement} rowElement
 * @param {EventTarget | null} eventTarget
 * @returns {{columnIndex: number, columnId: string}}
 */
const resolveTreeviewColumn = (element, rowElement, eventTarget) => {
  if (!(eventTarget instanceof Element)) {
    return { columnIndex: 0, columnId: "#0" };
  }
  const cell = eventTarget.closest("td");
  const columnIndex = cell && cell.parentElement === rowElement ? cell.cellIndex : 0;
  if (columnIndex <= 0) {
    return { columnIndex: 0, columnId: "#0" };
  }
  const columns = normalizeTreeviewColumns(element);
  const columnValue = columns[columnIndex - 1];
  const columnId =
    columnValue !== undefined ? String(columnValue) : String(columnIndex - 1);
  return { columnIndex, columnId };
};

/**
 * Resolve the clicked row and column, returning null outside body rows.
 * @param {TreeviewElement} element
 * @param {Event | null} event
 * @returns {EventPayload | null}
 */
export const resolveTreeviewEventPayload = (element, event) => {
  if (!event) {
    return null;
  }
  const target =
    event.target instanceof Element
      ? event.target
      : event.target instanceof Node
        ? event.target.parentElement
        : null;
  if (!target) {
    return null;
  }
  const rowElement = target.closest("tr");
  if (!rowElement || rowElement.parentElement?.tagName !== "TBODY") {
    return null;
  }
  const rowId = rowElement.dataset.rowId ? String(rowElement.dataset.rowId) : "";
  if (!rowId) {
    return null;
  }
  const { rowIndex, row } = resolveTreeviewRowData(element, rowId);
  const { columnIndex, columnId } = resolveTreeviewColumn(element, rowElement, target);
  let value;
  if (row) {
    if (columnIndex === 0) {
      value = row.text !== undefined ? row.text : "";
    } else if (Array.isArray(row.values)) {
      value = row.values[columnIndex - 1];
    }
  }
  if (value === undefined) {
    const cell = target.closest("td");
    value = cell ? cell.textContent : "";
  }
  const rowText = row && row.text !== undefined ? String(row.text) : "";
  const rowValues = row && Array.isArray(row.values) ? row.values : [];
  /** @type {EventPayload} */
  const payload = {
    row_id: rowId,
    row_index: rowIndex >= 0 ? rowIndex : undefined,
    column_id: columnId,
    column_index: columnIndex,
    row_text: rowText,
    row_values: rowValues,
    value,
  };
  if (row && row.parent !== undefined) {
    payload.parent_id = String(row.parent);
  }
  return payload;
};

/**
 * Normalize selected row identifiers to strings without changing order.
 * @param {TreeviewElement} element
 * @returns {string[]}
 */
const normalizeTreeviewSelection = (element) =>
  Array.isArray(element.tkvSelection)
    ? element.tkvSelection.map((item) => String(item))
    : [];

/**
 * Compare selection order as well as membership before emitting an event.
 * @param {string[]} first
 * @param {string[]} second
 * @returns {boolean}
 */
const selectionsEqual = (first, second) => {
  if (first.length !== second.length) {
    return false;
  }
  return first.every((value, index) => value === second[index]);
};

/**
 * Normalize tree selection behavior, defaulting an unset mode to extended.
 * @param {TreeviewElement} element
 * @returns {string}
 */
const resolveSelectmode = (element) => {
  const raw = element.tkvSelectmode;
  if (raw === undefined || raw === null || raw === "") {
    return "extended";
  }
  const value = String(raw).toLowerCase();
  if (["browse", "extended", "multiple", "none"].includes(value)) {
    return value;
  }
  return "extended";
};

/**
 * Apply browse, toggle, or anchored-range selection and emit TreeviewSelect.
 * @param {TreeviewElement} element
 * @param {string} rowId
 * @param {MouseEvent | null} [event]
 * @returns {string[]} Selected row identifiers in display order.
 */
export const updateTreeviewSelection = (element, rowId, event) => {
  const selectmode = resolveSelectmode(element);
  const rows = normalizeTreeviewRows(element);
  const rowIds = rows.map((row) => String(row.id));
  if (!rowIds.includes(rowId)) {
    return normalizeTreeviewSelection(element);
  }
  if (selectmode === "none") {
    return normalizeTreeviewSelection(element);
  }
  const currentSelection = normalizeTreeviewSelection(element).filter((id) =>
    rowIds.includes(id),
  );
  const isMulti = selectmode === "extended" || selectmode === "multiple";
  /** @type {string[]} */
  let nextSelection;
  if (isMulti && event && (event.ctrlKey || event.metaKey)) {
    const selectionSet = new Set(currentSelection);
    if (selectionSet.has(rowId)) {
      selectionSet.delete(rowId);
    } else {
      selectionSet.add(rowId);
    }
    nextSelection = rowIds.filter((id) => selectionSet.has(id));
  } else if (isMulti && event && event.shiftKey) {
    const anchor = element.tkvSelectionAnchor
      ? String(element.tkvSelectionAnchor)
      : rowId;
    const anchorIndex = rowIds.indexOf(anchor);
    const rowIndex = rowIds.indexOf(rowId);
    if (anchorIndex >= 0 && rowIndex >= 0) {
      const start = Math.min(anchorIndex, rowIndex);
      const end = Math.max(anchorIndex, rowIndex);
      nextSelection = rowIds.slice(start, end + 1);
    } else {
      nextSelection = [rowId];
    }
  } else {
    nextSelection = [rowId];
  }
  element.tkvSelectionAnchor = rowId;
  if (!selectionsEqual(currentSelection, nextSelection)) {
    element.tkvSelection = nextSelection;
    syncTreeviewSelection(element);
    const rowIndex = rowIds.indexOf(rowId);
    /** @type {EventPayload} */
    const detail = {
      selection: nextSelection,
      row_id: rowId,
    };
    if (rowIndex >= 0) {
      detail.row_index = rowIndex;
    }
    element.dispatchEvent(new CustomEvent("TreeviewSelect", { detail }));
  }
  return nextSelection;
};

/**
 * Toggle selected-row classes on existing rows without rebuilding the table.
 * @param {TreeviewElement} element
 * @returns {void}
 */
const syncTreeviewSelection = (element) => {
  const table = ensureTreeviewStructure(element);
  const tbody = table.querySelector("tbody");
  if (!tbody) {
    return;
  }
  const selectionSet = new Set(
    (element.tkvSelection || []).map((item) => String(item)),
  );
  Array.from(tbody.children).forEach((tr) => {
    if (!(tr instanceof HTMLTableRowElement)) {
      return;
    }
    tr.classList.toggle("tkv-selected", selectionSet.has(tr.dataset.rowId || ""));
  });
};

/**
 * Rebuild headings and rows as text nodes while restoring selected-row classes.
 * @param {TreeviewElement} element
 * @returns {void}
 */
const renderTreeview = (element) => {
  const table = ensureTreeviewStructure(element);
  const columns = element.tkvColumns || [];
  const headings = element.tkvHeadings || {};
  const rows = element.tkvRows || [];
  const widths = element.tkvColumnWidths || {};
  const selectionSet = new Set(
    (element.tkvSelection || []).map((item) => String(item)),
  );
  const thead = table.querySelector("thead");
  const tbody = table.querySelector("tbody");
  if (!thead || !tbody) {
    return;
  }
  thead.replaceChildren();
  const headRow = document.createElement("tr");
  const firstHeader = document.createElement("th");
  firstHeader.textContent = headings["#0"] || "";
  if (widths["#0"]) {
    firstHeader.style.width = `${Number(widths["#0"])}px`;
  }
  headRow.appendChild(firstHeader);
  columns.forEach((column) => {
    const key = String(column);
    const th = document.createElement("th");
    th.textContent = headings[key] ?? key;
    if (widths[key]) {
      th.style.width = `${Number(widths[key])}px`;
    }
    headRow.appendChild(th);
  });
  thead.appendChild(headRow);
  tbody.replaceChildren();
  rows.forEach((row) => {
    const tr = document.createElement("tr");
    const rowId = row && row.id !== undefined ? String(row.id) : "";
    tr.dataset.rowId = rowId;
    if (selectionSet.has(rowId)) {
      tr.classList.add("tkv-selected");
    }
    const firstCell = document.createElement("td");
    firstCell.textContent = row && row.text !== undefined ? row.text : "";
    tr.appendChild(firstCell);
    const values = row && Array.isArray(row.values) ? row.values : [];
    values.forEach((value) => {
      const td = document.createElement("td");
      td.textContent = value !== undefined && value !== null ? String(value) : "";
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  });
};

/**
 * Measure the requested visible row count using current font metrics.
 * @param {TreeviewElement} element
 * @returns {void}
 */
const applyTreeviewHeight = (element) => {
  const height = element.tkvHeight;
  const table = ensureTreeviewStructure(element);
  const viewport = table.parentElement;
  element.style.maxHeight = "";
  element.style.minHeight = "";
  if (viewport) {
    viewport.style.overflowY = "";
    viewport.style.overflowX = "";
  }
  if (height === undefined || height === null) {
    if (viewport) {
      viewport.style.overflowY = "auto";
      viewport.style.overflowX = "auto";
    }
    return;
  }
  const thead = table.querySelector("thead");
  const tbody = table.querySelector("tbody");
  const headerHeight = thead ? thead.getBoundingClientRect().height : 0;
  const firstRow = tbody ? tbody.querySelector("tr") : null;
  let rowHeight = firstRow ? firstRow.getBoundingClientRect().height : 0;
  if (!rowHeight) {
    rowHeight = 24;
  }
  const targetHeight = headerHeight + rowHeight * Number(height);
  if (!Number.isFinite(targetHeight)) {
    return;
  }
  const heightValue = `${targetHeight}px`;
  element.style.minHeight = heightValue;
  element.style.maxHeight = heightValue;
  if (viewport) {
    viewport.style.overflowY = "scroll";
    viewport.style.overflowX = "auto";
  }
};

/**
 * Update tree data and selection, then measure the requested visible row count.
 * @param {TreeviewElement} element
 * @param {WidgetProps} props
 * @returns {void}
 */
export const applyTreeviewProps = (element, props) => {
  if (!element.classList.contains("tkv-treeview")) {
    return;
  }
  if (props.columns !== undefined) {
    element.tkvColumns = props.columns;
  }
  if (props.headings !== undefined) {
    element.tkvHeadings = props.headings;
  }
  if (props.rows !== undefined) {
    element.tkvRows = props.rows;
  }
  if (props.column_widths !== undefined) {
    element.tkvColumnWidths = props.column_widths;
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
  renderTreeview(element);
  applyTreeviewHeight(element);
};
