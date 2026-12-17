type WidgetType =
  | "label"
  | "button"
  | "entry"
  | "text"
  | "checkbutton"
  | "radiobutton"
  | "spinbox"
  | "combobox"
  | "optionmenu"
  | "listbox"
  | "menubutton"
  | "separator"
  | "scrollbar"
  | "scale"
  | "progressbar"
  | "treeview"
  | "sizegrip"
  | "notebook"
  | "panedwindow"
  | "labelframe"
  | "frame"
  | "matplotlib"
  | "canvas"
  | "div"
  | "toplevel";

type LayoutManager = "pack" | "grid" | "place";

type SpacingValue = number | [number, number] | null;
type PaddingValue = number | [number, number] | [number, number, number, number] | null;

interface MenuItem {
  label?: string;
  separator?: boolean;
}

interface TreeviewRow {
  id: string;
  text?: string;
  values?: unknown[];
  parent?: string;
}

interface NotebookTab {
  id: string;
  text?: string;
}

interface CanvasItemOptions {
  fill?: string | null;
  outline?: string | null;
  width?: number | null;
  height?: number | null;
  dash?: Array<number> | string | number | null;
  start?: number | null;
  extent?: number | null;
  style?: string | null;
  text?: string;
  font_family?: string | null;
  font_size?: number | null;
  font_weight?: string | null;
  anchor?: string | null;
  justify?: string | null;
  capstyle?: string | null;
  joinstyle?: string | null;
  state?: string | null;
  image?: ImagePayload | string | null;
  window_id?: string;
  windowId?: string;
}

interface CanvasItem {
  id: string | number;
  type: "line" | "rectangle" | "oval" | "arc" | "polygon" | "text" | "image" | "window";
  coords?: number[];
  options?: CanvasItemOptions;
}

interface ImagePayload {
  src: string;
  width?: number | null;
  height?: number | null;
  alt?: string | null;
  name?: string | null;
}

interface WidgetProps {
  text?: string;
  title?: string | null;
  image?: ImagePayload | string | null;
  compound?: string | null;
  object_name?: string | null;
  class_derived?: string | null;
  style?: string | null;
  justify?: string | null;
  font_size?: number | null;
  font_weight?: string | null;
  font_family?: string | null;
  cursor?: string | null;
  background?: string | null;
  x?: number | null;
  y?: number | null;
  visible?: boolean | null;
  resizable?: string | null;
  overrideredirect?: boolean | null;
  min_width?: number | null;
  min_height?: number | null;
  max_width?: number | null;
  max_height?: number | null;
  value?: string | number | null;
  checked?: boolean;
  alternate?: boolean;
  group?: string;
  placeholder?: string | null;
  wrap?: string | null;
  wraplength?: number | null;
  width?: number | null;
  height?: number | null;
  rubberband?: RubberbandRect | null;
  highlightthickness?: number | null;
  padding?: PaddingValue;
  relief?: string | null;
  borderwidth?: number | null;
  grid_propagate?: boolean | null;
  disabled?: boolean | null;
  readonly?: boolean | null;
  invalid?: boolean | null;
  canvas_items?: CanvasItem[];
  scrollregion?: number[] | null;
  scroll_x?: number | null;
  scroll_y?: number | null;
  options?: string[];
  items?: MenuItem[] | Array<string | number>;
  min?: number | null;
  max?: number | null;
  step?: number | null;
  orient?: "horizontal" | "vertical" | string | null;
  columns?: Array<string | number>;
  headings?: Record<string, string>;
  rows?: TreeviewRow[];
  column_widths?: Record<string, number>;
  selection?: Array<string | number>;
  selectmode?: string | null;
  tabs?: NotebookTab[];
  active?: string | number | null;
}

interface PackProps {
  padx?: SpacingValue;
  pady?: SpacingValue;
  fill?: "x" | "y" | "both" | null;
  expand?: boolean | null;
  side?: string | null;
  anchor?: string | null;
  ipadx?: SpacingValue;
  ipady?: SpacingValue;
  before?: string | null;
  after?: string | null;
}

