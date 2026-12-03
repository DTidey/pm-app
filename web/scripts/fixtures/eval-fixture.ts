// Test fixture for scripts/eslint-config.test.mjs: ESLint must reject this file.
// eslint.config.js ignores this folder, so `make lint` does not lint it.
export function run(code: string): unknown {
  return eval(code);
}
