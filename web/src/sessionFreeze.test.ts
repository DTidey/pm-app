// Packet 073 round 2 (AC-29 rule 7, DEC-29.5): the freeze of the screens of an ended session.
import { afterEach, expect, test, vi } from "vitest";

import { readColumn, saveColumn } from "./columnChoice";
import { DiscussionPurges } from "./discussionPurge";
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

// Packet 085 (AC-29 rule 7, AT-108.37): a discussion purge during the freeze tells no view of the
// ended session, so nothing renders before the purge of the App ends. The generation still rises,
// so an answer from before the purge stays stale. After the thaw, the listeners run again.
test("a purge during a session freeze tells no listener but raises the generation", () => {
  const purges = new DiscussionPurges();
  const told = vi.fn();
  const stop = purges.subscribe(told);
  purges.confirm("task-1");
  expect(told).toHaveBeenCalledTimes(1);
  const before = purges.generation("task-1");
  freezeSession();
  purges.revoke("task-1");
  purges.purge("task-1");
  expect(told).toHaveBeenCalledTimes(1);
  expect(purges.generation("task-1")).toBe(before + 2);
  expect(purges.canShowDiscussion("task-1")).toBe(false);
  thawSession();
  purges.purge("task-1");
  expect(told).toHaveBeenCalledTimes(2);
  stop();
});