interface GridProps {
  row?: number;
  column?: number;
  rowspan?: number;
  columnspan?: number;
  padx?: SpacingValue;
  pady?: SpacingValue;
  sticky?: string | null;
}

interface GridTrackConfig {
  /** Normalized track state; applyGridConfig defaults weight and minsize to 0. */
  weight: number;
  minsize: number;
  uniform: string | null;
}

interface GridConfig {
  rows: GridTrackConfig[];
  columns: GridTrackConfig[];
}

type PackAreaName = "top" | "bottom" | "left" | "right" | "center";

interface PackLayout {
  parent: HTMLElement;
  areas: Partial<Record<PackAreaName, HTMLDivElement>>;
  mode?: "grid" | "row" | "column";
}

/** Renderer-owned metadata; optional fields are installed by widget factories. */
interface WidgetElement extends HTMLElement {
  tkvTreeviewObserver?: ResizeObserver;
  tkvCanvasState?: TkCanvasState;
  tkvStyleClass?: string;
  tkvListboxHeight?: number | null;
  tkvNotebookTabs?: HTMLDivElement;
  tkvTabs?: NotebookTab[];
  tkvActiveTab?: string | number | null;
  tkvToplevelTitle?: HTMLDivElement;
  tkvToplevelHeader?: HTMLDivElement;
  tkvBackdrop?: HTMLDivElement;
  tkvPrevDisplay?: string;
  tkvConfigureObserver?: ResizeObserver;
  tkvConfigureInterval?: number;
  tkvCanvasElement?: HTMLCanvasElement;
  tkvCanvasObserver?: ResizeObserver;
  tkvCanvasLayer?: HTMLDivElement;
  tkvMatplotlibCanvas?: HTMLCanvasElement;
  tkvMatplotlibObserver?: ResizeObserver;
  tkvNotebookContent?: HTMLDivElement;
  tkvToplevelContent?: HTMLDivElement;
  tkvSelection?: Array<string | number>;
  tkvHeight?: number | null;
  tkvSelectmode?: string | null;
  tkvEventBindings?: Map<string, TkEventBindingEntry>;
  tkvTreeviewHasClickBinding?: boolean;
}

interface TreeviewElement extends WidgetElement {
  tkvTreeviewSelectionHandler?: (event: MouseEvent) => void;
  tkvColumns?: Array<string | number>;
  tkvColumnWidths?: Record<string, number>;
  tkvHeadings?: Record<string, string>;
  tkvRows?: TreeviewRow[];
  tkvSelectionAnchor?: string;
}

type ListboxElement = WidgetElement &
  HTMLSelectElement & {
    tkvItems?: WidgetProps["items"];
  };

interface NotebookElement extends WidgetElement {}

interface CanvasElement extends WidgetElement {}
interface PlotElement extends WidgetElement {}

interface ToplevelElement extends WidgetElement {}

interface BindingSpec {
  type?: "configure";
  domEvent?: string;
  focusable?: boolean;
  key?: string;
  button?: number;
  preventDefault?: boolean;
  ctrl?: boolean;
  shift?: boolean;
  alt?: boolean;
  meta?: boolean;
}

interface SpiderMetric {
  key: string;
  label?: string;
  min?: number;
  max?: number;
  step?: number;
  unit?: string;
}

interface SpiderMountOptions {
  metrics?: SpiderMetric[];
  values?: Record<string, number>;
  title?: string;
  subtitle?: string;
  seriesName?: string;
  buttonText?: string;
}

interface PlaceProps {
  x?: number | null;
  y?: number | null;
  relx?: number | null;
  rely?: number | null;
  relwidth?: number | null;
  relheight?: number | null;
  width?: number | null;
  height?: number | null;
  anchor?: string | null;
  bordermode?: string | null;
}

type LayoutProps = PackProps | GridProps | PlaceProps;

interface BaseMessage {
  type: string;
}

interface CreateMessage extends BaseMessage {
  type: "create";
  id: string;
  widget: string;
  parent?: string | null;
  props?: WidgetProps;
}

