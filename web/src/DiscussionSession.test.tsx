// Packet 082 round 2 (AC-29 rule 7, spec 065 section b): the end of a session removes the
// discussion and every comment draft. The whole App runs: sign-out, an account switch (a focus
// check that returns another user) and a session expiry (a focus check that answers 401). Each
// test types an add draft and opens an edit with unsaved text first. The App has an inert live
// socket, so the test confirms the task subscription on the purges of the browser tab.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { browserPurges } from "./discussionPurge";
import type { TaskComment } from "./taskApi";
import { type Handler, PLATFORM, PROJECT_ID, json, settle, stubApi } from "./testSupport";

const TASK_ID = "0190c000-0000-7000-8000-000000000182";
const ME = { id: "0190-user", name: "Ada Lovelace", email: "ada@example.invalid", role: "contributor", csrf_token: "csrf-abc" };
const ME_B = { ...ME, id: "0190-user-b", name: "Bea Byte", csrf_token: "csrf-b" };
const SECRET = "Comment text of user A";
const ADD_DRAFT = "Unsaved comment of user A";
const EDIT_DRAFT = "Unsaved edit of user A";
const EMPTY = { items: [], total: 0, next_cursor: null };

function comment(): TaskComment {
  return {
    id: "c1",
    task_id: TASK_ID,
    author: { id: ME.id, name: ME.name },
    created_at: "2026-12-22T09:30:00Z",
    edited_at: null,
    hidden: false,
    body: SECRET,
    revision: 1,
    moderation: null,
  };
}

function sequence(...answers: Handler[]): Handler {
  let index = 0;
  return (init) => answers[Math.min(index++, answers.length - 1)](init);
}

function stub(me: Handler, comments: Handler, extra: Record<string, Handler> = {}) {
  return stubApi({
    "GET /api/v1/me": me,
    [`GET /api/v1/tasks/${TASK_ID}`]: () =>
      json({
        id: TASK_ID,
        display_id: "T-182",
        title: "Session task",
        description: null,
        status: "todo",
        archived: false,
        project: { id: PROJECT_ID, display_id: "P-1", name: "Website relaunch" },
        team: PLATFORM,
        assignees: [],
        detail_revision: 1,
        workflow_revision: 1,
        scope_revision: 1,
        change_revision: 1,
        updated_by: { id: ME.id, name: ME.name },
      }),
    [`GET /api/v1/tasks/${TASK_ID}/activity?limit=50`]: () => json(EMPTY),
    [`GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`]: () => json(EMPTY),
    [`GET /api/v1/tasks/${TASK_ID}/project-link-options`]: () =>
      json({ team: PLATFORM, detach: false, destinations: [], total: 0 }),
    [`GET /api/v1/tasks/${TASK_ID}/comments?limit=50`]: comments,
    ...extra,
  });
}

// The task page of user A with the comment, an add draft and an open edit with unsaved text.
async function openDrafts() {
  const section = await screen.findByRole("region", { name: "Discussion" });
  await within(section).findByText(SECRET);
  fireEvent.change(within(section).getByLabelText("Add a comment"), { target: { value: ADD_DRAFT } });
  fireEvent.click(within(section).getByRole("button", { name: /^Edit the comment/ }));
  fireEvent.change(within(section).getByLabelText("Edit comment"), { target: { value: EDIT_DRAFT } });
}

function expectNothingOfA() {
  const page = document.body.textContent ?? "";
  expect(page).not.toContain(SECRET);
  expect(screen.queryByDisplayValue(ADD_DRAFT)).toBeNull();
  expect(screen.queryByDisplayValue(EDIT_DRAFT)).toBeNull();
}

function focus() {
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
}

beforeEach(() => {
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
  browserPurges.confirm(TASK_ID);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

test("AC-29: sign-out removes the discussion and every comment draft", async () => {
  stub(() => json(ME), () => json({ items: [comment()], total: 1, next_cursor: null }), {
    "POST /auth/logout": () => new Response(null, { status: 204 }),
  });
  const navigate = vi.fn<(url: string) => void>();
  render(<App navigate={navigate} />);
  await openDrafts();
  fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
  await waitFor(() => expect(navigate).toHaveBeenCalledWith("/auth/signed-out"));
  await settle();
  expectNothingOfA();
  expect(screen.queryByRole("region", { name: "Discussion" })).toBeNull();
});

test("AC-29: an account switch removes the drafts of user A, and they do not return", async () => {
  stub(
    sequence(() => json(ME), () => json(ME_B)),
    sequence(() => json({ items: [comment()], total: 1, next_cursor: null }), () => json(EMPTY)),
  );
  render(<App />);
  await openDrafts();
  focus();
  expect(await screen.findByText("Bea Byte")).toBeTruthy();
  await settle();
  expectNothingOfA();
  // The task page of B reads its own discussion. The drafts of A stay gone.
  browserPurges.confirm(TASK_ID);
  await settle();
  expectNothingOfA();
});

test("AC-29: a session expiry removes the discussion and every comment draft", async () => {
  stub(
    sequence(() => json(ME), () => json({ type: "unauthenticated" }, 401)),
    () => json({ items: [comment()], total: 1, next_cursor: null }),
  );
  render(<App />);
  await openDrafts();
  focus();
  await screen.findByRole("link", { name: "Sign in" });
  await settle();
  expectNothingOfA();
  expect(screen.queryByRole("region", { name: "Discussion" })).toBeNull();
});
