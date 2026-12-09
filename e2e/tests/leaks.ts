// The N-017 leak check of the Back test (packet 015, review rounds 2 and 4): a recorder in every
// document of a browser context, and the matcher that finds signed-in content in its reports.
// `leak-check.spec.ts` proves the matcher on static pages, without the stack.
import type { BrowserContext } from "@playwright/test";

import {
  ALL_PROJECTS,
  CREATE_PROJECT,
  CREATE_TASK,
  MY_TASKS,
  SEARCH_PROJECTS,
  SIGN_OUT,
  SIGN_OUT_FAILED,
  SIGNED_IN_PREFIX,
  type SyntheticUser,
  signedInText,
} from "./support";

// One report of the recorder in the page.
export interface Report {
  event: "pagehide" | "pageshow" | "first-frame" | "change";
  persisted: boolean;
  path: string;
  text: string;
}

export interface Leak {
  event: Report["event"];
  path: string;
  found: string[];
}

// Every text that the application renders only for this signed-in user, as rendered (case
// exact): the user bar with the name and the role label, the "Sign out" control, the sign-out
// error, and the screen controls that the steps use. The signed-out shell ("pm-app",
// "Loading.", "Sign in") and the Dex pages hold none of them.
export function signedInOnlyTexts(person: SyntheticUser): string[] {
  return [
    signedInText(person),
    SIGNED_IN_PREFIX,
    person.username,
    person.email,
    person.role,
    SIGN_OUT,
    SIGN_OUT_FAILED,
    CREATE_PROJECT,
    CREATE_TASK,
    ALL_PROJECTS,
    MY_TASKS,
    SEARCH_PROJECTS,
  ];
}

// The forbidden texts after sign-out: the signed-in texts and the data of the session (project
// names and task titles).
export function forbiddenTexts(person: SyntheticUser, sessionData: string[]): string[] {
  return [...new Set([...signedInOnlyTexts(person), ...sessionData])];
}

// The reports that hold a forbidden text. A `pageshow` report is taken before the page paints
// and before the application reacts, so it is not a leak. The first frame after it and every
// change are what the browser shows.
export function leakingReports(reports: Report[], forbidden: string[]): Leak[] {
  return reports
    .filter((report) => report.event !== "pageshow")
    .map((report) => ({
      event: report.event,
      path: report.path,
      found: forbidden.filter((text) => report.text.includes(text)),
    }))
    .filter((leak) => leak.found.length > 0);
}

// Install the recorder in every document of the context. It reports pagehide and pageshow with
// `persisted`, the page text at the first frame after a pageshow, and the page text after every
// change. `accept` decides which reports count, for example only the reports after Back.
export async function installRecorder(
  context: BrowserContext,
  reports: Report[],
  accept: () => boolean,
): Promise<void> {
  await context.exposeBinding("pmE2eReport", (_source, report: Report) => {
    if (accept()) {
      reports.push(report);
    }
  });
  await installRecorderScript(context);
}

// The recorder script alone. The caller exposes the binding `pmE2eReport` first (packet 034:
// browser-state.ts binds each report to the tab that sent it).
export async function installRecorderScript(context: BrowserContext): Promise<void> {
  await context.addInitScript(() => {
    const target = window as unknown as { pmE2eReport?: (report: unknown) => Promise<void> };
    const send = (event: string, persisted = false) =>
      void target.pmE2eReport?.({
        event,
        persisted,
        path: location.pathname,
        text: document.body?.innerText ?? "",
      });
    new MutationObserver(() => send("change")).observe(document, {
      childList: true,
      subtree: true,
      characterData: true,
    });
    window.addEventListener("pagehide", (event) => send("pagehide", event.persisted));
    window.addEventListener("pageshow", (event) => {
      send("pageshow", event.persisted);
      requestAnimationFrame(() => send("first-frame", event.persisted));
    });
  });
}
