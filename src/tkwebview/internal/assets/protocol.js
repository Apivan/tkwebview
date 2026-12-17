/// <reference path="./typedef.d.ts" />

/** @typedef {(value: unknown) => boolean} ValueValidator */

/**
 * Exclude arrays and null before inspecting JSON object properties.
 * @param {unknown} value
 * @returns {value is Record<string, unknown>}
 */
const isRecord = (value) =>
  value !== null && typeof value === "object" && !Array.isArray(value);

/**
 * Validate a JSON string.
 * @param {unknown} value
 * @returns {boolean}
 */
const isString = (value) => typeof value === "string";
/**
 * Validate a finite JSON number.
 * @param {unknown} value
 * @returns {boolean}
 */
const isNumber = (value) => typeof value === "number" && Number.isFinite(value);
/**
 * Validate a JSON boolean.
 * @param {unknown} value
 * @returns {boolean}
 */
const isBoolean = (value) => typeof value === "boolean";
/**
 * Validate a widget identifier or scalar item.
 * @param {unknown} value
 * @returns {boolean}
 */
const isScalar = (value) => isString(value) || isNumber(value);

/**
 * Accept an explicit null in addition to a field's normal type.
 * @param {ValueValidator} validate
 * @returns {ValueValidator}
 */
const nullable = (validate) => (value) => value === null || validate(value);
/**
 * Validate every member of a JSON array.
 * @param {ValueValidator} validate
 * @returns {ValueValidator}
 */
const arrayOf = (validate) => (value) =>
  Array.isArray(value) && value.every((item) => validate(item));
/**
 * Validate values in a JSON dictionary.
 * @param {ValueValidator} validate
 * @returns {ValueValidator}
 */
const recordOf = (validate) => (value) =>
  isRecord(value) && Object.values(value).every(validate);

/**
 * Check known optional fields without discarding forward-compatible metadata. Required
 * fields are checked by the enclosing message or nested-object guard.
 * @param {unknown} value
 * @param {Record<string, ValueValidator>} fields
 * @returns {boolean}
 */
const matchesFields = (value, fields) =>
  isRecord(value) &&
  !Object.keys(value).some((key) =>
    ["__proto__", "constructor", "prototype"].includes(key),
  ) &&
  Object.entries(fields).every(
    ([key, validate]) => value[key] === undefined || validate(value[key]),
  );

const nullableString = nullable(isString);
const nullableNumber = nullable(isNumber);
const nullableBoolean = nullable(isBoolean);
const numbers = arrayOf(isNumber);
const scalars = arrayOf(isScalar);

/**
 * Validate the allowed cardinality of Tk spacing or internal padding.
 * @param {number[]} lengths
 * @returns {ValueValidator}
 */
const spacingOf = (lengths) => (value) =>
  value === null ||
  isNumber(value) ||
  (Array.isArray(value) && lengths.includes(value.length) && value.every(isNumber));
const spacing = spacingOf([2]);
const padding = spacingOf([2, 4]);

/** @satisfies {{[K in keyof ImagePayload]-?: ValueValidator}} */
const imageFields = {
  src: isString,
  width: nullableNumber,
  height: nullableNumber,
  alt: nullableString,
  name: nullableString,
};
/**
 * Validate structured images before the renderer reads their dimensions.
 * @param {unknown} value
 * @returns {boolean}
 */
const isImage = (value) =>
  value === null ||
  isString(value) ||
  (isRecord(value) && isString(value.src) && matchesFields(value, imageFields));

/** @satisfies {{[K in keyof CanvasItemOptions]-?: ValueValidator}} */
const canvasOptionFields = {
  fill: nullableString,
  outline: nullableString,
  width: nullableNumber,
  height: nullableNumber,
  dash: (value) =>
    value === null || isNumber(value) || isString(value) || numbers(value),
  start: nullableNumber,
  extent: nullableNumber,
  style: nullableString,
  text: isString,
  font_family: nullableString,
  font_size: nullableNumber,
  font_weight: nullableString,
  anchor: nullableString,
  justify: nullableString,
  capstyle: nullableString,
  joinstyle: nullableString,
  state: nullableString,
  image: isImage,
  window_id: isString,
  windowId: isString,
};
/**
 * Validate a drawable or embedded-window canvas item.
 * @param {unknown} value
 * @returns {boolean}
 */
