// ESLint checks our own source code (decision D2). The core rules below stop dynamic code
// evaluation, which the CSP (CSP-01) blocks at runtime. The typescript-eslint parser reads TS
// and TSX (packet 003, TypeScript 6). These rules need no type information.
import tseslint from "typescript-eslint";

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

export default [
  // The fixture holds eval on purpose. Its test lints it explicitly.
  { ignores: ["dist/", "scripts/fixtures/"] },
  { files: ["**/*.{js,mjs}"], languageOptions: { globals }, rules },
  {
    files: ["**/*.{ts,tsx}"],
    languageOptions: {
      globals,
      parser: tseslint.parser,
      parserOptions: { ecmaFeatures: { jsx: true } },
    },
    rules,
  },
];
