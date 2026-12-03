// @vitest-environment node
// Packet 002-api-web-skeleton, AC10: the production build check for eval (CSP-01).
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, expect, test } from "vitest";

import { findEvalUses } from "./check-no-eval.mjs";

let dist;

beforeEach(() => {
  dist = mkdtempSync(join(tmpdir(), "pm-web-dist-"));
  mkdirSync(join(dist, "assets"));
});

afterEach(() => {
  rmSync(dist, { recursive: true, force: true });
});

function write(name, text) {
  writeFileSync(join(dist, name), text);
}

test.each([
  ["evaluate(", "evaluate(1);"],
  ["myFunction(", "myFunction(1);"],
  ["isFunction(", "isFunction(x);"],
  ["evalFoo(", "evalFoo(1);"],
  ["Functional(", "Functional(1);"],
  ["the word in a string", 'console.log("eval and Function");'],
  ["a property name", "const o = { evaluation: 1, isFunctionLike: 2 }; o.evaluation;"],
])("a name that only contains the text passes: %s", (_label, code) => {
  write("assets/index.js", code);
  expect(findEvalUses(dist)).toEqual([]);
});

test("a clean build passes", () => {
  write("assets/index.js", "const x = evaluate(1); isFunction(x); console.log(x);");
  write("index.html", '<script type="module" src="/assets/index.js"></script>');
  expect(findEvalUses(dist)).toEqual([]);
});

test.each([
  ["eval", "eval('1 + 1');"],
  ["eval with a space", "window.eval ('x');"],
  ["new Function", 'const f = new Function("return this");'],
  ["Function without new", 'const g = Function("return this")();'],
  ["indirect eval", '(0,eval)("1");'],
  ["indirect eval with spaces", '(0, eval) ("1");'],
  ["optional eval", 'eval?.("1");'],
  ["optional Function", 'Function?.("return 1");'],
  ["optional call with spaces", 'eval ?. ("1");'],
  ["comment before the call", 'eval/* x */("1");'],
  ["newline before the call", 'Function\n("return 1");'],
  ["eval.call", 'eval.call(null, "1");'],
  ["Function.apply", 'Function.apply(null, ["return 1"]);'],
  ["line comment before the call", 'eval // x\n("1");'],
  ["line comment without a space", 'eval//x\n("1");'],
  ["line comment before Function", 'new Function // x\n("return 1");'],
  ["extra parentheses around indirect eval", '((0,eval))("1");'],
  ["extra parentheses with spaces", '((0, eval)) ("1");'],
])("adversarial: %s fails", (_label, code) => {
  write("assets/index.js", "console.log(1);");
  write("assets/chunk.js", code);
  expect(findEvalUses(dist)).toEqual([join("assets", "chunk.js")]);
});

test("adversarial: an inline eval in the HTML fails", () => {
  write("assets/index.js", "console.log(1);");
  write("index.html", "<script>eval(location.hash)</script>");
  expect(findEvalUses(dist)).toEqual(["index.html"]);
});

test("adversarial: an empty build folder does not pass", () => {
  expect(() => findEvalUses(dist)).toThrow(/No JavaScript files/);
});

test("adversarial: a missing build folder does not pass", () => {
  expect(() => findEvalUses(join(dist, "missing"))).toThrow(/ENOENT/);
});
