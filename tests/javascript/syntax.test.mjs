import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFile, readdir } from "node:fs/promises";
import { test } from "node:test";

const assets = new URL("../../src/tkwebview/internal/assets/", import.meta.url);

for (const filename of await readdir(assets)) {
  if (!filename.endsWith(".js")) {
    continue;
  }
  test(`${filename} parses as a browser ES module`, async () => {
    const source = await readFile(new URL(filename, assets), "utf8");
    const result = spawnSync(process.execPath, ["--input-type=module", "--check"], {
      input: source,
      encoding: "utf8",
    });
    assert.ifError(result.error);
    assert.equal(result.status, 0, result.stderr);
  });
  test(`${filename} documents its exported functions with JSDoc`, async () => {
    const source = await readFile(new URL(filename, assets), "utf8");
    for (const match of source.matchAll(/^export const (\w+) =/gm)) {
      const preceding = source.slice(0, match.index).trimEnd();
      const comment = preceding.slice(preceding.lastIndexOf("/**"));
      assert.ok(preceding.endsWith("*/"), `${match[1]} is missing JSDoc`);
      assert.match(comment, /@returns\s+\{[^}]+\}/, `${match[1]} needs a return type`);
    }
  });
}
