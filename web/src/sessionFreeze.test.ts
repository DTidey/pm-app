// Packet 073 round 2 (AC-29 rule 7, DEC-29.5): the freeze of the screens of an ended session.
import { afterEach, expect, test, vi } from "vitest";

import { readColumn, saveColumn } from "./columnChoice";
import { markBoardEntry, replaceQuery } from "./route";
import { freezeSession, onSessionFreeze, sessionFrozen, thawSession } from "./sessionFreeze";

const PROJECT = "0190a000-0000-7000-8000-000000000001";

afterEach(() => {
  thawSession();
  window.sessionStorage.clear();
  window.history.replaceState(null, "", "/");
});

test("a freeze stops user events before any element listener, and a thaw lets them through", () => {
  const button = document.createElement("button");
  document.body.append(button);
  const clicked = vi.fn();
  button.addEventListener("click", clicked);
  freezeSession();
  expect(sessionFrozen()).toBe(true);
  const blocked = new MouseEvent("click", { bubbles: true, cancelable: true });
  button.dispatchEvent(blocked);
  expect(clicked).not.toHaveBeenCalled();
  expect(blocked.defaultPrevented).toBe(true);
  thawSession();
  button.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true }));
  expect(clicked).toHaveBeenCalledTimes(1);
  button.remove();
});

test("each hook runs once for each freeze, and a removed hook does not run", () => {
  const hook = vi.fn();
  const off = onSessionFreeze(hook);
  freezeSession();
  freezeSession();
  expect(hook).toHaveBeenCalledTimes(1);
  thawSession();
  off();
  freezeSession();
  expect(hook).toHaveBeenCalledTimes(1);
});

// Adversarial: the writers refuse at the source, not only in the board.
test("a frozen session writes no column choice and no history state", () => {
  window.history.replaceState(null, "", `/projects/${PROJECT}`);
  freezeSession();
  saveColumn(PROJECT, "0190-user", "blocked");
  markBoardEntry({ projectId: PROJECT, query: "assignment=me" });
  replaceQuery("assignment=me");
  expect(window.sessionStorage.length).toBe(0);
  expect(window.history.state).toBeNull();
  expect(window.location.search).toBe("");
  thawSession();
  saveColumn(PROJECT, "0190-user", "blocked");
  expect(readColumn(PROJECT, "0190-user")).toBe("blocked");
});

// Adversarial: a non-user event, for example the focus refresh of the App, is not blocked.
test("a freeze does not block focus or visibility events", () => {
  const focused = vi.fn();
  window.addEventListener("focus", focused);
  freezeSession();
  window.dispatchEvent(new Event("focus"));
  expect(focused).toHaveBeenCalledTimes(1);
  window.removeEventListener("focus", focused);
});
