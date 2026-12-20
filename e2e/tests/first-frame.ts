// Packet 071 (AT-108, AC-29, DEC-29.5, DEC-50.9): the browser state of each tab at the moment
// that it learns of a session end, at its first render after that moment and at its first frame.
// A script in every document reads the history state, localStorage, sessionStorage and the Cache
// Storage names at each moment, before the browser paints:
// - signal: the tab learns of the end. The answer of POST /auth/logout, a 401 answer, a message
//   of the session channel of another tab, or a live close with a 4xxx code. The recorder runs
//   before the handler of the application, so this snapshot shows the state before the purge.
// - render: the first change of the document after the signal. A MutationObserver callback runs
//   after the change and before the next paint, so this is the state "before it renders".
// - frame: the first animation frame after the signal. It runs before the paint of that frame.
// - start: the start of each document, before any script of the page.
// Cache Storage answers asynchronously. A name list read at a moment comes back later, so it can
// only prove that a cache was still there. The recorder therefore also reports when each delete
// of the application ended. A cache counts as gone at a moment only when a delete of it ended
// at or before that moment.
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
  caches: string[];
}

// A delete of a Cache Storage cache by the application, and the time at which its promise
// settled.
export interface CacheDelete {
  name: string;
  done: number;
}

type FirstFrameReport = ({ kind: "snapshot" } & Snapshot) | ({ kind: "cache-delete" } & CacheDelete);

export interface FirstFrames {
  // The snapshots of one tab, in the order that they arrived.
  of: (page: Page) => Snapshot[];
  deletes: CacheDelete[];
}

export async function recordFirstFrames(context: BrowserContext): Promise<FirstFrames> {
  const byPage = new Map<Page, Snapshot[]>();
  const deletes: CacheDelete[] = [];
  await context.exposeBinding("pmE2eFirstFrame", (source, report: FirstFrameReport) => {
    if (report.kind === "cache-delete") {
      deletes.push({ name: report.name, done: report.done });
      return;
    }
    const { kind: _kind, ...snapshot } = report;
    const list = byPage.get(source.page) ?? [];
    list.push(snapshot);
    byPage.set(source.page, list);
  });
  await context.addInitScript(installFirstFrameRecorder);
  return { of: (page) => byPage.get(page) ?? [], deletes };
}

// The script of each document. It must stay self-contained: Playwright sends its source text.
function installFirstFrameRecorder(): void {
  const target = window as unknown as { pmE2eFirstFrame?: (report: unknown) => Promise<void> };
  const report = (item: unknown) => void target.pmE2eFirstFrame?.(item);
  const now = () => performance.timeOrigin + performance.now();
  const documentId = Math.random().toString(36).slice(2);
  const hasCaches = "caches" in window;
  const originalKeys = hasCaches ? CacheStorage.prototype.keys : null;
  if (hasCaches) {
    const originalDelete = CacheStorage.prototype.delete;
    CacheStorage.prototype.delete = function (this: CacheStorage, name: string) {
      const result = originalDelete.call(this, name);
      const done = () => report({ kind: "cache-delete", name, done: now() });
      void result.then(done, done);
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
  const snapshot = (moment: string, signal: string) => {
    const taken = {
      kind: "snapshot",
      moment,
      document: documentId,
      path: location.pathname,
      signal,
      time: now(),
      state: JSON.parse(JSON.stringify(history.state ?? null)) as unknown,
      local: read(() => localStorage),
      session: read(() => sessionStorage),
    };
    const names = originalKeys === null ? Promise.resolve([]) : originalKeys.call(caches);
    void names.then(
      (list) => report({ ...taken, caches: list }),
      () => report({ ...taken, caches: ["unreadable"] }),
    );
  };
  let signal = "";
  let rendered = false;
  const start = (kind: string) => {
    if (signal !== "") {
      return;
    }
    signal = kind;
    snapshot("signal", kind);
    requestAnimationFrame(() => snapshot("frame", kind));
  };
  new MutationObserver(() => {
    if (signal !== "" && !rendered) {
      rendered = true;
      snapshot("render", signal);
    }
  }).observe(document, { childList: true, subtree: true, characterData: true, attributes: true });

  // The listeners below are added in the constructor, before the application sets its own
  // handler, so they run first.
  const Channel = window.BroadcastChannel;
  if (Channel !== undefined) {
    window.BroadcastChannel = class extends Channel {
      constructor(name: string) {
        super(name);
        this.addEventListener("message", () => start("session channel"));
        this.addEventListener("messageerror", () => start("session channel"));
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
  expect(frame, `${name}: a frame after the signal`).toBeDefined();
  return { signal, render, frame } as { signal: Snapshot; render: Snapshot; frame: Snapshot };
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

// The Cache Storage holds no cache: the seeded cache is not in the name list, and a delete of it
// had ended at the time of the snapshot.
export function cacheProblems(snapshot: Snapshot, deletes: CacheDelete[]): string[] {
  const problems = snapshot.caches.map((name) => `${label(snapshot)} Cache Storage holds ${name}`);
  const ended = deletes.some((item) => item.name === SEED && item.done <= snapshot.time);
  if (!ended) {
    problems.push(`${label(snapshot)} no delete of the seeded cache had ended`);
  }
  return problems;
}

// Negative control: the same checks find the state of A in the signal snapshot, taken before
// the purge. The tab still holds its seeded session storage and the history state of A. With
// `cache`, the seeded cache is still there too (only before the first purge of any tab).
export function expectStateBeforePurge(signal: Snapshot, name: string, cache = false): void {
  const storage = storageProblems(signal).join("\n");
  expect(storage, `${name}: the storage check finds the seed at the signal`).toContain(SEED);
  expect(historyProblems(signal), `${name}: the history check finds the state of A at the signal`).toHaveLength(1);
  if (cache) {
    const found = cacheProblems(signal, []);
    expect(found, `${name}: the cache check finds the seed at the signal`).toContain(
      `${label(signal)} Cache Storage holds ${SEED}`,
    );
  }
}

function label(snapshot: Snapshot): string {
  return `${snapshot.moment} of ${snapshot.path} (${snapshot.signal}):`;
}