const isCanvasItem = (value) =>
  isRecord(value) &&
  isScalar(value.id) &&
  typeof value.type === "string" &&
  ["line", "rectangle", "oval", "arc", "polygon", "text", "image", "window"].includes(
    value.type,
  ) &&
  matchesFields(value, {
    coords: numbers,
    options: (options) => matchesFields(options, canvasOptionFields),
  });

/**
 * Validate one menu entry.
 * @param {unknown} value
 * @returns {boolean}
 */
const isMenuItem = (value) =>
  isRecord(value) &&
  (isString(value.label) || value.separator === true) &&
  matchesFields(value, { label: isString, separator: isBoolean });
/**
 * Validate one flat tree row.
 * @param {unknown} value
 * @returns {boolean}
 */
const isTreeRow = (value) =>
  isRecord(value) &&
  isString(value.id) &&
  matchesFields(value, { text: isString, values: Array.isArray, parent: isString });
/**
 * Validate a notebook tab reference.
 * @param {unknown} value
 * @returns {boolean}
 */
const isTab = (value) =>
  isRecord(value) && isString(value.id) && matchesFields(value, { text: isString });
/**
 * Validate the four numeric corners of a plot selection.
 * @param {unknown} value
 * @returns {boolean}
 */
const isRubberband = (value) =>
  value === null ||
  (isRecord(value) && [value.x0, value.y0, value.x1, value.y1].every(isNumber));

/** @satisfies {{[K in keyof WidgetProps]-?: ValueValidator}} */
const widgetFields = {
  text: isString,
  title: nullableString,
  image: isImage,
  compound: nullableString,
  object_name: nullableString,
  class_derived: nullableString,
  style: nullableString,
  justify: nullableString,
  font_size: nullableNumber,
  font_weight: nullableString,
  font_family: nullableString,
  cursor: nullableString,
  background: nullableString,
  x: nullableNumber,
  y: nullableNumber,
  visible: nullableBoolean,
  resizable: nullableString,
  overrideredirect: nullableBoolean,
  min_width: nullableNumber,
  min_height: nullableNumber,
  max_width: nullableNumber,
  max_height: nullableNumber,
  value: nullable(isScalar),
  checked: isBoolean,
  alternate: isBoolean,
  group: isString,
  placeholder: nullableString,
  wrap: nullableString,
  wraplength: nullableNumber,
  width: nullableNumber,
  height: nullableNumber,
  rubberband: isRubberband,
  highlightthickness: nullableNumber,
  padding,
  relief: nullableString,
  borderwidth: nullableNumber,
  grid_propagate: nullableBoolean,
  disabled: nullableBoolean,
  readonly: nullableBoolean,
  invalid: nullableBoolean,
  canvas_items: arrayOf(isCanvasItem),
  scrollregion: nullable(numbers),
  scroll_x: nullableNumber,
  scroll_y: nullableNumber,
  options: arrayOf(isString),
  items: (value) => scalars(value) || arrayOf(isMenuItem)(value),
  min: nullableNumber,
  max: nullableNumber,
  step: nullableNumber,
  orient: nullableString,
  columns: scalars,
  headings: recordOf(isString),
  rows: arrayOf(isTreeRow),
  column_widths: recordOf(isNumber),
  selection: scalars,
  selectmode: nullableString,
  tabs: arrayOf(isTab),
  active: nullable(isScalar),
};

