// Packet 071 (AT-108, AC-29, DEC-29.5, DEC-50.9): the browser state of each tab at the moment
// that it learns of a session end, at its first render after that moment and at its first frame.
// A script in every document reads the history state, localStorage, sessionStorage and the Cache
// Storage names at each moment, before the browser paints:
// - signal: the tab learns of the end. The answer of POST /auth/logout, a 401 answer, a message
//   of the session channel of another tab, or a live close with a 4xxx code. The recorder runs
//   before the handler of the application, so this snapshot shows the state before the purge.
// - render: the first change of the document after the signal. The recorder wraps the DOM write
//   methods and setters, and takes this snapshot inside the first write to a node of the
//   document, before the write runs. So a clear in a later microtask or in a React layout effect
//   (both run after the write) cannot pass the check. A MutationObserver only finds changes that
//   no wrapper saw. Such a render snapshot has the source "observer" and fails the case, because
//   its state comes too late to prove anything.
// - frame: the first animation frame after the signal. It runs before the paint of that frame.
// - start: the start of each document, before any script of the page.
// Cache Storage answers asynchronously. A name list read at a moment comes back later, so it can
// only prove that a cache was still there. The recorder therefore also reports when each delete
// of the application ended. A cache counts as gone at a moment only when a delete of it ended
// at or before that moment. Packet 101: or when a name list of the application without it
// answered at or before that moment, in the same document (seedGoneBy()).
import { type BrowserContext, type Page, expect } from "@playwright/test";

import { SEED } from "./browser-state";

export type Moment = "start" | "signal" | "render" | "frame";

export interface Snapshot {
  moment: Moment;
  // An ID of the document, so the moments of one document belong together.
  document: string;
  path: string;
  // The signal that started the watch of the document. Empty for "start".
  signal: string;
  // performance.timeOrigin + performance.now(): one clock for every tab of the browser.
  time: number;
  state: unknown;
  local: [string, string][];
  session: [string, string][];
  // Round 5: the Cache Storage name list, read at the moment. It answers later, so it arrives in
  // a second report. Undefined while no answer came, for example when the document unloaded.
  caches?: string[];
  // Round 7: the error of a name list that failed. A failed list is no name list: it is missing
  // evidence, never a cache name.
  lookupError?: string;
  // The ID of the snapshot, so the second report finds it.
  id: string;
  // Only for "render": "write" when a wrapped DOM write took it, "observer" when a change came
  // through a method that no wrapper covers.
  source?: "write" | "observer";
}

// A delete of a Cache Storage cache by the application. Round 6: `start` is reported at the call,
// at once. `done` and `deleted` (the delete removed a cache) follow when its promise settles. A
// document that unloads first loses them.
export interface CacheDelete {
  call: string;
  name: string;
  start: number;
  done?: number;
  deleted?: boolean;
  // Packet 101: the delete failed, so it proves nothing about the cache.
  failed?: boolean;
}

// Packet 101: a name list of the application. `start` is reported at the call, at once. `done`
// and `names` follow with the answer, or `done` and `failed` when the list fails.
export interface CacheNames {
  call: string;
  start: number;
  done?: number;
  names?: string[];
  failed?: boolean;
}

type FirstFrameReport =
  | ({ kind: "snapshot" } & Snapshot)
  | { kind: "caches"; id: string; caches: string[] }
  | { kind: "caches-error"; id: string; error: string }
  | { kind: "cache-delete-start"; call: string; name: string; start: number }
  | { kind: "cache-delete"; call: string; done: number; deleted: boolean; failed?: boolean }
  | { kind: "cache-names-start"; call: string; start: number }
  | { kind: "cache-names"; call: string; done: number; names?: string[]; failed?: boolean };

// Round 6: options of the recorder for the static-page controls. `stallCacheLookup`: the name
// list of every snapshot never answers. The same init script installs it before the recorder
// reads the lookup, so the order is fixed.
// Round 7: `failCacheLookup`: the name list of every snapshot fails, in the same way.
export interface RecorderOptions {
  stallCacheLookup?: boolean;
  failCacheLookup?: boolean;
}

