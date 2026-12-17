import assert from "node:assert/strict";
import { test } from "node:test";

import { executeTrustedScript } from "../../src/tkwebview/internal/assets/script.js";

test("trusted-script adapter retains global execution and exception semantics", (context) => {
  context.after(() => {
    delete globalThis.__tkwebviewScriptTest;
  });
  executeTrustedScript("globalThis.__tkwebviewScriptTest = 42;");
  assert.equal(globalThis.__tkwebviewScriptTest, 42);
  assert.throws(() => executeTrustedScript('throw new Error("expected");'), /expected/);
});