interface ConfigureMessage extends BaseMessage {
  type: "configure";
  id: string;
  props?: WidgetProps;
}

interface DestroyMessage extends BaseMessage {
  type: "destroy";
  id: string;
}

interface BindMessage extends BaseMessage {
  type: "bind";
  id: string;
  event: string;
}

interface FocusMessage extends BaseMessage {
  type: "focus";
  id: string;
}

interface JavaScriptMessage extends BaseMessage {
  type: "javascript";
  script: string;
}

interface ToplevelGrabMessage extends BaseMessage {
  type: "toplevel-grab";
  id: string;
}

interface ToplevelReleaseMessage extends BaseMessage {
  type: "toplevel-release";
  id: string;
}

interface ToplevelTransientMessage extends BaseMessage {
  type: "toplevel-transient";
  id: string;
  parent?: string | null;
}

interface DialogMessage extends BaseMessage {
  type: "dialog";
  id: string;
  dialog: string;
  payload?: DialogPayload;
}

interface LayoutMessageBase extends BaseMessage {
  type: "layout";
  id: string;
  parent?: string | null;
}

type LayoutMessage = LayoutMessageBase &
  (
    | { manager: "pack"; props?: PackProps }
    | { manager: "grid"; props?: GridProps }
    | { manager: "place"; props?: PlaceProps }
  );

interface LayoutForgetMessage extends BaseMessage {
  type: "layout-forget";
  id: string;
  manager?: LayoutManager;
}

interface GridConfigMessage extends BaseMessage {
  type: "grid-config";
  id: string;
  axis: "row" | "column";
  index: number;
  weight?: number | null;
  minsize?: number | null;
  uniform?: string | null;
}

type BridgeMessage =
  | CreateMessage
  | ConfigureMessage
  | DestroyMessage
  | BindMessage
  | FocusMessage
  | LayoutMessage
  | LayoutForgetMessage
  | GridConfigMessage
  | JavaScriptMessage
  | ToplevelGrabMessage
  | ToplevelReleaseMessage
  | ToplevelTransientMessage
  | DialogMessage;

interface EventPayload {
  [key: string]: unknown;
  type?: string;
  data?: unknown;
  /** Tree cells and custom events can carry arbitrary decoded JSON values. */
  value?: unknown;
  checked?: boolean;
  values?: Record<string, number>;
  source?: string;
  index?: number;
  label?: string;
  id?: string;
  row_id?: string;
  row_index?: number;
  column_id?: string;
  column_index?: number;
  row_text?: string;
  row_values?: unknown[];
  selection?: Array<string | number>;
  parent_id?: string;
  key?: string;
  code?: string;
  key_code?: number;
  repeat?: boolean;
  x?: number;
  y?: number;
  x_root?: number;
  y_root?: number;
  width?: number;
  height?: number;
  button?: number;
  buttons?: number;
  detail?: number;
  delta_x?: number;
  delta_y?: number;
  ctrl?: boolean;
  shift?: boolean;
  alt?: boolean;
  meta?: boolean;
  reason?: string;
  response?: string | boolean | null;
  rgb?: number[] | null;
  hex?: string | null;
  paths?: string[];
}

interface OutboundEventMessage extends BaseMessage {
  type: "event";
  id: string;
  event: string;
  payload: EventPayload;
}

/** A decoded TKWV v1 frame containing width * height * 4 RGBA bytes. */
interface BinaryFrame {
  id: string;
  width: number;
  height: number;
  pixels: Uint8Array;
}

interface SocketBridgeOptions {
  url: string;
  onMessage?: (message: BridgeMessage) => void;
  onBinaryFrame?: (frame: BinaryFrame) => void;
}

interface SocketBridge {
  connect(): void;
  sendEvent(id: string, event: string, payload?: EventPayload): void;
}

interface Window {
  tkvBridge: (message: BridgeMessage) => void;
  tkvSendEvent: (id: string, event: string, payload?: EventPayload) => void;
  Highcharts?: HighchartsAdapter;
  showSaveFilePicker?: (options: Record<string, unknown>) => Promise<FilePickerHandle>;
  showDirectoryPicker?: (
    options?: Record<string, unknown>,
  ) => Promise<FilePickerHandle>;
  showOpenFilePicker?: (
    options: Record<string, unknown>,
  ) => Promise<FilePickerHandle[]>;
}