export interface FirstFrames {
  // The snapshots of one tab, in the order that they arrived.
  of: (page: Page) => Snapshot[];
  deletes: CacheDelete[];
  names: CacheNames[];
}

export async function recordFirstFrames(
  context: BrowserContext,
  options: RecorderOptions = {},
): Promise<FirstFrames> {
  const byPage = new Map<Page, Snapshot[]>();
  const deletes: CacheDelete[] = [];
  const names: CacheNames[] = [];
  const byId = new Map<string, Snapshot>();
  await context.exposeBinding("pmE2eFirstFrame", (source, report: FirstFrameReport) => {
    if (report.kind === "cache-delete-start") {
      deletes.push({ call: report.call, name: report.name, start: report.start });
      return;
    }
    if (report.kind === "cache-delete") {
      const call = deletes.find((item) => item.call === report.call);
      if (call !== undefined) {
        call.done = report.done;
        call.deleted = report.deleted;
        call.failed = report.failed;
      }
      return;
    }
    if (report.kind === "cache-names-start") {
      names.push({ call: report.call, start: report.start });
      return;
    }
    if (report.kind === "cache-names") {
      const call = names.find((item) => item.call === report.call);
      if (call !== undefined) {
        call.done = report.done;
        call.names = report.names;
        call.failed = report.failed;
      }
      return;
    }
    if (report.kind === "caches" || report.kind === "caches-error") {
      const taken = byId.get(report.id);
      if (taken !== undefined && report.kind === "caches") {
        taken.caches = report.caches;
      } else if (taken !== undefined && report.kind === "caches-error") {
        taken.lookupError = report.error;
      }
      return;
    }
    const { kind: _kind, ...snapshot } = report;
    byId.set(snapshot.id, snapshot);
    const list = byPage.get(source.page) ?? [];
    list.push(snapshot);
    byPage.set(source.page, list);
  });
  const lookup = { stall: options.stallCacheLookup === true, fail: options.failCacheLookup === true };
  await context.addInitScript(installFirstFrameRecorder, lookup);
  return { of: (page) => byPage.get(page) ?? [], deletes, names };
}

