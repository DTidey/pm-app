// Packet 064, round 8 (AC15): the licence guard of the build. Each bundled package needs its
// heading and, under it, its licence text. The complete report comes from the real licence files.
import { expect, test } from "vitest";

import { missingNotices } from "../vite.config";
import baseUiReact from "../node_modules/@base-ui/react/LICENSE?raw";
import baseUiUtils from "../node_modules/@base-ui/utils/LICENSE?raw";
import cn from "../node_modules/cn/LICENSE?raw";
import floatingUtils from "../node_modules/@floating-ui/utils/LICENSE?raw";
import lucide from "../node_modules/lucide-react/LICENSE?raw";
import react from "../node_modules/react/LICENSE?raw";
import reactDom from "../node_modules/react-dom/LICENSE?raw";
import rolldown from "../node_modules/rolldown/LICENSE?raw";
import scheduler from "../node_modules/scheduler/LICENSE?raw";
import tailwind from "../node_modules/tailwindcss/LICENSE?raw";
import vite from "../node_modules/vite/LICENSE.md?raw";

const NOTICES: [string, string][] = [
  ["@base-ui/react", baseUiReact],
  ["@base-ui/utils", baseUiUtils],
  ["@floating-ui/utils", floatingUtils],
  ["cn", cn],
  ["lucide-react", lucide],
  ["react-dom", reactDom],
  ["react", react],
  ["scheduler", scheduler],
  ["tailwindcss", tailwind],
  ["vite", vite.split("# Licenses of bundled")[0]],
  ["rolldown", rolldown],
];

function report(notices: [string, string][]): string {
  const sections = notices.map(([name, text]) => `\n## ${name} - 1.0.0 (MIT)\n\n${text.trim()}\n`);
  return `# Licenses\n\nThe app bundles dependencies which contain the following licenses:\n${sections.join("")}`;
}

test("the complete report passes the guard", () => {
  expect(missingNotices(report(NOTICES))).toEqual([]);
});

test("a heading without its licence text fails the guard", () => {
  const notices = NOTICES.map(([name, text]): [string, string] => [name, name === "react" ? "" : text]);
  expect(missingNotices(report(notices))).toEqual(["react"]);
});

test("a heading with only the use line of an added notice fails the guard", () => {
  const notices = NOTICES.map(([name, text]): [string, string] => [
    name,
    name === "tailwindcss" ? "Used in the CSS bundle (Preflight and the utilities)." : text,
  ]);
  expect(missingNotices(report(notices))).toEqual(["tailwindcss"]);
});

test("a missing heading fails the guard", () => {
  expect(missingNotices(report(NOTICES.filter(([name]) => name !== "cn")))).toEqual(["cn"]);
});
