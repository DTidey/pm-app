import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import type { Plugin } from "vite";
import { defineConfig } from "vitest/config";

// Packet 064, round 7 (AC15): the licence report of Vite lists only the packages of the JS chunks.
// These packages also ship code in the bundle, so the report gets their notices too. The build
// fails when a notice of a bundled package is missing.
const LICENCE_FILE = "third-party-licenses.md";
const EXTRA_NOTICES = [
  { name: "tailwindcss", file: "LICENSE", use: "the CSS bundle (Preflight and the utilities)" },
  { name: "vite", file: "LICENSE.md", use: "the module preload polyfill of the JS bundle" },
  { name: "rolldown", file: "LICENSE", use: "the runtime helpers of the JS bundle" },
];
const BUNDLED = [
  "@base-ui/react",
  "@base-ui/utils",
  "@floating-ui/utils",
  "cn",
  "lucide-react",
  "react",
  "react-dom",
  "scheduler",
  "tailwindcss",
  "vite",
  "rolldown",
];

// node:fs comes through a dynamic import, because the web package has no Node type definitions.
type ReadFile = { readFileSync(path: URL, encoding: "utf-8"): string };

async function notice(name: string, file: string, use: string): Promise<string> {
  const fs = (await import(/* @vite-ignore */ ["node", "fs"].join(":"))) as ReadFile;
  const folder = new URL(`./node_modules/${name}/`, import.meta.url);
  const data = JSON.parse(fs.readFileSync(new URL("package.json", folder), "utf-8")) as {
    version: string;
    license: string;
  };
  // Vite's LICENSE.md adds the licences of its own build dependencies. The bundle holds only Vite.
  const text = fs.readFileSync(new URL(file, folder), "utf-8").split("# Licenses of bundled")[0];
  return `\n## ${name} - ${data.version} (${data.license})\n\nUsed in ${use}.\n\n${text.trim()}\n`;
}

// Round 8: the bundled packages whose notice is missing. Vite writes a heading even without a
// licence file, so each heading needs licence text below it: a copyright or a permission line.
// The "Used in" line of an added notice is no licence text.
export function missingNotices(text: string): string[] {
  const sections = text.split("\n## ").slice(1);
  return BUNDLED.filter((name) => {
    const section = sections.find((part) => part.startsWith(`${name} - `));
    if (section === undefined) {
      return true;
    }
    const body = section
      .split("\n")
      .slice(1)
      .filter((line) => !line.startsWith("Used in "))
      .join("\n");
    return !/copyright|permission/i.test(body);
  });
}

function licenceNotices(): Plugin {
  return {
    name: "pm:licence-notices",
    apply: "build",
    generateBundle: {
      order: "post",
      async handler(_, bundle) {
        const report = bundle[LICENCE_FILE];
        if (report === undefined || report.type !== "asset") {
          this.error(`${LICENCE_FILE} is missing`);
        }
        let text = String(report.source);
        for (const extra of EXTRA_NOTICES) {
          text += await notice(extra.name, extra.file, extra.use);
        }
        const missing = missingNotices(text);
        if (missing.length > 0 || !text.includes("Copyright (c) Tailwind Labs")) {
          this.error(`licence notices missing: ${missing.join(", ") || "tailwindcss text"}`);
        }
        report.source = text;
      },
    },
  };
}

export default defineConfig({
  // Packet 013: the development server answers every page path, for example /projects/<id>,
  // with index.html. This is the Vite default, set here so that a test can check it.
  appType: "spa",
  // Packet 064: Tailwind CSS v4 builds the one packaged stylesheet (CSP-01, style-src 'self').
  plugins: [react(), tailwindcss(), licenceNotices()],
  // Packet 064: the "@/" import alias of shadcn/ui comes from the paths of tsconfig.json.
  resolve: { tsconfigPaths: true },
  // Packet 064, round 3: the build writes the licence notices of every bundled package (Vite 8
  // build.license) to dist/third-party-licenses.md, so the proxy image carries them.
  build: { license: { fileName: LICENCE_FILE } },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/testSetup.ts"],
  },
});
