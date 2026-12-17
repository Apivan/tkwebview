import assert from "node:assert/strict";
import { test } from "node:test";

import * as utility from "../../src/tkwebview/internal/assets/utility.js";
import { createSocketBridge } from "../../src/tkwebview/internal/assets/socket.js";

class FakeWebSocket {
  static CONNECTING = 0;
  static OPEN = 1;
  static CLOSED = 3;
  static instances = [];

  constructor(url) {
    this.url = url;
    this.readyState = FakeWebSocket.CONNECTING;
    this.listeners = new Map();
    this.sent = [];
    FakeWebSocket.instances.push(this);
  }

  addEventListener(name, callback) {
    this.listeners.set(name, callback);
  }

  send(message) {
    this.sent.push(JSON.parse(message));
  }

  async emit(name, data) {
    await this.listeners.get(name)?.({ data });
  }
}

const makeFrame = () => {
  const id = new TextEncoder().encode("twv-1");
  const buffer = new ArrayBuffer(16 + id.length + 8);
  const view = new DataView(buffer);
  new Uint8Array(buffer).set(new TextEncoder().encode("TKWV"));
  view.setUint8(4, 1);
  view.setUint8(5, 1);
  view.setUint16(6, id.length);
  view.setUint32(8, 2);
  view.setUint32(12, 1);
  new Uint8Array(buffer, 16, id.length).set(id);
  new Uint8Array(buffer, 16 + id.length).set([255, 0, 0, 255, 0, 255, 0, 255]);
  return buffer;
};

test("utility normalization preserves unset values, zero, and shorthand", () => {
  assert.equal(
    utility.normalizeStyleClass("  TButton.primary  "),
    "TButton_dot_primary",
  );
  assert.equal(utility.normalizeStyleClass("  "), null);
  assert.equal(utility.normalizeStyleClass(undefined), null);
  assert.equal(utility.normalizeUniform(0), "0");
  assert.equal(utility.normalizeUniform(null), null);
  assert.deepEqual(utility.resolvePadding(3), [3]);
  assert.deepEqual(utility.resolvePadding([1, 2, 3, 4]), [1, 2, 3, 4]);
  assert.deepEqual(utility.resolveSpacing(0), [0, 0]);
  assert.deepEqual(utility.resolveSpacing([2, 4]), [2, 4]);
  assert.equal(utility.resolveSpacing(undefined), null);
});

test("utility applies external padding without changing the other axis", () => {
  const element = { style: { marginTop: "9px" } };
  utility.applyPadding(element, [2, 4], "x");
  assert.deepEqual(element.style, {
    marginLeft: "2px",
    marginRight: "4px",
    marginTop: "9px",
  });
  utility.applyPadding(element, [3], "y");
  assert.equal(element.style.marginTop, "3px");
  assert.equal(element.style.marginBottom, "3px");
  utility.applyPadding(element, null, "x");
  assert.equal(element.style.marginLeft, "2px");
});

test("utility chooses text units and caption nodes", () => {
  assert.deepEqual(utility.resolveSizeUnits({ tagName: "BUTTON" }), {
    width: "ch",
    height: "em",
  });
  assert.deepEqual(utility.resolveSizeUnits({ tagName: "DIV" }), {
    width: "px",
    height: "px",
  });
  const caption = {};
  const element = {
    tagName: "FIELDSET",
    querySelector: (selector) => (selector === "legend" ? caption : null),
  };
  assert.equal(utility.resolveTextTarget(element), caption);
  element.querySelector = () => null;
  assert.equal(utility.resolveTextTarget(element), null);
  element.tagName = "DIV";
  assert.equal(utility.resolveTextTarget(element), element);
});

