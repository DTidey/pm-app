// @vitest-environment node
// Packet 002-api-web-skeleton, AC8: ESLint rejects dynamic code evaluation in our source code.
import { fileURLToPath } from "node:url";

import { ESLint } from "eslint";
import { expect, test } from "vitest";

const WEB = fileURLToPath(new URL("..", import.meta.url));
const FIXTURE = "scripts/fixtures/eval-fixture.ts";

function ruleIds(results) {
  return results.flatMap((result) => result.messages.map((message) => message.ruleId));
}

test("the fixture with eval fails lint when it is linted on purpose", async () => {
  const eslint = new ESLint({ cwd: WEB, ignore: false });
  const results = await eslint.lintFiles([FIXTURE]);
  expect(results[0].errorCount).toBe(1);
  expect(ruleIds(results)).toEqual(["no-eval"]);
});

// Packet 125: a real ESLint pass over the whole tree, so its time grows with the code.
// Measured 3.0-3.8 s alone and 3.0-5.8 s in the full suite (CI: 5.2 s). The default is 5 s.
const WHOLE_TREE_TIMEOUT_MS = 30_000;

test("the normal lint run ignores the fixture and finds no error", async () => {
  const eslint = new ESLint({ cwd: WEB });
  expect(await eslint.isPathIgnored(FIXTURE)).toBe(true);
  const results = await eslint.lintFiles(["src", "scripts"]);
  expect(results.map((result) => result.filePath).some((path) => path.includes("fixtures"))).toBe(
    false,
  );
  expect(results.reduce((sum, result) => sum + result.errorCount, 0)).toBe(0);
}, WHOLE_TREE_TIMEOUT_MS);

test.each([
  ["src/a.ts", 'export const run = (code: string): unknown => eval(code);', "no-eval"],
  ["src/b.tsx", 'export const f = new Function("return 1");', "no-new-func"],
  ["src/c.tsx", 'export const C = () => <p>{setTimeout("go()", 1)}</p>;', "no-implied-eval"],
  ["scripts/d.mjs", 'setInterval("go()", 5);', "no-implied-eval"],
])("adversarial: %s fails with %s", async (filePath, code, rule) => {
  const eslint = new ESLint({ cwd: WEB });
  const results = await eslint.lintText(code, { filePath });
  expect(ruleIds(results)).toEqual([rule]);
  expect(results[0].errorCount).toBe(1);
});
