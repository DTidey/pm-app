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
  TEAM_BOARDS,
  signedInText,
} from "./support";

// One report of the recorder in the page.
export interface Report {
  event: "pagehide" | "pageshow" | "first-frame" | "change" | "visibilitychange";
  persisted: boolean;
  path: string;
  text: string;
  // Round 5 (PM-37 A): the token of the pageshow that a pageshow or its first-frame report
  // belongs to: an ID of the document and the number of its pageshow events.
  show?: string;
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
    TEAM_BOARDS,
  ];
}

// The forbidden texts after sign-out: the signed-in texts and the data of the session (project
// names and task titles).
export function forbiddenTexts(person: SyntheticUser, sessionData: string[]): string[] {
  return [...new Set([...signedInOnlyTexts(person), ...sessionData])];
}

// Reports taken before the page paints and before the application reacts. Packet 034 round 2:
// Chromium fires visibilitychange on a document that enters or leaves the back-forward cache,
// before pageshow, so it is a snapshot of the same kind. The recorder adds a first-frame report
// after each of them, and that frame is what the browser shows.
export const BEFORE_PAINT: Report["event"][] = ["pageshow", "visibilitychange"];

export function isShown(report: Report): boolean {
  return !BEFORE_PAINT.includes(report.event);
}

// The reports that hold a forbidden text. The first frame after a snapshot and every change are
// what the browser shows.
export function leakingReports(reports: Report[], forbidden: string[]): Leak[] {
  return reports
    .filter(isShown)
    .map((report) => ({
      event: report.event,
      path: report.path,
      found: forbidden.filter((text) => report.text.includes(text)),
    }))
    .filter((leak) => leak.found.length > 0);
}

// Install the recorder in every document of the context. It reports pagehide and pageshow with
// `persisted`, the page text at the first frame after a pageshow, the page text after every
// change and at every visibilitychange. `accept` decides which reports count, for example only
// the reports after Back. Packet 034 round 2: the text of a report also holds the values of the
// visible form fields (inputs, text areas and selects), because a search term or a filter term
// lives in a field, not in innerText. Password fields and the Dex pages are left out: the Dex
// form holds what the person typed into the identity provider, not data of the application.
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
    const fieldValues = (): string[] => {
      if (location.pathname.startsWith("/dex")) {
        return [];
      }
      const fields = [
        ...Array.from(document.getElementsByTagName("input")),
        ...Array.from(document.getElementsByTagName("textarea")),
        ...Array.from(document.getElementsByTagName("select")),
      ];
      // A checkbox or a radio button holds a fixed value ("on"), not a text of the user.
      const skipped = ["password", "checkbox", "radio", "hidden"];
      return fields
        .filter((field) => !skipped.includes(field.type) && field.checkVisibility())
        .map((field) => field.value)
        .filter((value) => value !== "");
    };
    const send = (event: string, persisted = false, show?: string) =>
      void target.pmE2eReport?.({
        event,
        persisted,
        path: location.pathname,
        text: [document.body?.innerText ?? "", ...fieldValues()].join("\n"),
        show,
      });
    const documentId = Math.random().toString(36).slice(2);
    let shows = 0;
    // `value` and `hidden`: React writes the value attribute of a controlled field, and the app
    // hides a resumed page with the hidden attribute. Neither changes innerText by itself.
    new MutationObserver(() => send("change")).observe(document, {
      childList: true,
      subtree: true,
      characterData: true,
      attributes: true,
      attributeFilter: ["value", "hidden"],
    });
    // Round 3: a script can set `input.value` with no mutation and no event. A check in each
    // animation frame reports a change of the visible field values.
    let shownValues = "";
    const pollFields = () => {
      const values = fieldValues().join("\n");
      if (values !== shownValues) {
        shownValues = values;
        send("change");
      }
      requestAnimationFrame(pollFields);
    };
    requestAnimationFrame(pollFields);
    document.addEventListener("visibilitychange", () => {
      send("visibilitychange");
      if (document.visibilityState === "visible") {
        requestAnimationFrame(() => send("first-frame"));
      }
    });
    window.addEventListener("pagehide", (event) => send("pagehide", event.persisted));
    window.addEventListener("pageshow", (event) => {
      shows += 1;
      const show = `${documentId}:${shows}`;
      send("pageshow", event.persisted, show);
      requestAnimationFrame(() => send("first-frame", event.persisted, show));
    });
  });
}