/** Subset of the optional File System Access API used by the dialog adapter. */
interface FilePickerHandle {
  name: string;
}

/** Minimal boundary contract for the optional Highcharts dependency. */
interface HighchartsAdapter {
  chart(host: HTMLElement, options: Record<string, unknown>): SpiderChart;
}

interface SpiderChart {
  series: Array<{
    data: Array<{ y: number }>;
    setData(data: number[], redraw: boolean): void;
  }>;
  redraw(): void;
  destroy(): void;
  setSize(width: number, height: number, animation: boolean): void;
}

interface SpiderState {
  widgetId: string;
  host: HTMLElement;
  metrics: Required<SpiderMetric>[];
  values: Record<string, number>;
  chart: SpiderChart | null;
  emitScheduled: boolean;
  silent: boolean;
  lastSignature: string;
  lastWidth: number;
  lastHeight: number;
  resizeFrame: number | null;
  resizeObserver: ResizeObserver | null;
}

interface SpiderTooltipContext {
  points?: Array<{ index: number; point?: { index: number } }>;
  point?: { index: number; point?: { index: number } };
}

interface RubberbandRect {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

type WidgetRegistry = Map<string, WidgetElement>;
interface Point {
  x: number;
  y: number;
}
interface Dimensions {
  width: number;
  height: number;
}
interface RectMetrics extends Dimensions {
  left: number;
  top: number;
}
interface StickyFlags {
  hasN: boolean;
  hasS: boolean;
  hasE: boolean;
  hasW: boolean;
  stretchX: boolean;
  stretchY: boolean;
}
interface PackAreaConfig {
  row: string;
  column: string;
  direction: string;
}
interface TkEventBindingEntry {
  target: EventTarget;
  domEvent: string;
  handler: EventListener;
}
interface CanvasImageEntry {
  image: HTMLImageElement;
  loaded: boolean;
}
interface CanvasWindowEntry {
  wrapper: HTMLDivElement;
  widget: HTMLElement | null;
  windowId: string;
}
interface TkCanvasState {
  host: WidgetElement;
  canvas: HTMLCanvasElement;
  ctx: CanvasRenderingContext2D | null;
  items: CanvasItem[];
  scrollX: number;
  scrollY: number;
  scrollRegion: number[] | null;
  imageCache: Map<string, CanvasImageEntry>;
  windowItems: Map<string | number, CanvasWindowEntry>;
  windowLayer: HTMLDivElement | null;
  pendingWindowSync?: boolean;
}
interface PlotWebglState extends Dimensions {
  type: "webgl";
  gl: WebGLRenderingContext;
  program: WebGLProgram;
  positionLocation: number;
  texCoordLocation: number;
  textureLocation: WebGLUniformLocation | null;
  positionBuffer: WebGLBuffer;
  texCoordBuffer: WebGLBuffer;
  texture: WebGLTexture;
}
interface PlotCanvasState extends Dimensions {
  type: "2d";
  ctx: CanvasRenderingContext2D;
}
type PlotState = PlotWebglState | PlotCanvasState;
interface DialogNodes {
  dialog: HTMLDivElement;
  body: HTMLDivElement;
  actions: HTMLDivElement;
  titleEl: HTMLDivElement;
}
interface DialogPayload {
  title?: string | null;
  icon?: string | null;
  message?: string | null;
  buttons?: Array<{ id: string; label: string }>;
  cancel?: string | null;
  default?: string | null;
  color?: string | null;
  mode?: string | null;
  multiple?: boolean;
  initialdir?: string | null;
  initialfile?: string | null;
  defaultextension?: string | null;
  filetypes?: Array<[string, string]> | null;
  items?: MenuItem[];
  x?: number;
  y?: number;
  action?: string | null;
}
interface BrowserFile extends File {
  path?: string;
}
