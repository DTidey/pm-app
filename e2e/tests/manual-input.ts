// Packet 063: keyboard focus checks and input counters of the automated manual sessions M1, M2,
// M3, M4 and M7 (AT-31.1, AT-31.2, AT-31.4, AT-31.7 and AT-136.9).
import { type BrowserContext, type Page, expect, test } from "@playwright/test";

export interface Focus {
  // True when no element has the focus (the page body or nothing).
  body: boolean;
  name: string;
  tag: string;
  // `:focus-visible` matches and the outline of web/src/styles.css shows (style and width).
  visible: boolean;
  // A native date field: the browser moves the focus to a segment in its own shadow tree and
  // draws its own segment highlight there. The page cannot style it, and the host does not match
  // `:focus-visible`, so the outline of the page does not show.
  dateField: boolean;
  detail: string;
}

// The focused element, its accessible name in short form and its focus indicator.
export function focusOf(page: Page): Promise<Focus> {
  return page.evaluate(() => {
    const element = document.activeElement;
    if (element === null || element === document.body || element === document.documentElement) {
      return { body: true, name: "", tag: "", visible: false, dateField: false, detail: "" };
    }
    const style = getComputedStyle(element);
    const width = Number.parseFloat(style.outlineWidth);
    const visible = element.matches(":focus-visible") && style.outlineStyle !== "none" && width >= 2;
    const field = element as HTMLInputElement;
    const label = field.labels !== undefined && field.labels !== null && field.labels.length > 0 ? field.labels[0].textContent : null;
    const name = element.getAttribute("aria-label") ?? label ?? element.textContent ?? "";
    const dateField = element.tagName === "INPUT" && field.type === "date";
    const detail = `focus-visible ${element.matches(":focus-visible")}, outline ${style.outlineStyle} ${style.outlineWidth}`;
    return { body: false, name: name.replace(/\s+/g, " ").trim(), tag: element.tagName.toLowerCase(), visible, dateField, detail };
  });
}

// The focus is on an element, and its focus indicator shows.
export async function expectVisibleFocus(page: Page, where: string): Promise<Focus> {
  const focus = await focusOf(page);
  expect(focus.body, `${where}: an element has the focus`).toBe(false);
  expect(focus.visible, `${where}: the focus indicator of ${focus.tag} "${focus.name}" shows`).toBe(true);
  return focus;
}

// A focus observation: an annotation of the test, and one line in the output of the run.
export function note(text: string): void {
  test.info().annotations.push({ type: "focus", description: text });
  console.log(`[focus] ${test.info().title}: ${text}`);
}

// After an action that removes or replaces the focused control, for example a create form that
// closes or a card that moves to another column. A focused element must show its indicator. When
// the focus fell to the page, the test records it as an annotation, so the run shows where the
// focus went. The next Tab of the journey then checks the indicator again.
export async function focusAfterAction(page: Page, where: string): Promise<Focus> {
  const focus = await focusOf(page);
  if (focus.body) {
    note(`${where}: the focus is on the page`);
    return focus;
  }
  expect(focus.visible, `${where}: the focus indicator of ${focus.tag} "${focus.name}" shows`).toBe(true);
  note(`${where}: ${focus.tag} "${focus.name}"`);
  return focus;
}

function matches(name: string, wanted: string | RegExp): boolean {
  return typeof wanted === "string" ? name === wanted : wanted.test(name);
}

// Press Tab (or Shift+Tab) until the focus is on the element with the name `wanted`. Every
// element that gets the focus on the way must show its focus indicator.
export async function tabTo(page: Page, wanted: string | RegExp, backwards = false, limit = 250): Promise<Focus> {
  const key = backwards ? "Shift+Tab" : "Tab";
  const path: string[] = [];
  for (let step = 0; step < limit; step += 1) {
    await page.keyboard.press(key);
    const focus = await focusOf(page);
    if (focus.body) {
      path.push("(page)");
      continue; // the focus left the page at its end, and the next Tab enters it again
    }
    path.push(focus.name);
    if (focus.dateField && !focus.visible) {
      note(`date field "${focus.name}": the browser segment highlight only (${focus.detail})`);
    } else {
      expect(focus.visible, `Tab step ${step + 1}: the focus indicator of ${focus.tag} "${focus.name}" shows (${focus.detail})`).toBe(true);
    }
    if (matches(focus.name, wanted)) {
      return focus;
    }
  }
  throw new Error(`Tab did not reach ${String(wanted)} in ${limit} steps: ${path.join(" > ")}`);
}

export interface InputCount {
  pointer: number;
  drag: number;
}

// Count the pointer presses and the drag starts in every page of the context. The count lives in
// the window, so a full page load starts it again. resetInput() starts it after the sign-in.
export async function countInput(context: BrowserContext): Promise<void> {
  await context.addInitScript(() => {
    const counts = { pointer: 0, drag: 0 };
    (window as unknown as { pmInput: typeof counts }).pmInput = counts;
    window.addEventListener("pointerdown", () => (counts.pointer += 1), true);
    window.addEventListener("dragstart", () => (counts.drag += 1), true);
  });
}

export async function resetInput(page: Page): Promise<void> {
  await page.evaluate(() => {
    const counts = (window as unknown as { pmInput: InputCount }).pmInput;
    counts.pointer = 0;
    counts.drag = 0;
    (window as unknown as { pmInputSince?: boolean }).pmInputSince = true;
  });
}

// The counts since resetInput(). Undefined when the page loaded again since then.
export function inputOf(page: Page): Promise<InputCount | undefined> {
  return page.evaluate(() => {
    const state = window as unknown as { pmInput?: InputCount; pmInputSince?: boolean };
    return state.pmInputSince === true ? state.pmInput : undefined;
  });
}