// The script of each document. It must stay self-contained: Playwright sends its source text.
function installFirstFrameRecorder(lookup: { stall: boolean; fail: boolean }): void {
  if (lookup.stall && "caches" in window) {
    CacheStorage.prototype.keys = () => new Promise<string[]>(() => undefined);
  }
  if (lookup.fail && "caches" in window) {
    CacheStorage.prototype.keys = () => Promise.reject(new Error("the name list failed"));
  }
  const target = window as unknown as { pmE2eFirstFrame?: (report: unknown) => Promise<void> };
  const report = (item: unknown) => void target.pmE2eFirstFrame?.(item);
  const now = () => performance.timeOrigin + performance.now();
  const documentId = Math.random().toString(36).slice(2);
  const hasCaches = "caches" in window;
  const originalKeys = hasCaches ? CacheStorage.prototype.keys : null;
  if (hasCaches) {
    const originalDelete = CacheStorage.prototype.delete;
    let deleteCalls = 0;
    CacheStorage.prototype.delete = function (this: CacheStorage, name: string) {
      deleteCalls += 1;
      const call = `${documentId}:delete:${deleteCalls}`;
      report({ kind: "cache-delete-start", call, name, start: now() });
      const result = originalDelete.call(this, name);
      void result.then(
        (deleted) => report({ kind: "cache-delete", call, done: now(), deleted }),
        () => report({ kind: "cache-delete", call, done: now(), deleted: false, failed: true }),
      );
      return result;
    };
  }
  const entries = (storage: Storage): [string, string][] =>
    Array.from({ length: storage.length }, (_, index) => {
      const key = storage.key(index) ?? "";
      return [key, storage.getItem(key) ?? ""];
    });
  const read = (storage: () => Storage): [string, string][] => {
    try {
      return entries(storage());
    } catch {
      return [["unreadable", ""]];
    }
  };
  let taken = 0;
  // Round 5: the snapshot goes out at once, in the same task, before any await. A document that
  // unloads right after a render still reports it. The name list follows in a second report.
  const snapshot = (moment: string, signal: string, source?: string) => {
    taken += 1;
    const id = `${documentId}:${taken}`;
    report({
      kind: "snapshot",
      id,
      moment,
      source,
      document: documentId,
      path: location.pathname,
      signal,
      time: now(),
      state: JSON.parse(JSON.stringify(history.state ?? null)) as unknown,
      local: read(() => localStorage),
      session: read(() => sessionStorage),
    });
    const names = originalKeys === null ? Promise.resolve([]) : originalKeys.call(caches);
    void names.then(
      (list) => report({ kind: "caches", id, caches: list }),
      (error: unknown) => report({ kind: "caches-error", id, error: String(error) }),
    );
  };
  let signal = "";
  let rendered = false;
  // Packet 101: the name lists of the application after the signal of this document, so after
  // the seed. The snapshots use `originalKeys`.
  let keysCalls = 0;
  if (originalKeys !== null) {
    CacheStorage.prototype.keys = function (this: CacheStorage) {
      const result = originalKeys.call(this);
      if (signal !== "") {
        keysCalls += 1;
        const call = `${documentId}:keys:${keysCalls}`;
        report({ kind: "cache-names-start", call, start: now() });
        void result.then(
          (list) => report({ kind: "cache-names", call, done: now(), names: list }),
          () => report({ kind: "cache-names", call, done: now(), failed: true }),
        );
      }
      return result;
    };
  }
  const start = (kind: string) => {
    if (signal !== "") {
      return;
    }
    signal = kind;
    // Changes from before the signal are not a render after it.
    observer.takeRecords();
    snapshot("signal", kind);
    requestAnimationFrame(() => snapshot("frame", kind));
  };
  const observer = new MutationObserver((records) => {
    if (signal !== "" && !rendered && records.length > 0) {
      rendered = true;
      snapshot("render", signal, "observer");
    }
  });
  observer.observe(document, { childList: true, subtree: true, characterData: true, attributes: true });
  // The first write to a node of the document after the signal, before the write runs. A write
  // to a detached node changes nothing on the screen yet. A pending observer record means that
  // an unwrapped change came first.
  const beforeWrite = (node: unknown) => {
    if (signal === "" || rendered || (node instanceof Node && !node.isConnected)) {
      return;
    }
    rendered = true;
    snapshot("render", signal, observer.takeRecords().length > 0 ? "observer" : "write");
  };
  const wrapMethod = (proto: object, name: string) => {
    const original = (proto as Record<string, unknown>)[name];
    if (typeof original !== "function") {
      return;
    }
    (proto as Record<string, unknown>)[name] = function (this: unknown, ...args: unknown[]) {
      beforeWrite(this);
      return (original as (...items: unknown[]) => unknown).apply(this, args);
    };
  };
  const wrapSetter = (proto: object, name: string) => {
    const described = Object.getOwnPropertyDescriptor(proto, name);
    const setter = described?.set;
    if (described === undefined || setter === undefined) {
      return;
    }
    Object.defineProperty(proto, name, {
      ...described,
      set(this: unknown, value: unknown) {
        beforeWrite(this);
        setter.call(this, value);
      },
    });
  };
  for (const name of ["appendChild", "insertBefore", "removeChild", "replaceChild", "normalize"]) {
    wrapMethod(Node.prototype, name);
  }
  for (const name of ["textContent", "nodeValue"]) {
    wrapSetter(Node.prototype, name);
  }
  const elementMethods = [
    "setAttribute", "setAttributeNS", "removeAttribute", "removeAttributeNS", "toggleAttribute",
    "setAttributeNode", "removeAttributeNode", "append", "prepend", "before", "after",
    "replaceWith", "remove", "replaceChildren", "insertAdjacentElement", "insertAdjacentHTML",
    "insertAdjacentText", "setHTMLUnsafe",
  ];
  for (const name of elementMethods) {
    wrapMethod(Element.prototype, name);
  }
  for (const name of ["innerHTML", "outerHTML", "className", "id", "slot"]) {
    wrapSetter(Element.prototype, name);
  }
  for (const name of ["innerText", "outerText", "hidden", "title", "lang", "dir"]) {
    wrapSetter(HTMLElement.prototype, name);
  }
  for (const name of ["appendData", "insertData", "deleteData", "replaceData", "before", "after", "replaceWith", "remove"]) {
    wrapMethod(CharacterData.prototype, name);
  }
  wrapSetter(CharacterData.prototype, "data");
  for (const name of ["append", "prepend", "replaceChildren"]) {
    wrapMethod(Document.prototype, name);
    wrapMethod(DocumentFragment.prototype, name);
  }
  // React writes these as properties. They change the screen with no DOM mutation.
  for (const proto of [HTMLInputElement.prototype, HTMLTextAreaElement.prototype, HTMLSelectElement.prototype]) {
    for (const name of ["value", "checked", "selectedIndex", "defaultValue", "defaultChecked"]) {
      wrapSetter(proto, name);
    }
  }
  wrapSetter(HTMLOptionElement.prototype, "selected");
  // A style object has no owner node here, so every style write counts.
  for (const name of ["setProperty", "removeProperty"]) {
    wrapMethod(CSSStyleDeclaration.prototype, name);
  }
  wrapSetter(CSSStyleDeclaration.prototype, "cssText");

  // The listeners below are added in the constructor, before the application sets its own
  // handler, so they run first.
  const Channel = window.BroadcastChannel;
  if (Channel !== undefined) {
    window.BroadcastChannel = class extends Channel {
      constructor(name: string) {
        super(name);
        // Packet 077 round 3: only the session channel signals a session end. The purge channel
        // `pm-purge` of the discussion carries no session signal.
        if (name === "pm-session") {
          this.addEventListener("message", () => start("session channel"));
          this.addEventListener("messageerror", () => start("session channel"));
        }
      }
    };
  }
  const Socket = window.WebSocket;
  window.WebSocket = class extends Socket {
    constructor(url: string | URL, protocols?: string | string[]) {
      super(url, protocols);
      this.addEventListener("close", (event) => {
        if (event.code >= 4000 && event.code < 5000) {
          start(`live close ${event.code}`);
        }
      });
    }
  };
  // The fetch promise gets this handler before the application awaits it, so it runs first.
  const originalFetch = window.fetch.bind(window);
  window.fetch = (input: RequestInfo | URL, init?: RequestInit) => {
    const result = originalFetch(input, init);
    const request = input instanceof Request ? input : null;
    const url = new URL(request?.url ?? String(input), location.href);
    const method = (init?.method ?? request?.method ?? "GET").toUpperCase();
    void result.then(
      (response) => {
        if (url.origin !== location.origin) {
          return;
        }
        if (method === "POST" && url.pathname === "/auth/logout") {
          start("sign-out answer");
        } else if (response.status === 401) {
          start(`401 ${url.pathname}`);
        }
      },
      () => undefined,
    );
    return result;
  };
  snapshot("start", "");
}

