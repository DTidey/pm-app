// ESLint checks our own source code (decision D2). The core rules below stop dynamic code
// evaluation, which the CSP (CSP-01) blocks at runtime. typescript-eslint cannot run with
// TypeScript 7, so the Babel parser parses TS and TSX. These rules need no type information.
import babelParser from "@babel/eslint-parser";

const rules = {
  "no-eval": "error",
  "no-implied-eval": "error",
  "no-new-func": "error",
};

// no-implied-eval checks only references to these globals. Without the declarations, ESLint
// does not see them as globals and the rule finds nothing.
const globals = {
  execScript: "readonly",
  setInterval: "readonly",
  setTimeout: "readonly",
  window: "readonly",
};

function babel(plugins) {
  return {
    globals,
    parser: babelParser,
    parserOptions: {
      requireConfigFile: false,
      babelOptions: { babelrc: false, configFile: false, parserOpts: { plugins } },
    },
  };
}

export default [
  // The fixture holds eval on purpose. Its test lints it explicitly.
  { ignores: ["dist/", "scripts/fixtures/"] },
  { files: ["**/*.{js,mjs}"], languageOptions: { globals }, rules },
  { files: ["**/*.ts"], languageOptions: babel(["typescript"]), rules },
  { files: ["**/*.tsx"], languageOptions: babel(["typescript", "jsx"]), rules },
];
