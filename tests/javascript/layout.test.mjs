import assert from "node:assert/strict";
import { test } from "node:test";

import { createButtonElement } from "../../src/tkwebview/internal/assets/button.js";
import {
  applyGridConfig,
  applyGridLayout,
} from "../../src/tkwebview/internal/assets/grid.js";
import {
  applyInputRange,
  applyOrientation,
  resolveRangeValue,
} from "../../src/tkwebview/internal/assets/range.js";
import { resolveFiniteNumber } from "../../src/tkwebview/internal/assets/utility.js";

const replaceGlobal = (context, name, value) => {
  const descriptor = Object.getOwnPropertyDescriptor(globalThis, name);
  Object.defineProperty(globalThis, name, { value, configurable: true });
  context.after(() => {
    if (descriptor) {
      Object.defineProperty(globalThis, name, descriptor);
    } else {
      delete globalThis[name];
    }
  });
};

class FakeInput {
  type = "range";
  dataset = {};
  style = {};
  classes = new Set();
  classList = {
    toggle: (name, enabled) =>
      enabled ? this.classes.add(name) : this.classes.delete(name),
  };
}

test("numeric bridge conversion preserves zero and rejects non-finite values", () => {
  assert.equal(resolveFiniteNumber(0), 0);
  assert.equal(resolveFiniteNumber("12.5"), 12.5);
  for (const value of [null, undefined, NaN, Infinity, -Infinity, "invalid"]) {
    assert.equal(resolveFiniteNumber(value), null);
  }
});

test("range bounds preserve inverted Tk coordinates", (context) => {
  replaceGlobal(context, "HTMLInputElement", FakeInput);
  const element = new FakeInput();
  applyInputRange(element, 100, 0, 5);
  assert.equal(element.min, "0");
  assert.equal(element.max, "100");
  assert.equal(element.step, "5");
  assert.equal(element.dataset.tkvRangeInverted, "true");
  assert.equal(resolveRangeValue(element, 30), 70);
  assert.equal(resolveRangeValue(element, "30"), 70);

  applyInputRange(element, 0, 100, 1);
  assert.equal(element.dataset.tkvRangeInverted, undefined);
  assert.equal(resolveRangeValue(element, "30"), "30");
});

test("range controls ignore non-finite bounds and non-input elements", (context) => {
  replaceGlobal(context, "HTMLInputElement", FakeInput);
  const element = new FakeInput();
  applyInputRange(element, 0, 10, 1);
  applyInputRange(element, Infinity, NaN, -Infinity);
  assert.equal(element.min, "0");
  assert.equal(element.max, "10");
  assert.equal(element.step, "1");
  const other = { tagName: "DIV" };
  applyInputRange(other, 0, 10, 1);
  assert.deepEqual(other, { tagName: "DIV" });
});

test("orientation toggles both classes without disturbing other classes", () => {
  const element = new FakeInput();
  element.classes.add("tkv-widget");
  applyOrientation(element, "vertical");
  assert.deepEqual([...element.classes], ["tkv-widget", "tkv-vertical"]);
  applyOrientation(element, "horizontal");
  assert.deepEqual([...element.classes], ["tkv-widget", "tkv-horizontal"]);
});

test("grid tracks preserve sparse auto tracks and ignore fractional indices", () => {
  const element = { style: {} };
  applyGridConfig(element, { axis: "column", index: 2, weight: 2, minsize: 10 });
  assert.equal(element.style.gridTemplateColumns, "auto auto minmax(10px, 2fr)");
  for (const index of [-1, 1.5, NaN, Infinity]) {
    applyGridConfig(element, { axis: "column", index, weight: 9 });
  }
  assert.equal(element.style.gridTemplateColumns, "auto auto minmax(10px, 2fr)");
});

test("grid layout keeps asymmetric padding and explicit zero coordinates", () => {
  const parent = { style: {} };
  const element = { style: {}, dataset: {}, parentElement: parent };
  applyGridLayout(element, {
    row: 0,
    column: 0,
    padx: [2, 4],
    pady: 0,
    sticky: "nsew",
  });
  assert.equal(element.style.gridRow, "1 / span 1");
  assert.equal(element.style.gridColumn, "1 / span 1");
  assert.equal(element.style.marginLeft, "2px");
  assert.equal(element.style.marginRight, "4px");
  assert.equal(element.style.marginTop, "0px");
  assert.equal(element.style.alignSelf, "stretch");
  assert.equal(element.style.justifySelf, "stretch");
});

test("Tk buttons do not implicitly submit surrounding HTML forms", (context) => {
  replaceGlobal(context, "document", { createElement: () => ({}) });
  assert.equal(createButtonElement().type, "button");
});