/** @satisfies {{[K in keyof PackProps]-?: ValueValidator}} */
const packFields = {
  padx: spacing,
  pady: spacing,
  fill: (value) => value === null || value === "x" || value === "y" || value === "both",
  expand: nullableBoolean,
  side: nullableString,
  anchor: nullableString,
  ipadx: spacing,
  ipady: spacing,
  before: nullableString,
  after: nullableString,
};
/** @satisfies {{[K in keyof GridProps]-?: ValueValidator}} */
const gridFields = {
  row: isNumber,
  column: isNumber,
  rowspan: isNumber,
  columnspan: isNumber,
  padx: spacing,
  pady: spacing,
  sticky: nullableString,
};
/** @satisfies {{[K in keyof PlaceProps]-?: ValueValidator}} */
const placeFields = {
  x: nullableNumber,
  y: nullableNumber,
  relx: nullableNumber,
  rely: nullableNumber,
  relwidth: nullableNumber,
  relheight: nullableNumber,
  width: nullableNumber,
  height: nullableNumber,
  anchor: nullableString,
  bordermode: nullableString,
};
/**
 * Validate two-element Tk file filters.
 * @param {unknown} value
 * @returns {boolean}
 */
const isFileType = (value) =>
  Array.isArray(value) && value.length === 2 && value.every(isString);
/**
 * Validate a message-box action.
 * @param {unknown} value
 * @returns {boolean}
 */
const isDialogButton = (value) =>
  isRecord(value) && isString(value.id) && isString(value.label);
/** @satisfies {{[K in keyof DialogPayload]-?: ValueValidator}} */
const dialogFields = {
  title: nullableString,
  icon: nullableString,
  message: nullableString,
  buttons: arrayOf(isDialogButton),
  cancel: nullableString,
  default: nullableString,
  color: nullableString,
  mode: nullableString,
  multiple: isBoolean,
  initialdir: nullableString,
  initialfile: nullableString,
  defaultextension: nullableString,
  filetypes: nullable(arrayOf(isFileType)),
  items: arrayOf(isMenuItem),
  x: isNumber,
  y: isNumber,
  action: nullableString,
};

/**
 * Validate the discriminant, required fields, and nested data before dispatch.
 * @param {unknown} value
 * @returns {value is BridgeMessage}
 */
const isBridgeMessage = (value) => {
  if (!isRecord(value) || typeof value.type !== "string") return false;
  if (value.type === "javascript") return isString(value.script);
  if (!isString(value.id)) return false;
  switch (value.type) {
    case "create":
      return (
        isString(value.widget) &&
        matchesFields(value, {
          parent: nullableString,
          props: (props) => matchesFields(props, widgetFields),
        })
      );
    case "configure":
      return matchesFields(value, {
        props: (props) => matchesFields(props, widgetFields),
      });
    case "destroy":
    case "focus":
    case "toplevel-grab":
    case "toplevel-release":
      return true;
    case "bind":
      return isString(value.event);
    case "toplevel-transient":
      return matchesFields(value, { parent: nullableString });
    case "dialog":
      return (
        isString(value.dialog) &&
        matchesFields(value, {
          payload: (payload) => matchesFields(payload, dialogFields),
        })
      );
    case "grid-config":
      return (
        (value.axis === "row" || value.axis === "column") &&
        isNumber(value.index) &&
        matchesFields(value, {
          weight: nullableNumber,
          minsize: nullableNumber,
          uniform: nullableString,
        })
      );
    case "layout-forget":
      return matchesFields(value, {
        manager: (manager) =>
          manager === "pack" || manager === "grid" || manager === "place",
      });
    case "layout": {
      if (!matchesFields(value, { parent: nullableString })) return false;
      const fields =
        value.manager === "pack"
          ? packFields
          : value.manager === "grid"
            ? gridFields
            : value.manager === "place"
              ? placeFields
              : null;
      return (
        fields !== null &&
        (value.props === undefined || matchesFields(value.props, fields))
      );
    }
    default:
      return false;
  }
};

/**
 * Decode JSON at the untyped transport boundary; reject invalid widget data. Syntax
 * errors remain exceptions so callers can report malformed frames.
 * @param {string} text
 * @returns {BridgeMessage | null}
 */
export const parseBridgeMessage = (text) => {
  /** @type {unknown} */
  const value = JSON.parse(text);
  return isBridgeMessage(value) ? value : null;
};
