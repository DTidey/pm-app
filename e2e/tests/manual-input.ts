// Packet 063: keyboard focus checks and input counters of the automated manual sessions M1, M2,
// M3, M4 and M7 (AT-31.1, AT-31.2, AT-31.4, AT-31.7 and AT-136.9).
import { type BrowserContext, type Locator, type Page, expect, test } from "@playwright/test";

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
// closes. Manual M1 says "The focus is always visible", so the focus must be on an element with a
// visible indicator. Focus on the page fails. The known focus losses are test.fixme cases
// (manual-m1-focus.spec.ts and manual-m4-reorder-focus.spec.ts), not exceptions here.
export async function focusAfterAction(page: Page, where: string): Promise<Focus> {
  const focus = await expectVisibleFocus(page, where);
  note(`${where}: ${focus.tag} "${focus.name}"`);
  return focus;
}

async function matches(focus: Focus, wanted: string | RegExp | Locator): Promise<boolean> {
  if (typeof wanted === "string") {
    return focus.name === wanted;
  }
  if (wanted instanceof RegExp) {
    return wanted.test(focus.name);
  }
  return wanted.evaluate((element) => element === document.activeElement);
}

// Remember the focused element in the page, so the next Tab step can tell where it came from.
function rememberFocus(page: Page): Promise<void> {
  return page.evaluate(() => {
    (window as unknown as { pmLastFocus: Element | null }).pmLastFocus = document.activeElement;
  });
}

// True when the focus left the page at its end: the element before was the last element of the
// page in the Tab order, or the journey started with no focused element. Every other step that
// lands on the page fails.
function leftAtEnd(page: Page, start: boolean): Promise<boolean> {
  return page.evaluate((first) => {
    const before = (window as unknown as { pmLastFocus?: Element | null }).pmLastFocus ?? null;
    if (first && (before === null || before === document.body)) {
      return true;
    }
    const tabbable = Array.from(document.getElementsByTagName("*")).filter(
      (element) =>
        (element as HTMLElement).tabIndex >= 0 &&
        !(element as HTMLButtonElement).disabled &&
        (element as HTMLElement).checkVisibility(),
    );
    return before !== null && before === tabbable[tabbable.length - 1];
  }, start);
}

export interface TabOptions {
  // Round 4: the named reason why the focus can be on the page before the first Tab: a page load,
  // a navigation, or a known gap with its test.fixme case. Without it, focus on the page fails.
  boundary?: string;
  backwards?: boolean;
  limit?: number;
}

// Press a key in a keyboard journey. Round 4: after the key, an element must have the focus with a
// visible indicator, so a focus loss of the action fails here and not silently at the next Tab.
export async function press(page: Page, key: string): Promise<Focus> {
  await page.keyboard.press(key);
  return expectVisibleFocus(page, `after ${key}`);
}

// Press a key at a named boundary: a navigation, or a known focus gap that a test.fixme case holds.
// The next tabTo() names the same boundary.
export async function pressAcross(page: Page, key: string, boundary: string): Promise<void> {
  await page.keyboard.press(key);
  note(`after ${key}: boundary "${boundary}"`);
}

// Press Tab (or Shift+Tab) until the focus is on the wanted element: an element with that name, or
// the element of a locator (a Locator never moves the focus here, it only names the target). Every
// element that gets the focus on the way must show its focus indicator. The focus may land on the
// page only when it leaves the page at its end. It may start on the page only at a named boundary.
export async function tabTo(page: Page, wanted: string | RegExp | Locator, options: TabOptions = {}): Promise<Focus> {
  const key = options.backwards === true ? "Shift+Tab" : "Tab";
  const limit = options.limit ?? 250;
  const path: string[] = [];
  const start = (await focusOf(page)).body;
  if (start) {
    expect(options.boundary, `the focus is on the page before Tab to ${String(wanted)}, and the test names no boundary`).toBeDefined();
  }
  await rememberFocus(page);
  for (let step = 0; step < limit; step += 1) {
    await page.keyboard.press(key);
    const focus = await focusOf(page);
    if (focus.body) {
      path.push("(page)");
      expect(await leftAtEnd(page, start && step === 0), `Tab step ${step + 1}: the focus is on the page: ${path.join(" > ")}`).toBe(true);
      await rememberFocus(page);
      continue;
    }
    await rememberFocus(page);
    path.push(focus.name);
    if (focus.dateField && !focus.visible) {
      note(`date field "${focus.name}": the browser segment highlight only (${focus.detail})`);
    } else {
      expect(focus.visible, `Tab step ${step + 1}: the focus indicator of ${focus.tag} "${focus.name}" shows (${focus.detail})`).toBe(true);
    }
    if (await matches(focus, wanted)) {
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