// Wait until the first watch of a tab after the mark `from` has reported the given moments. The
// reports arrive after the Cache Storage name list, so they can come after the view changed.
export async function waitForWatch(
  frames: FirstFrames,
  page: Page,
  from: number,
  moments: Moment[],
  name: string,
): Promise<void> {
  const seen = () => {
    const after = frames.of(page).slice(from);
    const signal = after.find((item) => item.moment === "signal");
    const ofDocument = after.filter((item) => item.document === signal?.document);
    return moments.filter((moment) => ofDocument.some((item) => item.moment === moment));
  };
  await expect.poll(seen, { message: `${name}: the moments of the first watch` }).toEqual(moments);
}

// Round 5 and 6: wait a short time for the late reports: the name list of each snapshot and the
// end of each delete. A document that unloads can lose them. cacheEvidence() then reports the
// missing evidence, so this wait never turns a missing report into a pass.
// Packet 101: also the answer of each name list of the application that started.
export async function waitForCacheAnswers(
  snapshots: Snapshot[],
  deletes: CacheDelete[] = [],
  names: CacheNames[] = [],
): Promise<void> {
  const answered = () =>
    snapshots.every((item) => item.caches !== undefined || item.lookupError !== undefined) &&
    deletes.every((item) => item.done !== undefined) &&
    names.every((item) => item.done !== undefined);
  try {
    await expect.poll(answered, { timeout: 5_000 }).toBe(true);
  } catch {
    // The missing reports stay as `missing` evidence of cacheEvidence().
  }
}

