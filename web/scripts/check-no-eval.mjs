// CSP-01: the production build must not need 'unsafe-eval'.
// Fails when a built file calls eval() or the Function constructor (with or without `new`).
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

// The name `eval` or `Function` as a whole word, then optional whitespace, block comments or
// line comments, then a call: direct `eval(`, optional `eval?.(`, `eval.call(` or `eval.apply(`,
// or an indirect call where one or more `)` close groups first, as in `(0, eval)(` and
// `((0, eval))(`. `new Function(` contains `Function(`.
const GAP = String.raw`(?:\s|/\*[\s\S]*?\*/|//[^\n]*)*`;
export const EVAL_PATTERN = new RegExp(
  String.raw`\b(?:eval|Function)\b` +
    GAP +
    String.raw`(?:(?:\)` + GAP + String.raw`)+|\.` + GAP + String.raw`(?:call|apply))?` +
    GAP +
    String.raw`(?:\?\.)?` +
    GAP +
    String.raw`\(`,
);
const CHECKED_FILE = /\.(?:m?js|html)$/;

/** Return the built files (relative to distDir) that use eval or the Function constructor. */
export function findEvalUses(distDir) {
  const files = readdirSync(distDir, { recursive: true })
    .map(String)
    .filter((name) => CHECKED_FILE.test(name) && statSync(join(distDir, name)).isFile());
  if (!files.some((name) => name.endsWith(".js"))) {
    // An empty or wrong folder must not pass as "no eval".
    throw new Error(`No JavaScript files in ${distDir}. Run the production build first.`);
  }
  return files.filter((name) => EVAL_PATTERN.test(readFileSync(join(distDir, name), "utf8")));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const distDir = process.argv[2] ?? "dist";
  const uses = findEvalUses(distDir);
  if (uses.length > 0) {
    console.error(`eval or Function constructor found in ${distDir}: ${uses.join(", ")}`);
    process.exit(1);
  }
  console.log(`No eval or Function constructor in ${distDir}.`);
}
