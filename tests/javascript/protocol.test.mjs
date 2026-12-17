import assert from "node:assert/strict";
import { test } from "node:test";

import { parseBridgeMessage } from "../../src/tkwebview/internal/assets/protocol.js";

const validMessages = [
  { type: "create", id: "root", widget: "div" },
  { type: "create", id: "custom", widget: "custom-widget", parent: null, props: {} },
  { type: "configure", id: "entry", props: { value: null, disabled: false } },
  {
    type: "configure",
    id: "tree",
    props: {
      rows: [{ id: "one", values: [0, "Value"], parent: "" }],
      selection: ["one"],
    },
  },
  {
    type: "configure",
    id: "plot",
    props: { rubberband: { x0: 0, y0: 1, x1: 2, y1: 3 } },
  },
  {
    type: "configure",
    id: "menu",
    props: { items: [{ label: "Open" }, { separator: true }] },
  },
  {
    type: "configure",
    id: "canvas",
    props: {
      canvas_items: [
        {
          id: 1,
          type: "image",
          coords: [0, 0],
          options: { image: { src: "data:image/png;base64,AA==", width: 1 } },
        },
        {
          id: 2,
          type: "window",
          coords: [0, 0],
          options: { window_id: "embedded", width: 20 },
        },
      ],
    },
  },
  { type: "destroy", id: "one" },
  { type: "focus", id: "one" },
  { type: "bind", id: "one", event: "<Button-1>" },
  { type: "javascript", script: "void 0;" },
  { type: "toplevel-grab", id: "one" },
  { type: "toplevel-release", id: "one" },
  { type: "toplevel-transient", id: "one", parent: null },
  {
    type: "layout",
    id: "one",
    manager: "pack",
    props: { padx: [0, 2], fill: "both", expand: true },
  },
  {
    type: "layout",
    id: "one",
    manager: "grid",
    props: { row: 0, column: 1, sticky: "nsew" },
  },
  { type: "layout", id: "one", manager: "place", props: { x: 0, relwidth: 0.5 } },
  { type: "layout-forget", id: "one", manager: "grid" },
  {
    type: "grid-config",
    id: "one",
    axis: "column",
    index: 0,
    weight: 1,
    uniform: null,
  },
  {
    type: "dialog",
    id: "one",
    dialog: "messagebox",
    payload: {
      title: "Info",
      buttons: [{ id: "ok", label: "OK" }],
      default: null,
      cancel: null,
    },
  },
  {
    type: "dialog",
    id: "one",
    dialog: "filedialog",
    payload: {
      title: null,
      initialdir: null,
      initialfile: null,
      defaultextension: null,
      filetypes: null,
    },
  },
  { type: "dialog", id: "one", dialog: "colorchooser", payload: { color: null } },
];

for (const [index, message] of validMessages.entries()) {
  test(`protocol accepts valid ${message.type} command ${index + 1}`, () => {
    assert.deepEqual(parseBridgeMessage(JSON.stringify(message)), message);
  });
}

const invalidMessages = [
  null,
  [],
  "text",
  42,
  {},
  { type: "destroy" },
  { type: "unknown", id: "one" },
  { type: "create", id: "one", widget: [] },
  { type: "bind", id: "one", event: 2 },
  { type: "javascript", script: {} },
  { type: "configure", id: "one", props: { width: "wide" } },
  { type: "configure", id: "one", props: { disabled: "yes" } },
  { type: "configure", id: "one", props: { value: {} } },
  { type: "configure", id: "one", props: { rows: [{ id: "row", values: {} }] } },
  { type: "configure", id: "one", props: { image: { src: 42 } } },
  { type: "configure", id: "one", props: { tabs: [{ text: "No ID" }] } },
  {
    type: "configure",
    id: "one",
    props: {
      canvas_items: [{ id: 1, type: "image", options: { image: { src: false } } }],
    },
  },
  { type: "layout", id: "one", manager: "unknown" },
  { type: "layout", id: "one", manager: "pack", props: { expand: {} } },
  { type: "layout", id: "one", manager: "grid", props: { row: {} } },
  { type: "layout", id: "one", manager: "place", props: { relwidth: "full" } },
  { type: "grid-config", id: "one", axis: "diagonal", index: 0 },
  { type: "dialog", id: "one", dialog: "messagebox", payload: { buttons: ["OK"] } },
];
for (const [index, message] of invalidMessages.entries()) {
  test(`protocol rejects invalid command ${index + 1}`, () => {
    assert.equal(parseBridgeMessage(JSON.stringify(message)), null);
  });
}

test("protocol rejects non-finite numbers and prototype keys in widget data", () => {
  assert.equal(
    parseBridgeMessage(
      '{"type":"layout","id":"one","manager":"grid","props":{"row":1e400}}',
    ),
    null,
  );
  assert.equal(
    parseBridgeMessage(
      '{"type":"configure","id":"one","props":{"__proto__":{"unsafe":true}}}',
    ),
    null,
  );
  assert.equal({}.unsafe, undefined);
});

test("protocol preserves unknown metadata without treating it as typed widget data", () => {
  const message = {
    type: "configure",
    id: "one",
    props: { text: "Caption", future_metadata: { value: 1 } },
  };
  assert.deepEqual(parseBridgeMessage(JSON.stringify(message)), message);
});

test("protocol preserves JSON tree cell values for safe text rendering", () => {
  const message = {
    type: "configure",
    id: "tree",
    props: {
      rows: [{ id: "one", values: [null, true, { count: 1 }, ["nested"]] }],
    },
  };
  assert.deepEqual(parseBridgeMessage(JSON.stringify(message)), message);
});

test("protocol reports malformed JSON to its transport caller", () => {
  assert.throws(() => parseBridgeMessage("not JSON"), SyntaxError);
});