test("socket queues events in order and reuses active connections", async (context) => {
  context.mock.method(globalThis, "WebSocket", function (url) {
    return new FakeWebSocket(url);
  });
  const bridge = createSocketBridge({ url: "ws://localhost/ws" });
  bridge.sendEvent("twv-1", "click");
  bridge.connect();
  const socket = FakeWebSocket.instances.at(-1);
  bridge.connect();
  assert.equal(FakeWebSocket.instances.at(-1), socket);
  bridge.sendEvent("twv-2", "change", { value: 0 });
  assert.equal(socket.sent.length, 0);

  socket.readyState = FakeWebSocket.OPEN;
  await socket.emit("open");
  assert.deepEqual(socket.sent, [
    { type: "event", id: "twv-1", event: "click", payload: {} },
    { type: "event", id: "twv-2", event: "change", payload: { value: 0 } },
  ]);
  await socket.emit("open");
  assert.equal(socket.sent.length, 2);
  bridge.sendEvent("twv-3", "click");
  assert.equal(socket.sent.length, 3);
  socket.readyState = FakeWebSocket.CLOSED;
  bridge.sendEvent("twv-4", "click");
  bridge.connect();
  const replacement = FakeWebSocket.instances.at(-1);
  assert.notEqual(replacement, socket);
  replacement.readyState = FakeWebSocket.OPEN;
  await replacement.emit("open");
  assert.equal(replacement.sent[0].id, "twv-4");
});

test("socket dispatches JSON, ArrayBuffer and Blob frames", async (context) => {
  context.mock.method(globalThis, "WebSocket", function (url) {
    return new FakeWebSocket(url);
  });
  const messages = [];
  const frames = [];
  const bridge = createSocketBridge({
    url: "ws://localhost/ws",
    onMessage: (message) => messages.push(message),
    onBinaryFrame: (frame) => frames.push(frame),
  });
  bridge.connect();
  const socket = FakeWebSocket.instances.at(-1);
  await socket.emit("message", JSON.stringify({ type: "destroy", id: "twv-1" }));
  assert.deepEqual(messages, [{ type: "destroy", id: "twv-1" }]);
  const buffer = makeFrame();
  await socket.emit("message", buffer);
  await socket.emit("message", new Blob([buffer]));
  assert.equal(frames.length, 2);
  assert.equal(frames[0].id, "twv-1");
  assert.equal(frames[0].width, 2);
  assert.equal(frames[0].height, 1);
  assert.equal(frames[0].pixels.buffer, buffer);
  assert.deepEqual([...frames[1].pixels], [255, 0, 0, 255, 0, 255, 0, 255]);
});

test("socket rejects malformed messages without dispatching frames", async (context) => {
  context.mock.method(globalThis, "WebSocket", function (url) {
    return new FakeWebSocket(url);
  });
  const warning = context.mock.method(console, "warn", () => {});
  const frames = [];
  const bridge = createSocketBridge({
    url: "ws://localhost/ws",
    onBinaryFrame: (frame) => frames.push(frame),
  });
  bridge.connect();
  const socket = FakeWebSocket.instances.at(-1);
  await socket.emit("message", "not JSON");
  assert.equal(warning.mock.callCount(), 1);
  for (const length of [0, 15, 18, 28]) {
    await socket.emit("message", makeFrame().slice(0, length));
  }
  for (const offset of [0, 4, 5]) {
    const buffer = makeFrame();
    new DataView(buffer).setUint8(offset, 0);
    await socket.emit("message", buffer);
  }
  await socket.emit("message", { unsupported: true });
  assert.deepEqual(frames, []);
});

test("socket does not dispatch invalid JSON command shapes", async (context) => {
  context.mock.method(globalThis, "WebSocket", function (url) {
    return new FakeWebSocket(url);
  });
  const messages = [];
  const bridge = createSocketBridge({
    url: "ws://localhost/ws",
    onMessage: (message) => messages.push(message),
  });
  bridge.connect();
  const socket = FakeWebSocket.instances.at(-1);
  for (const value of [
    null,
    [],
    {},
    { type: "destroy" },
    {
      type: "configure",
      id: "one",
      props: { rows: [{ id: "row", values: {} }] },
    },
  ]) {
    await socket.emit("message", JSON.stringify(value));
  }
  assert.deepEqual(messages, []);
});