// The snapshots of the first watch of a tab that starts after the mark `from`: the signal, the
// first render and the first frame. Each moment must exist, from one document.
export function firstWatch(
  snapshots: Snapshot[],
  from: number,
  name: string,
): { signal: Snapshot; render: Snapshot; frame: Snapshot } {
  const after = snapshots.slice(from);
  const signal = after.find((item) => item.moment === "signal");
  expect(signal, `${name}: a session end signal`).toBeDefined();
  const ofDocument = after.filter((item) => item.document === signal?.document);
  const render = ofDocument.find((item) => item.moment === "render");
  const frame = ofDocument.find((item) => item.moment === "frame");
  expect(render, `${name}: a render after the signal`).toBeDefined();
  expectWrittenRender(render as Snapshot, name);
  expect(frame, `${name}: a frame after the signal`).toBeDefined();
  return { signal, render, frame } as { signal: Snapshot; render: Snapshot; frame: Snapshot };
}

// Round 4 and 5: the first render of a tab whose session end can navigate to a new document, for
// example the signed-out page of the API. `next` is the start of that document: the state before
// its first render. `render` is a render of the old document after the signal and before that
// start, if one came. Each snapshot is reported at once, so an old render is never lost.
export function renderAcrossNavigation(
  snapshots: Snapshot[],
  from: number,
  nextPath: string,
): { signal: Snapshot; render?: Snapshot; next: Snapshot } {
  const after = snapshots.slice(from);
  const signal = after.find((item) => item.moment === "signal");
  const next = after.find((item) => item.moment === "start" && item.path === nextPath);
  expect(signal, "a session end signal").toBeDefined();
  expect(next, `the start of ${nextPath}`).toBeDefined();
  const render = after.find(
    (item) =>
      item.moment === "render" && item.document === signal?.document && item.time < (next?.time ?? 0),
  );
  return { signal: signal as Snapshot, render, next: next as Snapshot };
}

// The state problems before the first render of such a tab: the old render, if one came, must
// come from a wrapped write and hold no history state and no storage. The start of the new
// document must hold none either.
export function navigationRenderProblems(watch: { render?: Snapshot; next: Snapshot }): string[] {
  const shown = watch.render === undefined ? [watch.next] : [watch.render, watch.next];
  const problems = shown.flatMap((item) => [...historyProblems(item), ...storageProblems(item)]);
  if (watch.render !== undefined && watch.render.source !== "write") {
    problems.push(`${label(watch.render)} the render came through an unwrapped change`);
  }
  return problems;
}

// The render snapshot came from a wrapped DOM write. A change through an unwrapped method shows
// up only in the MutationObserver, after layout effects and microtasks, so it proves nothing.
export function expectWrittenRender(render: Snapshot, name: string): void {
  expect(render.source, `${name}: the first render came through a wrapped DOM write`).toBe("write");
}

// The history state of a snapshot is empty. The purge replaces it with null, and no /me answer
// has confirmed a session yet, so any other state is the state of A: a board return state, a
// task opening or an account stamp.
export function historyProblems(snapshot: Snapshot): string[] {
  return snapshot.state === null ? [] : [`${label(snapshot)} history state ${JSON.stringify(snapshot.state)}`];
}

// localStorage and sessionStorage hold no entry: the application keeps its stored data (the
// board column choice of packet 047) there, and a test seeds them (SEED).
export function storageProblems(snapshot: Snapshot): string[] {
  const problems: string[] = [];
  for (const [area, items] of [["localStorage", snapshot.local], ["sessionStorage", snapshot.session]] as const) {
    if (items.length > 0) {
      problems.push(`${label(snapshot)} ${area} holds ${JSON.stringify(items.map(([key]) => key))}`);
    }
  }
  return problems;
}

