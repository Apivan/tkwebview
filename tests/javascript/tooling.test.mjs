import assert from "node:assert/strict";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { test } from "node:test";

import { ESLint } from "eslint";
import ts from "typescript";

const root = fileURLToPath(new URL("../../", import.meta.url));
const assets = path.join(root, "src/tkwebview/internal/assets");

test("ESLint rejects undocumented private helpers and missing JSDoc types", async () => {
  const eslint = new ESLint({ cwd: root });
  const [missing] = await eslint.lintText("const undocumented = (value) => value;", {
    filePath: path.join(assets, "button.js"),
  });
  assert.ok(
    missing.messages.some((message) => message.ruleId === "jsdoc/require-jsdoc"),
  );
  const [untyped] = await eslint.lintText(
    `
    /**
     * Return a supplied value.
     * @param value - Input value.
     * @returns The supplied value.
     */
    const untyped = (value) => value;
  `,
    { filePath: path.join(assets, "button.js") },
  );
  for (const rule of ["jsdoc/require-param-type", "jsdoc/require-returns-type"]) {
    assert.ok(
      untyped.messages.some((message) => message.ruleId === rule),
      rule,
    );
  }
});

test("ESLint rejects explicit any and unsafe dynamic assignments", async () => {
  const eslint = new ESLint({ cwd: root });
  const [result] = await eslint.lintText(
    `
    /**
     * Return an unsafe input.
     * @param {any} value - Unsafe value.
     * @returns {any}
     */
    const unsafe = (value) => value;
    const decoded = JSON.parse('{}');
  `,
    { filePath: path.join(assets, "button.js") },
  );
  for (const rule of [
    "jsdoc/reject-any-type",
    "@typescript-eslint/no-unsafe-assignment",
  ]) {
    assert.ok(
      result.messages.some((message) => message.ruleId === rule),
      rule,
    );
  }
});

test("ESLint rejects wildcard, Function, and suppressed type contracts", async () => {
  const eslint = new ESLint({ cwd: root });
  const fixtures = [
    ["/** @type {*} */\nconst value = 1;", "jsdoc/check-types"],
    [
      "/** @type {Function} */\nconst callback = () => {};",
      "jsdoc/reject-function-type",
    ],
    ["// @ts-ignore\nconst value = 1;", "@typescript-eslint/ban-ts-comment"],
    ["// @ts-expect-error\nconst value = 1;", "@typescript-eslint/ban-ts-comment"],
    ["// @ts-nocheck\nconst value = 1;", "@typescript-eslint/ban-ts-comment"],
    [
      "/** @param {number} value\n * @returns {number}\n */\nconst helper = (value) => value;",
      "jsdoc/require-description",
    ],
  ];
  for (const [source, rule] of fixtures) {
    const [result] = await eslint.lintText(source, {
      filePath: path.join(assets, "button.js"),
    });
    assert.ok(
      result.messages.some((message) => message.ruleId === rule),
      rule,
    );
  }
});

test("strict compiler accepts valid contracts and rejects invalid calls, nulls, and implicit any", () => {
  const configPath = path.join(root, "jsconfig.json");
  const config = ts.readConfigFile(configPath, ts.sys.readFile);
  assert.equal(config.error, undefined);
  const parsed = ts.parseJsonConfigFileContent(config.config, ts.sys, root);
  assert.equal(parsed.options.strict, true);
  assert.equal(parsed.options.checkJs, true);

  const fixture = path.join(assets, "__contract_test__.js");
  const inspect = (source) => {
    const host = ts.createCompilerHost(parsed.options);
    const original = host.getSourceFile.bind(host);
    host.getSourceFile = (
      filename,
      languageVersion,
      onError,
      shouldCreateNewSourceFile,
    ) =>
      path.resolve(filename) === fixture
        ? ts.createSourceFile(filename, source, languageVersion, true)
        : original(filename, languageVersion, onError, shouldCreateNewSourceFile);
    const program = ts.createProgram(
      [...parsed.fileNames, fixture],
      parsed.options,
      host,
    );
    return ts.getPreEmitDiagnostics(program);
  };
  const imports = `
    import { createButtonElement } from './button.js';
    import { applyInputRange } from './range.js';
  `;
  const valid = inspect(
    imports +
      `
    createButtonElement().disabled = true;
    applyInputRange(document.createElement('input'), 0, 100, 1);
    /** @type {WidgetProps} */
    const props = { value: null, selection: ['row'], image: {src: 'image.png'} };
    window.tkvBridge({type: 'create', id: 'one', widget: 'button', props});
  `,
  );
  assert.deepEqual(
    valid.map((diagnostic) =>
      ts.flattenDiagnosticMessageText(diagnostic.messageText, "\n"),
    ),
    [],
  );

  const invalid = inspect(
    imports +
      `
    createButtonElement().value = 2;
    applyInputRange(document.createElement('input'), 'zero', 100);
    /** @type {WidgetProps} */
    const props = { selection: 'not-an-array' };
    /** @type {ImagePayload | null} */
    const image = null;
    image.src;
    function untyped(value) { return value; }
  `,
  );
  const codes = new Set(
    invalid
      .filter(
        (diagnostic) =>
          diagnostic.file && path.resolve(diagnostic.file.fileName) === fixture,
      )
      .map((diagnostic) => diagnostic.code),
  );
  for (const code of [2322, 2345, 18047, 7006]) {
    assert.ok(codes.has(code), `Expected TypeScript diagnostic ${code}`);
  }
});