// Round 6: the Cache Storage evidence of one snapshot at its time T, in three kinds.
// - defects: observed evidence that a cache of A was there at T. The name list read at T holds
//   it (a list answers after T, so the cache was there at T too). Or the delete that removed the
//   seeded cache started after T, or started before T and ended after it (deleted too late).
// - clean: the delete that removed the seeded cache ended at or before T, and the list holds no
//   cache. Then both lists are empty.
// - missing: neither. For example the list never answered and no delete report says when the
//   seeded cache went. Missing evidence is never a defect: the main case fails on it as
//   inconclusive, and only defects feed the expected-fail cases.
export function cacheEvidence(
  snapshot: Snapshot,
  deletes: CacheDelete[],
  names: CacheNames[] = [],
): { defects: string[]; missing: string[] } {
  const at = label(snapshot);
  const defects = (snapshot.caches ?? []).map((name) => `${at} Cache Storage holds ${name}`);
  const removing = deletes.filter((item) => item.name === SEED && item.deleted === true);
  const time = snapshot.time;
  if (seedGoneBy(snapshot, deletes, names)) {
    return { defects, missing: [] };
  }
  if (removing.some((item) => item.start > time)) {
    defects.push(`${at} the delete that removed the seeded cache started after this moment`);
  } else if (removing.some((item) => item.done !== undefined && item.done > time)) {
    defects.push(`${at} the delete that removed the seeded cache was still running`);
  }
  if (defects.length > 0) {
    return { defects, missing: [] };
  }
  // Round 7: a failed name list is missing evidence, like a list that never answered.
  const list =
    snapshot.lookupError !== undefined
      ? `the name list failed (${snapshot.lookupError})`
      : snapshot.caches === undefined
        ? "the name list never answered"
        : "the name list is empty";
  return { defects, missing: [`${at} ${list}, and no delete report says when the seeded cache went`] };
}

// Packet 101: the seeded cache counts as gone at a snapshot in three cases, each at or before it:
// - a delete of it returned `true` in any tab (the rule before packet 101)
// - a delete of it settled with no failure in the document of the snapshot
// - a name list without it answered in the document of the snapshot.
// The last two take only proof of the same document, so they need no order between tabs. In one
// tab, the recorder callback of an answer runs before the purge of the application goes on.
// Assumption, not verified: a delete that returns `false` found the seed already removed.
// `purgeBrowserState()` in web/src/api.ts deletes only the names that its own `caches.keys()`
// listed, and the test seeds before `tabs.arm()`. Refer to docs/specs/101-flaky-tests.md.
function seedGoneBy(snapshot: Snapshot, deletes: CacheDelete[], names: CacheNames[]): boolean {
  const time = snapshot.time;
  const own = (call: string) => call.startsWith(`${snapshot.document}:`);
  const ended = (done: number | undefined) => done !== undefined && done <= time;
  const removed = deletes.some((item) => item.name === SEED && item.deleted === true && ended(item.done));
  const settled = deletes.some(
    (item) => own(item.call) && item.name === SEED && item.failed !== true && ended(item.done),
  );
  const listed = names.some(
    (item) => own(item.call) && ended(item.done) && item.names !== undefined && !item.names.includes(SEED),
  );
  return removed || settled || listed;
}

// Negative control: the same checks find the state of A in the signal snapshot, taken before
// the purge. The tab still holds its seeded session storage and the history state of A. The
// shared Cache Storage is not checked here: another tab can delete it first. The cache control
// is in leak-check.spec.ts, on a static page with one tab.
export function expectStateBeforePurge(signal: Snapshot, name: string): void {
  const storage = storageProblems(signal).join("\n");
  expect(storage, `${name}: the storage check finds the seed at the signal`).toContain(SEED);
  expect(historyProblems(signal), `${name}: the history check finds the state of A at the signal`).toHaveLength(1);
}

function label(snapshot: Snapshot): string {
  return `${snapshot.moment} of ${snapshot.path} (${snapshot.signal}):`;
}
