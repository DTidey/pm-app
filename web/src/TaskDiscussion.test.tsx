// Packet 082: the Discussion section of the task page (spec 065 section b, KX-07, CO-01, AC-09).
// AT-08 (add, edit, hide), AT-29 (the placeholder and the retained body), AT-31 (keyboard, labels
// and focus after each action), DEC-52.4 (oldest first, Show more), DEC-52.13 (10,000 characters)
// and the refusals of the packet 077 routes (403, 404, 409, 422, 428). The static tests confirm
// the subscription by hand. The live tests use a real LiveClient on a fake socket.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { BLANK_MESSAGE } from "./CommentForm";
import { HIDDEN_PLACEHOLDER } from "./DiscussionComment";
import { DISCUSSION_VIEW, DiscussionPurgeContext, DiscussionPurges, PURGE_CHANNEL } from "./discussionPurge";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import type { TaskComment, TaskDetail as Task } from "./taskApi";
import { TaskDetail } from "./TaskDetail";
import { EDIT_CLOSED_UNCHANGED, EDIT_CONFLICT, EDIT_HIDDEN, LOAD_FAILED, LOAD_MORE, RELOAD_FAILED, SAVE_FAILED } from "./TaskDiscussion";
import {
  ADMIN,
  CONTRIBUTOR,
  type Handler,
  PLATFORM,
  PROJECT_ID,
  VIEWER,
  bodyOf,
  callsTo,
  confirmedDiscussion,
  deferred,
  headersOf,
  json,
  pressEnter,
  settle,
  stubApi,
} from "./testSupport";

const TASK_ID = "0190c000-0000-7000-8000-000000000082";
const OTHER_TASK = "0190c000-0000-7000-8000-000000000083";
const BEA = { id: "0190d000-0000-7000-8000-000000000002", name: "Bea Builder" };
const ME = { id: CONTRIBUTOR.id, name: CONTRIBUTOR.name };
const SECRET = "Words that the administrator hid";
const TASK = `GET /api/v1/tasks/${TASK_ID}`;
const ACTIVITY = `GET /api/v1/tasks/${TASK_ID}/activity?limit=50`;
const CANDIDATES = `GET /api/v1/tasks/${TASK_ID}/assignee-candidates?limit=200`;
const OPTIONS = `GET /api/v1/tasks/${TASK_ID}/project-link-options`;
const LIST = `GET /api/v1/tasks/${TASK_ID}/comments?limit=50`;
const ADD = `POST /api/v1/tasks/${TASK_ID}/comments`;
const edit = (id: string) => `PATCH /api/v1/comments/${id}`;
const hide = (id: string) => `POST /api/v1/comments/${id}/hide`;
const unhide = (id: string) => `POST /api/v1/comments/${id}/unhide`;

function task(extra: Partial<Task> = {}): Task {
  return {
    id: TASK_ID,
    display_id: "T-82",
    title: "Discussed task",
    description: "Task notes",
    status: "todo",
    archived: false,
    project: { id: PROJECT_ID, display_id: "P-1", name: "Private budget" },
    team: PLATFORM,
    assignees: [],
    detail_revision: 1,
    workflow_revision: 1,
    scope_revision: 1,
    change_revision: 1,
    updated_by: BEA,
    ...extra,
  };
}

function comment(id: string, extra: Partial<TaskComment> = {}): TaskComment {
  return {
    id,
    task_id: TASK_ID,
    author: ME,
    created_at: "2026-12-22T09:30:00.000000Z",
    edited_at: null,
    hidden: false,
    body: `Body of ${id}`,
    revision: 1,
    moderation: null,
    ...extra,
  };
}

const MODERATION = { hidden_at: "2026-12-22T10:00:00Z", hidden_by: { id: "0190-admin", name: "Ada Admin" } };

function list(items: TaskComment[], next_cursor: string | null = null, total = items.length) {
  return json({ items, total, next_cursor });
}

// Answers in order. The last answer repeats.
function answers(...bodies: (() => Response | Promise<Response>)[]): Handler {
  let index = 0;
  return () => bodies[Math.min(index++, bodies.length - 1)]();
}

function stub(extra: Record<string, Handler> = {}) {
  return stubApi({
    [TASK]: () => json(task()),
    [ACTIVITY]: () => json({ items: [], total: 0, next_cursor: null }),
    [CANDIDATES]: () => json({ items: [], total: 0, next_cursor: null }),
    [OPTIONS]: () => json({ team: PLATFORM, detach: false, destinations: [], total: 0 }),
    ...extra,
  });
}

function renderTask(me: Me = CONTRIBUTOR, purges = confirmedDiscussion(TASK_ID)) {
  const page = (id: string) => (
    <DiscussionPurgeContext.Provider value={purges}>
      <TaskDetail taskId={id} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />
    </DiscussionPurgeContext.Provider>
  );
  const view = render(page(TASK_ID));
  return { view, purges, show: (id: string) => view.rerender(page(id)) };
}

function discussion(): HTMLElement {
  return screen.getByRole("region", { name: "Discussion" });
}

async function loaded(): Promise<HTMLElement> {
  await screen.findByRole("heading", { level: 3, name: "Discussion" });
  await waitFor(() => expect(within(discussion()).queryByText("Loading the discussion.")).toBeNull());
  return discussion();
}

function addBox(): HTMLTextAreaElement {
  return within(discussion()).getByLabelText("Add a comment");
}

function type(box: HTMLElement, value: string) {
  fireEvent.change(box, { target: { value } });
}

beforeEach(() => {
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// KX-07 (C): the discussion comes after the description and before the activity
test("KX-07: the Discussion section sits between the description and the activity", async () => {
  stub({ [LIST]: () => list([comment("c1")]) });
  renderTask();
  await loaded();
  const headings = screen.getAllByRole("heading", { level: 3 }).map((heading) => heading.textContent);
  const at = (name: string) => headings.indexOf(name);
  expect(at("Description")).toBeLessThan(at("Discussion"));
  expect(at("Discussion")).toBeLessThan(at("Activity"));
});

// DEC-52.4 (C): oldest first, as the server orders them. Load more adds the next page
// in the session of the first page
test("DEC-52.4: oldest first, and Load more adds the next page", async () => {
  const fetchMock = stub({
    [LIST]: () => list([comment("c1"), comment("c2")], "next-1", 3),
    [`GET /api/v1/tasks/${TASK_ID}/comments?limit=50&cursor=next-1`]: () => list([comment("c3")], null, 3),
  });
  renderTask();
  const section = await loaded();
  const bodies = () => within(section).getAllByRole("listitem").map((item) => item.querySelector(".task-description")?.textContent);
  expect(bodies()).toEqual(["Body of c1", "Body of c2"]);
  expect(within(section).getByText("2 of 3 comments are shown.")).toBeTruthy();
  fireEvent.click(within(section).getByRole("button", { name: LOAD_MORE }));
  await waitFor(() => expect(bodies()).toEqual(["Body of c1", "Body of c2", "Body of c3"]));
  expect(within(section).queryByRole("button", { name: LOAD_MORE })).toBeNull();
  expect(headersOf(callsTo(fetchMock, LIST)[0])["X-PM-Interaction"]).toBeUndefined();
});

// AT-08 (C) and AT-31: a Contributor adds a comment with the keyboard. The request carries the
// CSRF token and the body. The saved state shows only after the server answers, the box empties
// and focus returns to it
test("AT-08: a Contributor adds a comment, and focus returns to the box", async () => {
  const later = deferred();
  const fetchMock = stub({
    [LIST]: answers(() => list([]), () => list([comment("c1", { body: "First words" })])),
    [ADD]: () => later.promise,
  });
  renderTask();
  const section = await loaded();
  expect(within(section).getByText("No comments yet.")).toBeTruthy();
  type(addBox(), "First words");
  pressEnter(within(section).getByRole("button", { name: "Add comment" }));
  expect(await within(section).findByText("Saving.")).toBeTruthy();
  expect(within(section).queryByText("Comment added.")).toBeNull();
  await act(async () => later.resolve(json(comment("c1", { body: "First words" }), 201)));
  expect(await within(section).findByText("Comment added.")).toBeTruthy();
  const call = callsTo(fetchMock, ADD)[0];
  expect(bodyOf(call)).toEqual({ body: "First words" });
  expect(headersOf(call)["X-PM-CSRF-Token"]).toBe(CONTRIBUTOR.csrf_token);
  expect(headersOf(call)["X-PM-Interaction"]).toBe("user");
  expect(await within(section).findByText("First words")).toBeTruthy();
  expect(addBox().value).toBe("");
  await waitFor(() => expect(document.activeElement).toBe(addBox()));
});

// AT-08 (C): the author edits their own comment with If-Match. Another person's comment has no
// Edit. AT-31: focus returns to Edit after the save
test("AT-08: the author edits their own comment, and only their own", async () => {
  const fetchMock = stub({
    [LIST]: answers(
      () => list([comment("c1"), comment("c2", { author: BEA })]),
      () => list([comment("c1", { body: "Better words", edited_at: "2026-12-22T11:00:00Z", revision: 2 }), comment("c2", { author: BEA })]),
    ),
    [edit("c1")]: () => json(comment("c1", { body: "Better words", revision: 2 })),
  });
  renderTask();
  const section = await loaded();
  const items = within(section).getAllByRole("listitem");
  expect(within(items[1]).queryByRole("button", { name: /^Edit/ })).toBeNull();
  pressEnter(within(items[0]).getByRole("button", { name: /^Edit the comment of Ada Lovelace/ }));
  const box = within(section).getByLabelText("Edit comment");
  await waitFor(() => expect(document.activeElement).toBe(box));
  expect((box as HTMLTextAreaElement).value).toBe("Body of c1");
  type(box, "Better words");
  fireEvent.click(within(section).getByRole("button", { name: "Save comment" }));
  expect(await within(section).findByText("Comment saved.")).toBeTruthy();
  const call = callsTo(fetchMock, edit("c1"))[0];
  expect(headersOf(call)["If-Match"]).toBe('"1"');
  expect(bodyOf(call)).toEqual({ body: "Better words" });
  expect(await within(section).findByText("Edited")).toBeTruthy();
  await waitFor(() => expect(document.activeElement?.getAttribute("data-focus")).toBe("c1:edit"));
});

// AT-31: Cancel closes the edit with no request, and focus returns to Edit
test("AT-31: Cancel closes the edit and returns focus to Edit", async () => {
  const fetchMock = stub({ [LIST]: () => list([comment("c1")]) });
  renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  type(within(section).getByLabelText("Edit comment"), "Unsent words");
  pressEnter(within(section).getByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(document.activeElement?.getAttribute("data-focus")).toBe("c1:edit"));
  expect(within(section).queryByLabelText("Edit comment")).toBeNull();
  expect(fetchMock.mock.calls.some(([, init]) => init?.method === "PATCH")).toBe(false);
});

// AT-08 and AT-29 (C): an administrator hides a comment. The record stays, with its body marked
// Hidden and the moderation actor and time (AT-29 P). Unhide shows it again. Focus moves to the
// control that replaced the one the user pressed
test("AT-08 and AT-29: an administrator hides and unhides, and the record stays", async () => {
  const hidden = comment("c1", { author: BEA, hidden: true, body: SECRET, moderation: MODERATION, revision: 2 });
  const shown = comment("c1", { author: BEA, body: SECRET, moderation: MODERATION, revision: 3 });
  const fetchMock = stub({
    [LIST]: answers(() => list([comment("c1", { author: BEA, body: SECRET })]), () => list([hidden]), () => list([shown])),
    [hide("c1")]: () => json(hidden),
    [unhide("c1")]: () => json(shown),
  });
  renderTask(ADMIN);
  const section = await loaded();
  expect(within(section).queryByRole("button", { name: /^Edit/ })).toBeNull();
  pressEnter(within(section).getByRole("button", { name: /^Hide the comment of Bea Builder/ }));
  expect(await within(section).findByText("Comment hidden.")).toBeTruthy();
  await waitFor(() => expect(document.activeElement?.getAttribute("data-focus")).toBe("c1:unhide"));
  expect(within(section).getByText(SECRET)).toBeTruthy();
  expect(within(section).getByText("Hidden")).toBeTruthy();
  expect(within(section).getByText(/^Hidden by Ada Admin/)).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, hide("c1"))[0])["X-PM-CSRF-Token"]).toBe(ADMIN.csrf_token);
  fireEvent.click(within(section).getByRole("button", { name: /^Unhide/ }));
  expect(await within(section).findByText("Comment unhidden.")).toBeTruthy();
  await waitFor(() => expect(document.activeElement?.getAttribute("data-focus")).toBe("c1:hide"));
  expect(within(section).getByText(/^Last hidden by Ada Admin/)).toBeTruthy();
});

// Packet 123 (01 section 5, task comment row): an administrator reads a hidden comment. The screen
// shows the time of the hide, not only the name. The comment was written at 09:30, hidden at 10:00
test("AT-29.11: the screen shows the time of the hide to an administrator", async () => {
  const hidden = comment("c1", { author: BEA, hidden: true, body: SECRET, moderation: MODERATION, revision: 2 });
  stub({ [LIST]: () => list([hidden]) });
  renderTask(ADMIN);
  const section = await loaded();
  const record = within(section).getByText(/^Hidden by Ada Admin/);
  expect(record.textContent).toBe("Hidden by Ada Admin, 2026-12-22 10:00 UTC");
  const time = record.querySelector("time");
  expect(time?.getAttribute("dateTime")).toBe(MODERATION.hidden_at);
  expect(time?.getAttribute("dateTime")).not.toBe(hidden.created_at);
  expect(within(section).getByText(SECRET)).toBeTruthy();
});

// AT-29 (C): an ordinary reader gets the placeholder with the author and the time, never a body.
// Adversarial: an answer that holds a body with `hidden: true` still shows no body
test("AT-29: an ordinary reader sees the placeholder of a hidden comment", async () => {
  stub({
    [LIST]: () =>
      list([
        comment("c1", { author: BEA, hidden: true, body: null }),
        comment("c2", { hidden: true, body: SECRET }),
      ]),
  });
  renderTask();
  const section = await loaded();
  const items = within(section).getAllByRole("listitem");
  expect(items[0].textContent).toContain("Bea Builder");
  expect(items[0].textContent).toContain("2026-12-22 09:30 UTC");
  expect(items[0].textContent).toContain(HIDDEN_PLACEHOLDER);
  expect(items[1].textContent).toContain(HIDDEN_PLACEHOLDER);
  expect(section.textContent).not.toContain(SECRET);
  // The author cannot edit a hidden comment (409 comment_hidden on the server)
  expect(within(section).queryByRole("button", { name: /^Edit/ })).toBeNull();
});

// CO-01 (C): a Portfolio viewer gets no add box and no controls, also with a task answer
test("CO-01: a Portfolio viewer gets no comment controls", async () => {
  stub({ [LIST]: () => list([comment("c1")]) });
  renderTask(VIEWER);
  const section = await loaded();
  expect(within(section).queryByRole("textbox")).toBeNull();
  expect(within(section).queryAllByRole("button")).toEqual([]);
});

// LIF-03 (C): add and edit only in the Open state. An archived task shows neither. An
// administrator still hides (moderation in every state)
test("LIF-03: an archived task offers no add and no edit, and hide stays", async () => {
  stub({ [TASK]: () => json(task({ archived: true })), [LIST]: () => list([comment("c1")]) });
  renderTask(ADMIN);
  const section = await loaded();
  expect(within(section).queryByLabelText("Add a comment")).toBeNull();
  expect(within(section).queryByRole("button", { name: /^Edit/ })).toBeNull();
  expect(within(section).getByRole("button", { name: /^Hide/ })).toBeTruthy();
});

// DEC-52.13 (C) and AT-37: the counter counts characters as the server does. A body over 10,000
// characters shows an error and sends nothing. The text is never cut. A blank body sends nothing
test("DEC-52.13: the counter, the limit and no silent truncation", async () => {
  const fetchMock = stub({ [LIST]: () => list([]) });
  renderTask();
  const section = await loaded();
  type(addBox(), "\u{1F600}ab");
  expect(within(section).getByText("3 of 10,000 characters")).toBeTruthy();
  const long = "x".repeat(10_001);
  type(addBox(), long);
  expect(within(section).getByText("10,001 of 10,000 characters")).toBeTruthy();
  expect(addBox().getAttribute("aria-invalid")).toBe("true");
  fireEvent.click(within(section).getByRole("button", { name: "Add comment" }));
  expect(await within(section).findByText("The comment is too long. Remove 1 character.")).toBeTruthy();
  expect(addBox().value).toBe(long);
  type(addBox(), " \n\t ");
  fireEvent.click(within(section).getByRole("button", { name: "Add comment" }));
  expect(await within(section).findByText(BLANK_MESSAGE)).toBeTruthy();
  expect(callsTo(fetchMock, ADD)).toHaveLength(0);
  expect(addBox().hasAttribute("maxlength")).toBe(false);
});

// Round 7, finding 4 (DEC-52.13): exactly 10,000 characters send one POST with that body. 10,001
// characters send nothing
test.each([
  [10_000, 1],
  [10_001, 0],
])("DEC-52.13: a body of %i characters sends %i POST", async (length, posts) => {
  const fetchMock = stub({ [LIST]: () => list([]), [ADD]: () => json(comment("c1", { body: "x".repeat(length) }), 201) });
  renderTask();
  const section = await loaded();
  type(addBox(), "x".repeat(length));
  expect(addBox().getAttribute("aria-invalid")).toBe(posts === 1 ? "false" : "true");
  fireEvent.click(within(section).getByRole("button", { name: "Add comment" }));
  expect(await within(section).findByText(posts === 1 ? "Comment added." : "The comment is too long. Remove 1 character.")).toBeTruthy();
  const calls = callsTo(fetchMock, ADD);
  expect(calls).toHaveLength(posts);
  if (posts === 1) {
    expect(bodyOf(calls[0])).toEqual({ body: "x".repeat(10_000) });
  }
});

// The refusals of the add route. Each one keeps the draft (KX-07). A 404 does not purge the page:
// the comment routes also answer 404 in deploy step 1
test.each([
  [403, { type: "forbidden" }, "You cannot comment on this task. The task is possibly closed, or your access changed."],
  [404, { type: "not_found" }, "The discussion is not available."],
  [428, { type: "if_match_required" }, SAVE_FAILED],
  [500, {}, SAVE_FAILED],
])("an add refused with %i keeps the draft", async (status, body, message) => {
  const fetchMock = stub({ [LIST]: () => list([]), [ADD]: () => json(body, status) });
  renderTask();
  const section = await loaded();
  type(addBox(), "Kept words");
  fireEvent.click(within(section).getByRole("button", { name: "Add comment" }));
  expect(await within(section).findByText(message)).toBeTruthy();
  expect(addBox().value).toBe("Kept words");
  expect(screen.getByRole("heading", { level: 2, name: "Discussed task (T-82)" })).toBeTruthy();
  if (status === 404) {
    // Round 6: the page reads the task again, and the task read decides
    await waitFor(() => expect(callsTo(fetchMock, TASK).length).toBeGreaterThanOrEqual(2));
  }
});

// A 422 of the server shows its message at the box, which keeps the text
test("an add refused with 422 shows the server message at the box", async () => {
  stub({
    [LIST]: () => list([]),
    [ADD]: () => json({ detail: [{ loc: ["body", "body"], msg: "Value error, must not be blank" }] }, 422),
  });
  renderTask();
  const section = await loaded();
  type(addBox(), " x");
  fireEvent.click(within(section).getByRole("button", { name: "Add comment" }));
  expect(await within(section).findByText("must not be blank")).toBeTruthy();
  expect(addBox().getAttribute("aria-invalid")).toBe("true");
  expect(addBox().value).toBe(" x");
});

// CON-01 and RT-03 (C): a stale edit gets 409 with the current comment. The text stays, the
// current text shows, and the next save sends the current revision
test("AT-28: a stale edit keeps the text and saves against the current revision", async () => {
  const current = comment("c1", { body: "Text from another tab", revision: 4 });
  const fetchMock = stub({
    [LIST]: () => list([comment("c1")]),
    [edit("c1")]: answers(() => json({ type: "revision_conflict", current }, 409), () => json(current)),
  });
  renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  type(within(section).getByLabelText("Edit comment"), "My words");
  fireEvent.click(within(section).getByRole("button", { name: "Save comment" }));
  expect(await within(section).findByText(EDIT_CONFLICT)).toBeTruthy();
  expect(within(section).getByText("Current text: Text from another tab")).toBeTruthy();
  expect((within(section).getByLabelText("Edit comment") as HTMLTextAreaElement).value).toBe("My words");
  fireEvent.click(within(section).getByRole("button", { name: "Save comment" }));
  await waitFor(() => expect(callsTo(fetchMock, edit("c1"))).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, edit("c1"))[1])["If-Match"]).toBe('"4"');
});

// AC-09 (C) and the RT-03 exception: 409 comment_hidden closes the edit and discards its text,
// because the author can no longer read the body
test("an edit of a comment that an administrator hid closes with its text", async () => {
  const fetchMock = stub({
    [LIST]: answers(() => list([comment("c1")]), () => list([comment("c1", { hidden: true, body: null })])),
    [edit("c1")]: () => json({ type: "comment_hidden" }, 409),
  });
  renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  type(within(section).getByLabelText("Edit comment"), "Unsaved words");
  fireEvent.click(within(section).getByRole("button", { name: "Save comment" }));
  expect(await within(section).findByText(EDIT_HIDDEN)).toBeTruthy();
  expect(within(section).queryByLabelText("Edit comment")).toBeNull();
  expect(section.textContent).not.toContain("Unsaved words");
  // Round 6: the answer refetches the list with no live frame, so the hidden body goes at once
  expect(callsTo(fetchMock, LIST)).toHaveLength(2);
  expect(within(section).getByText(HIDDEN_PLACEHOLDER)).toBeTruthy();
  expect(section.textContent).not.toContain("Body of c1");
});

// AC-09 (C): a refused edit (403) keeps the text and says why
test("an edit refused with 403 keeps the text", async () => {
  stub({ [LIST]: () => list([comment("c1")]), [edit("c1")]: () => json({ type: "forbidden" }, 403) });
  renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  type(within(section).getByLabelText("Edit comment"), "Kept edit");
  fireEvent.click(within(section).getByRole("button", { name: "Save comment" }));
  expect(await within(section).findByText(/^You cannot edit this comment/)).toBeTruthy();
  expect((within(section).getByLabelText("Edit comment") as HTMLTextAreaElement).value).toBe("Kept edit");
});

// A hide refused with 403 (the role changed) says that only administrators can hide
test("a hide refused with 403 names the rule", async () => {
  stub({ [LIST]: () => list([comment("c1", { author: BEA })]), [hide("c1")]: () => json({ type: "forbidden" }, 403) });
  renderTask(ADMIN);
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Hide/ }));
  expect(await within(section).findByText("Only service administrators can hide and unhide comments.")).toBeTruthy();
});

// Deploy step 1 (packet 077): the list answers 404 while the task is readable. The page keeps the
// task, says that the discussion is not available and reads the task again
test("a comment list 404 does not purge the task page", async () => {
  const fetchMock = stub({ [LIST]: () => json({ type: "not_found" }, 404) });
  renderTask();
  await screen.findByRole("heading", { level: 2, name: "Discussed task (T-82)" });
  expect(await within(discussion()).findByText("The discussion is not available.")).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, TASK).length).toBeGreaterThanOrEqual(2));
  expect(screen.getByRole("heading", { level: 2, name: "Discussed task (T-82)" })).toBeTruthy();
});

// Adversarial: markup in a comment body is text, never HTML
test("a comment body with markup is text", async () => {
  stub({ [LIST]: () => list([comment("c1", { body: '<img src=x onerror="alert(1)"><b>bold</b>' })]) });
  renderTask();
  const section = await loaded();
  expect(within(section).getByText('<img src=x onerror="alert(1)"><b>bold</b>')).toBeTruthy();
  expect(section.querySelector("img, b")).toBeNull();
});

// Adversarial: a comment ID that `encodeURIComponent` cannot encode sends nothing and fails
test("an edit of a comment with a broken ID sends nothing", async () => {
  const broken = "c\uD800";
  const fetchMock = stub({ [LIST]: () => list([comment(broken)]) });
  renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  type(within(section).getByLabelText("Edit comment"), "Words");
  fireEvent.click(within(section).getByRole("button", { name: "Save comment" }));
  expect(await within(section).findByText(SAVE_FAILED)).toBeTruthy();
  expect(fetchMock.mock.calls.some(([, init]) => init?.method === "PATCH")).toBe(false);
});

// Adversarial (AC-29 rule 4): a purge while the first list read is in flight. The late answer,
// which holds a body that a hide removed, shows nothing. The load after the purge shows the
// placeholder
test("AT-87: a late list answer from before a purge shows no hidden body", async () => {
  const slow = deferred();
  const fetchMock = stub({ [LIST]: answers(() => slow.promise, () => list([comment("c1", { author: BEA, hidden: true, body: null })])) });
  const { purges } = renderTask();
  await screen.findByRole("heading", { level: 3, name: "Discussion" });
  // Packet 101: the heading can show before the first load starts, so wait for its request
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(1));
  act(() => purges.purge(TASK_ID));
  expect(callsTo(fetchMock, LIST)).toHaveLength(2);
  await act(async () => slow.resolve(list([comment("c1", { author: BEA, body: SECRET })])));
  expect(await within(discussion()).findByText(HIDDEN_PLACEHOLDER)).toBeTruthy();
  expect(discussion().textContent).not.toContain(SECRET);
});

// A change of the task drops the discussion and the draft of the old task
test("a task switch drops the discussion and its draft", async () => {
  stub({
    [LIST]: () => list([comment("c1", { body: SECRET })]),
    [`GET /api/v1/tasks/${OTHER_TASK}`]: () => json(task({ id: OTHER_TASK, display_id: "T-83", title: "Other task" })),
    [`GET /api/v1/tasks/${OTHER_TASK}/activity?limit=50`]: () => json({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/tasks/${OTHER_TASK}/assignee-candidates?limit=200`]: () => json({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/tasks/${OTHER_TASK}/project-link-options`]: () => json({ team: PLATFORM, detach: false, destinations: [], total: 0 }),
  });
  const purges = new DiscussionPurges();
  purges.confirm(TASK_ID);
  purges.confirm(OTHER_TASK);
  const { show } = renderTask(CONTRIBUTOR, purges);
  await loaded();
  expect(discussion().textContent).toContain(SECRET);
  type(addBox(), "Draft for the first task");
  show(OTHER_TASK);
  await screen.findByRole("heading", { level: 2, name: "Other task (T-83)" });
  await settle();
  expect(document.body.textContent).not.toContain(SECRET);
  expect(document.body.textContent).not.toContain("Draft for the first task");
});

// ---- Live: a real LiveClient on a fake socket ----

class FakeChannel {
  static channels: FakeChannel[] = [];
  onmessage: ((event: MessageEvent) => void) | null = null;
  closed = false;
  constructor(readonly name: string) {
    FakeChannel.channels.push(this);
  }
  postMessage(): void {}
  close(): void {
    this.closed = true;
  }
}

let clients: LiveClient[] = [];

afterEach(() => {
  clients.forEach((client) => client.dispose());
  clients = [];
});

async function renderLive(me: Me = CONTRIBUTOR) {
  vi.stubGlobal("BroadcastChannel", FakeChannel);
  FakeChannel.channels = [];
  const server = new FakeServer();
  const purges = new DiscussionPurges();
  const client = new LiveClient({
    csrfToken: me.csrf_token,
    url: "wss://pm.localhost:8443/api/v1/live",
    socket: server.factory,
    random: () => 0,
    onSessionEnded: vi.fn(),
    onCheckSession: vi.fn(),
  });
  clients.push(client);
  client.start();
  render(
    <DiscussionPurgeContext.Provider value={purges}>
      <LiveContext.Provider value={client}>
        <TaskDetail taskId={TASK_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />
      </LiveContext.Provider>
    </DiscussionPurgeContext.Provider>,
  );
  await screen.findByRole("heading", { level: 3, name: "Discussion" });
  return { server, purges };
}

// AC-29 and the 077 rule: no comment request before `subscribed`, and a close holds the list
test("AT-87: the discussion loads only after subscribed, and a close holds it", async () => {
  const fetchMock = stub({ [LIST]: () => list([comment("c1", { body: SECRET })]) });
  const { server } = await renderLive();
  await screen.findByRole("heading", { level: 2, name: "Discussed task (T-82)" });
  await settle();
  expect(callsTo(fetchMock, LIST)).toHaveLength(0);
  expect(within(discussion()).getByText("Loading the discussion.")).toBeTruthy();
  const socket = server.accept();
  expect(await within(discussion()).findByText(SECRET)).toBeTruthy();
  socket.serverClose(1011);
  expect(discussion().textContent).not.toContain(SECRET);
  expect(within(discussion()).getByText("Loading the discussion.")).toBeTruthy();
});

// AT-87 and AT-31: a `comments` frame drops the shown bodies at once and refetches. The draft in
// the add box stays, and focus stays in the box (a live change does not interrupt input)
test("AT-87: a comments frame refetches and keeps the draft and focus", async () => {
  const fetchMock = stub({
    [LIST]: answers(() => list([comment("c1", { author: BEA, body: SECRET })]), () => list([comment("c1", { author: BEA, hidden: true, body: null })])),
  });
  const { server } = await renderLive();
  const socket = server.accept();
  const sub = socket.subOf(`task:${TASK_ID}`);
  expect(await within(discussion()).findByText(SECRET)).toBeTruthy();
  type(addBox(), "Half a thought");
  addBox().focus();
  socket.frame({ type: "task.changed", sub, task_id: TASK_ID, change: "comments" });
  expect(discussion().textContent).not.toContain(SECRET);
  expect(await within(discussion()).findByText(HIDDEN_PLACEHOLDER)).toBeTruthy();
  expect(callsTo(fetchMock, LIST)).toHaveLength(2);
  expect(addBox().value).toBe("Half a thought");
  expect(document.activeElement).toBe(addBox());
});

// RT-03 (C): an open edit keeps its text and its focus across a refetch. The RT-03 exception: it
// closes and discards the text when the refetched comment is hidden
test("an open edit survives a refetch and closes when its comment is hidden", async () => {
  let hidden = false;
  stub({ [LIST]: () => list([comment("c1", hidden ? { hidden: true, body: null } : {})]) });
  const { server } = await renderLive();
  const socket = server.accept();
  const sub = socket.subOf(`task:${TASK_ID}`);
  await within(discussion()).findByText("Body of c1");
  fireEvent.click(within(discussion()).getByRole("button", { name: /^Edit/ }));
  const box = within(discussion()).getByLabelText("Edit comment");
  type(box, "Edit in progress");
  box.focus();
  socket.frame({ type: "task.changed", sub, task_id: TASK_ID, change: "comments" });
  await settle();
  expect(within(discussion()).getByLabelText("Edit comment")).toBe(box);
  expect(document.activeElement).toBe(box);
  expect((box as HTMLTextAreaElement).value).toBe("Edit in progress");
  hidden = true;
  socket.frame({ type: "view.refetch", sub });
  expect(await within(discussion()).findByText(EDIT_HIDDEN)).toBeTruthy();
  expect(within(discussion()).queryByLabelText("Edit comment")).toBeNull();
  expect(document.body.textContent).not.toContain("Edit in progress");
});

// AT-31: focus on a control of the list stays on it across a refetch by another user's change
test("AT-31: focus on Hide returns after a refetch", async () => {
  stub({ [LIST]: () => list([comment("c1", { author: BEA })]) });
  const { server } = await renderLive(ADMIN);
  const socket = server.accept();
  const sub = socket.subOf(`task:${TASK_ID}`);
  const button = await within(discussion()).findByRole("button", { name: /^Hide/ });
  button.focus();
  socket.frame({ type: "task.changed", sub, task_id: TASK_ID, change: "comments" });
  await waitFor(() => expect(document.activeElement?.getAttribute("data-focus")).toBe("c1:hide"));
});

// AC-29 rule 3 (C): a lost task (subscription.closed, then 404) purges the page. The discussion
// and both drafts leave the page
test("AC-29: a page purge removes the discussion and every draft", async () => {
  let gone = false;
  stub({
    [TASK]: () => (gone ? json({ type: "not_found" }, 404) : json(task())),
    [ACTIVITY]: () => (gone ? json({ type: "not_found" }, 404) : json({ items: [], total: 0, next_cursor: null })),
    [LIST]: () => list([comment("c1", { body: SECRET })]),
  });
  const { server } = await renderLive();
  const socket = server.accept();
  const sub = socket.subOf(`task:${TASK_ID}`);
  await within(discussion()).findByText(SECRET);
  type(addBox(), "Draft that must go");
  fireEvent.click(within(discussion()).getByRole("button", { name: /^Edit/ }));
  type(within(discussion()).getByLabelText("Edit comment"), "Edit that must go");
  gone = true;
  socket.frame({ type: "subscription.closed", sub, reason: "access" });
  expect(await screen.findByText("This task was not found.")).toBeTruthy();
  const page = document.body.textContent ?? "";
  expect(page).not.toContain(SECRET);
  expect(page).not.toContain("Draft that must go");
  expect(page).not.toContain("Edit that must go");
  expect(screen.queryByRole("region", { name: "Discussion" })).toBeNull();
});

// AC-29 (spec 065 section f): a purge message of another tab drops the bodies here too
test("AT-87: a purge message of another tab drops the bodies", async () => {
  const fetchMock = stub({ [LIST]: () => list([comment("c1", { body: SECRET })]) });
  const { server } = await renderLive();
  server.accept();
  await within(discussion()).findByText(SECRET);
  const channel = FakeChannel.channels.find((each) => !each.closed && each.name === PURGE_CHANNEL);
  act(() => channel?.onmessage?.(new MessageEvent("message", { data: { view: DISCUSSION_VIEW, task_id: TASK_ID } })));
  expect(discussion().textContent).not.toContain(SECRET);
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
});

// ---- Round 2: focus after each action with an answer that arrives after React rendered ----

// Release a held answer after one macrotask, so React rendered the pending state first.
async function later(held: ReturnType<typeof deferred>, response: Response) {
  await settle();
  await act(async () => held.resolve(response));
  await settle();
}

const focusKey = () => document.activeElement?.getAttribute("data-focus");

// Finding 1: the refetched list arrives late and no live frame comes. Focus waits for it and lands
// on Unhide, never on the comment item of the old list
test("AT-31: after Hide, focus waits for the late list and lands on Unhide", async () => {
  const list2 = deferred();
  const hidden = comment("c1", { author: BEA, hidden: true, body: SECRET, moderation: MODERATION, revision: 2 });
  const fetchMock = stub({
    [LIST]: answers(() => list([comment("c1", { author: BEA })]), () => list2.promise),
    [hide("c1")]: () => json(hidden),
  });
  renderTask(ADMIN);
  const section = await loaded();
  pressEnter(within(section).getByRole("button", { name: /^Hide/ }));
  await waitFor(() => expect(callsTo(fetchMock, hide("c1"))).toHaveLength(1));
  await settle();
  // Round 3: Hide stays off until the refetched list arrives
  expect(within(section).getByRole("button", { name: /^Hide/ })).toHaveProperty("disabled", true);
  expect(focusKey()).not.toBe("c1:item");
  await later(list2, list([hidden]));
  await waitFor(() => expect(focusKey()).toBe("c1:unhide"));
});

// Finding 2: after each refusal, focus goes to a defined control (late answers)
test("AT-31: a refused add returns focus to the box", async () => {
  const held = deferred();
  stub({ [LIST]: () => list([]), [ADD]: () => held.promise });
  renderTask();
  const section = await loaded();
  type(addBox(), "Kept words");
  pressEnter(within(section).getByRole("button", { name: "Add comment" }));
  await later(held, json({ type: "forbidden" }, 403));
  await waitFor(() => expect(document.activeElement).toBe(addBox()));
});

test("AT-31: a refused edit returns focus to the edit box", async () => {
  const held = deferred();
  stub({ [LIST]: () => list([comment("c1")]), [edit("c1")]: () => held.promise });
  renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  type(within(section).getByLabelText("Edit comment"), "Kept edit");
  pressEnter(within(section).getByRole("button", { name: "Save comment" }));
  await later(held, json({ type: "forbidden" }, 403));
  await waitFor(() => expect(document.activeElement).toBe(within(section).getByLabelText("Edit comment")));
});

test("AT-31: an edit closed by comment_hidden moves focus to the message", async () => {
  const held = deferred();
  stub({ [LIST]: () => list([comment("c1")]), [edit("c1")]: () => held.promise });
  renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  type(within(section).getByLabelText("Edit comment"), "Lost edit");
  pressEnter(within(section).getByRole("button", { name: "Save comment" }));
  await later(held, json({ type: "comment_hidden" }, 409));
  await waitFor(() => expect(document.activeElement?.textContent).toBe(EDIT_HIDDEN));
});

test.each([
  ["Hide", false, hide],
  ["Unhide", true, unhide],
])("AT-31: a refused %s returns focus to the pressed control", async (name, isHidden, route) => {
  const held = deferred();
  stub({
    [LIST]: () => list([comment("c1", { author: BEA, hidden: isHidden, moderation: isHidden ? MODERATION : null })]),
    [route("c1")]: () => held.promise,
  });
  renderTask(ADMIN);
  const section = await loaded();
  pressEnter(within(section).getByRole("button", { name: new RegExp(`^${name} the comment`) }));
  await later(held, json({ type: "forbidden" }, 403));
  expect(await within(section).findByText("Only service administrators can hide and unhide comments.")).toBeTruthy();
  await waitFor(() => expect(focusKey()).toBe(`c1:${name.toLowerCase()}`));
});

// Load more: focus goes to the first comment of the added page (late answer)
test("AT-31: Load more moves focus to the first added comment", async () => {
  const held = deferred();
  stub({
    [LIST]: () => list([comment("c1")], "next-1", 2),
    [`GET /api/v1/tasks/${TASK_ID}/comments?limit=50&cursor=next-1`]: () => held.promise,
  });
  renderTask();
  const section = await loaded();
  pressEnter(within(section).getByRole("button", { name: LOAD_MORE }));
  await later(held, list([comment("c2")], null, 2));
  await waitFor(() => expect(focusKey()).toBe("c2:item"));
});

// Finding 3: an own write ends while Load more waits. The late page answer is stale, and the
// button does not stay off
test("Load more does not stay off after a write ends during its request", async () => {
  const held = deferred();
  stub({
    [LIST]: () => list([comment("c1")], "next-1", 3),
    [`GET /api/v1/tasks/${TASK_ID}/comments?limit=50&cursor=next-1`]: () => held.promise,
    [ADD]: () => json(comment("c9"), 201),
  });
  renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: LOAD_MORE }));
  await waitFor(() => expect(within(section).getByRole("button", { name: LOAD_MORE })).toHaveProperty("disabled", true));
  type(addBox(), "New words");
  fireEvent.click(within(section).getByRole("button", { name: "Add comment" }));
  expect(await within(section).findByText("Comment added.")).toBeTruthy();
  await later(held, list([comment("c2")], null, 3));
  await waitFor(() => expect(within(section).getByRole("button", { name: LOAD_MORE })).toHaveProperty("disabled", false));
  expect(within(section).queryByText("Body of c2")).toBeNull();
});

// Finding 7: the singular for one comment and one character
test("the counts use the singular for one", async () => {
  stub({ [LIST]: () => list([comment("c1")]) });
  renderTask();
  const section = await loaded();
  expect(within(section).getByText("1 comment.")).toBeTruthy();
  type(addBox(), "x".repeat(10_001));
  fireEvent.click(within(section).getByRole("button", { name: "Add comment" }));
  expect(await within(section).findByText("The comment is too long. Remove 1 character.")).toBeTruthy();
  type(addBox(), "x".repeat(10_002));
  fireEvent.click(within(section).getByRole("button", { name: "Add comment" }));
  expect(await within(section).findByText("The comment is too long. Remove 2 characters.")).toBeTruthy();
});

test("one shown of many uses the singular verb", async () => {
  stub({ [LIST]: () => list([comment("c1")], "next-1", 3) });
  renderTask();
  const section = await loaded();
  expect(within(section).getByText("1 of 3 comments is shown.")).toBeTruthy();
});

// Round 2 hardening (AC-09): an ordinary reader never sees a hidden body in the conflict text, and
// never sees the moderation actor, also when an answer holds them
test("an ordinary reader sees no hidden conflict text and no moderator", async () => {
  const current = comment("c1", { hidden: true, body: SECRET, revision: 4, moderation: MODERATION });
  stub({
    [LIST]: () => list([comment("c1"), comment("c2", { author: BEA, moderation: MODERATION })]),
    [edit("c1")]: () => json({ type: "revision_conflict", current }, 409),
  });
  renderTask();
  const section = await loaded();
  expect(section.textContent).not.toContain("Ada Admin");
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  type(within(section).getByLabelText("Edit comment"), "My words");
  fireEvent.click(within(section).getByRole("button", { name: "Save comment" }));
  expect(await within(section).findByText(EDIT_CONFLICT)).toBeTruthy();
  expect(section.textContent).not.toContain(SECRET);
  expect(within(section).queryByText(/^Current text:/)).toBeNull();
});

// ---- Round 3 ----

// Finding 1: the write stays pending until the refetched list arrives. A second press in that
// window sends nothing, so no duplicate comment and no spurious conflict
test("a second Add while the list refetches sends one POST", async () => {
  const list2 = deferred();
  const fetchMock = stub({
    [LIST]: answers(() => list([]), () => list2.promise),
    [ADD]: () => json(comment("c1", { body: "Once" }), 201),
  });
  renderTask();
  const section = await loaded();
  type(addBox(), "Once");
  fireEvent.click(within(section).getByRole("button", { name: "Add comment" }));
  await waitFor(() => expect(callsTo(fetchMock, ADD)).toHaveLength(1));
  await settle();
  const button = within(section).getByRole("button", { name: "Add comment" });
  expect(button).toHaveProperty("disabled", true);
  expect(addBox().disabled).toBe(true);
  fireEvent.click(button);
  fireEvent.submit(button.closest("form") as HTMLFormElement);
  await later(list2, list([comment("c1", { body: "Once" })]));
  expect(await within(section).findByText("Comment added.")).toBeTruthy();
  expect(callsTo(fetchMock, ADD)).toHaveLength(1);
  expect(addBox().value).toBe("");
});

test("a second Save while the list refetches sends one PATCH and shows no conflict", async () => {
  const list2 = deferred();
  const fetchMock = stub({
    [LIST]: answers(() => list([comment("c1")]), () => list2.promise),
    [edit("c1")]: () => json(comment("c1", { body: "Saved once", revision: 2 })),
  });
  renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  type(within(section).getByLabelText("Edit comment"), "Saved once");
  fireEvent.click(within(section).getByRole("button", { name: "Save comment" }));
  await waitFor(() => expect(callsTo(fetchMock, edit("c1"))).toHaveLength(1));
  await settle();
  const save = within(section).getByRole("button", { name: "Save comment" });
  expect(save).toHaveProperty("disabled", true);
  fireEvent.submit(save.closest("form") as HTMLFormElement);
  await later(list2, list([comment("c1", { body: "Saved once", revision: 2, edited_at: "2026-12-22T11:00:00Z" })]));
  expect(await within(section).findByText("Comment saved.")).toBeTruthy();
  expect(callsTo(fetchMock, edit("c1"))).toHaveLength(1);
  expect(within(section).queryByText(EDIT_CONFLICT)).toBeNull();
});

test.each([
  ["Hide", false, hide],
  ["Unhide", true, unhide],
])("a second %s while the list refetches sends one request", async (name, isHidden, route) => {
  const list2 = deferred();
  const before = comment("c1", { author: BEA, hidden: isHidden, moderation: isHidden ? MODERATION : null });
  const after = { ...before, hidden: !isHidden, moderation: MODERATION, revision: 2 };
  const fetchMock = stub({ [LIST]: answers(() => list([before]), () => list2.promise), [route("c1")]: () => json(after) });
  renderTask(ADMIN);
  const section = await loaded();
  const button = within(section).getByRole("button", { name: new RegExp(`^${name} the comment`) });
  fireEvent.click(button);
  await waitFor(() => expect(callsTo(fetchMock, route("c1"))).toHaveLength(1));
  await settle();
  expect(button).toHaveProperty("disabled", true);
  fireEvent.click(button);
  await later(list2, list([after]));
  expect(callsTo(fetchMock, route("c1"))).toHaveLength(1);
});

// Finding 2: an edit with no changes closes on a purge, whatever the refetch answers. The opened
// body never stays on the screen of an ordinary reader
test.each([
  ["a failed list", () => json({}, 500)],
  ["a 404 list", () => json({ type: "not_found" }, 404)],
  ["a held list", () => new Promise<Response>(() => undefined)],
])("a purge with %s closes an unchanged edit and shows no old body", async (_name, refetch) => {
  stub({ [LIST]: answers(() => list([comment("c1", { body: SECRET })]), refetch) });
  const { purges } = renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  expect((within(section).getByLabelText("Edit comment") as HTMLTextAreaElement).value).toBe(SECRET);
  act(() => purges.purge(TASK_ID));
  await settle();
  expect(within(section).queryByLabelText("Edit comment")).toBeNull();
  expect(screen.queryByDisplayValue(SECRET)).toBeNull();
  expect(document.body.textContent).not.toContain(SECRET);
  expect(within(section).getByText(EDIT_CLOSED_UNCHANGED)).toBeTruthy();
});

// Finding 2: changed text stays as unsaved input (RT-03), and closes when the list shows the
// comment hidden
test("a purge keeps a changed edit, which closes when the list shows the comment hidden", async () => {
  const list2 = deferred();
  stub({ [LIST]: answers(() => list([comment("c1", { body: SECRET })]), () => list2.promise) });
  const { purges } = renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  type(within(section).getByLabelText("Edit comment"), "My new words");
  act(() => purges.purge(TASK_ID));
  await settle();
  expect((within(section).getByLabelText("Edit comment") as HTMLTextAreaElement).value).toBe("My new words");
  expect(document.body.textContent).not.toContain(SECRET);
  await later(list2, list([comment("c1", { hidden: true, body: null })]));
  expect(await within(section).findByText(EDIT_HIDDEN)).toBeTruthy();
  expect(within(section).queryByLabelText("Edit comment")).toBeNull();
});

// Finding 3: a refetch loads at most 200 comments. An open edit on comment 230 stays on screen
test("an open edit beyond the 200 refetched comments stays on screen", async () => {
  const all = Array.from({ length: 250 }, (_, n) => comment(`c${n}`, { author: n === 230 ? ME : BEA }));
  stub({
    [LIST]: () => list(all, null, 250),
    [`GET /api/v1/tasks/${TASK_ID}/comments?limit=200`]: () => list(all.slice(0, 200), "next-200", 250),
  });
  const { purges } = renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit the comment/ }));
  const box = within(section).getByLabelText("Edit comment");
  type(box, "Edit of comment 230");
  act(() => purges.purge(TASK_ID));
  expect(await within(section).findByText("200 of 250 comments are shown.")).toBeTruthy();
  expect(within(section).getByLabelText("Edit comment")).toBe(box);
  expect((box as HTMLTextAreaElement).value).toBe("Edit of comment 230");
  expect(within(section).getByRole("button", { name: "Save comment" })).toBeTruthy();
});

// Finding 4: a conflict refetches the list. Cancel, then Edit, seeds the current text and revision,
// so the next save gets no second conflict
test("AT-28: after a conflict, Cancel and Edit save against the current revision", async () => {
  const current = comment("c1", { body: "Text from another tab", revision: 4 });
  const fetchMock = stub({
    [LIST]: answers(() => list([comment("c1")]), () => list([current])),
    [edit("c1")]: answers(() => json({ type: "revision_conflict", current }, 409), () => json({ ...current, body: "Final", revision: 5 })),
  });
  renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  type(within(section).getByLabelText("Edit comment"), "My words");
  fireEvent.click(within(section).getByRole("button", { name: "Save comment" }));
  expect(await within(section).findByText(EDIT_CONFLICT)).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
  fireEvent.click(within(section).getByRole("button", { name: "Cancel" }));
  fireEvent.click(await within(section).findByRole("button", { name: /^Edit/ }));
  const box = within(section).getByLabelText("Edit comment") as HTMLTextAreaElement;
  expect(box.value).toBe("Text from another tab");
  type(box, "Final");
  fireEvent.click(within(section).getByRole("button", { name: "Save comment" }));
  expect(await within(section).findByText("Comment saved.")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, edit("c1"))[1])["If-Match"]).toBe('"4"');
});

// ---- Round 4 ----

// Finding 3: after an own write with no purge, a failed refetch keeps the shown list. Try again
// loads it, and focus goes to the heading of the section
test("a failed refetch after an own write keeps the list, and Try again reloads it", async () => {
  stub({
    [LIST]: answers(() => list([comment("c1")]), () => json({}, 500), () => list([comment("c1"), comment("c2", { body: "Second" })])),
    [ADD]: () => json(comment("c2", { body: "Second" }), 201),
  });
  renderTask();
  const section = await loaded();
  type(addBox(), "Second");
  fireEvent.click(within(section).getByRole("button", { name: "Add comment" }));
  expect(await within(section).findByText(RELOAD_FAILED)).toBeTruthy();
  expect(within(section).getByText("Body of c1")).toBeTruthy();
  pressEnter(within(section).getByRole("button", { name: "Try again" }));
  expect(await within(section).findByText("Second")).toBeTruthy();
  expect(within(section).queryByText(RELOAD_FAILED)).toBeNull();
  await waitFor(() => expect(document.activeElement).toBe(within(section).getByRole("heading", { name: "Discussion" })));
});

// Finding 3: after a purge, a failed list shows no old comment. Try again loads the list
test("a failed list after a purge shows no old list, and Try again loads it", async () => {
  stub({ [LIST]: answers(() => list([comment("c1", { body: SECRET })]), () => json({}, 500), () => list([comment("c1", { hidden: true, body: null })])) });
  const { purges } = renderTask();
  const section = await loaded();
  act(() => purges.purge(TASK_ID));
  expect(await within(section).findByText(LOAD_FAILED)).toBeTruthy();
  expect(document.body.textContent).not.toContain(SECRET);
  const retry = within(section).getByRole("button", { name: "Try again" });
  pressEnter(retry);
  expect(await within(section).findByText(HIDDEN_PLACEHOLDER)).toBeTruthy();
  expect(within(section).queryByRole("button", { name: "Try again" })).toBeNull();
});

// Finding 3: a failed Try again keeps focus on Try again
test("a Try again that fails again keeps focus on Try again", async () => {
  const third = deferred();
  stub({ [LIST]: answers(() => json({}, 500), () => third.promise) });
  renderTask();
  const section = await screen.findByRole("region", { name: "Discussion" });
  pressEnter(await within(section).findByRole("button", { name: "Try again" }));
  await later(third, json({}, 500));
  await waitFor(() => expect(focusKey()).toBe("retry"));
});

// Finding 3 (generalising): a failed Load more keeps the shown pages, with Try again
test("a failed Load more keeps the shown pages", async () => {
  stub({
    [LIST]: () => list([comment("c1")], "next-1", 2),
    [`GET /api/v1/tasks/${TASK_ID}/comments?limit=50&cursor=next-1`]: () => json({}, 500),
  });
  renderTask();
  const section = await loaded();
  pressEnter(within(section).getByRole("button", { name: LOAD_MORE }));
  expect(await within(section).findByText(RELOAD_FAILED)).toBeTruthy();
  expect(within(section).getByText("Body of c1")).toBeTruthy();
  await waitFor(() => expect(focusKey()).toBe("more"));
});

// Finding 4: the refusals of edit and hide that had no test, with the messages of `refusal()`
test.each([
  ["edit", 404, { type: "not_found" }, "This comment is not available."],
  ["edit", 422, { detail: [{ loc: ["body", "body"], msg: "Value error, must not be blank" }] }, "The comment was not saved. Check the text."],
  // Round 7, finding 4: a save without If-Match (428)
  ["edit", 428, { type: "if_match_required" }, SAVE_FAILED],
  ["edit", 500, {}, SAVE_FAILED],
  ["hide", 404, { type: "not_found" }, "This comment is not available."],
  ["hide", 500, {}, SAVE_FAILED],
  // Round 5: unhide uses the same `refusal()` branch, on a hidden comment
  ["unhide", 404, { type: "not_found" }, "This comment is not available."],
  ["unhide", 500, {}, SAVE_FAILED],
])("a %s refused with %i shows its message", async (kind, status, body, message) => {
  const author = kind === "edit" ? ME : BEA;
  const hidden = kind === "unhide" ? { hidden: true, moderation: MODERATION } : {};
  const route = { edit, hide, unhide }[kind as "edit" | "hide" | "unhide"]("c1");
  const fetchMock = stub({
    [LIST]: () => list([comment("c1", { author, ...hidden })]),
    [route]: () => json(body, status),
  });
  renderTask(kind === "edit" ? CONTRIBUTOR : ADMIN);
  const section = await loaded();
  if (kind === "edit") {
    fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
    type(within(section).getByLabelText("Edit comment"), "Kept edit");
    fireEvent.click(within(section).getByRole("button", { name: "Save comment" }));
  } else {
    fireEvent.click(within(section).getByRole("button", { name: kind === "hide" ? /^Hide/ : /^Unhide/ }));
  }
  expect(await within(section).findByText(message)).toBeTruthy();
  if (kind === "edit") {
    expect((within(section).getByLabelText("Edit comment") as HTMLTextAreaElement).value).toBe("Kept edit");
  }
  expect(screen.getByRole("heading", { level: 2, name: "Discussed task (T-82)" })).toBeTruthy();
  // Round 6: a 404 (the comment is gone) refetches the list and reads the task again
  expect(callsTo(fetchMock, LIST)).toHaveLength(status === 404 ? 2 : 1);
  if (status === 404) {
    expect(callsTo(fetchMock, TASK).length).toBeGreaterThanOrEqual(2);
  }
});

// ---- Round 6 ----

// Finding 2: focus on Load more, then a purge reload returns the last page. Focus goes to the
// heading and the request ends. A later Load more button does not take focus
test("AT-31: a focus target that is gone after a reload ends at the heading", async () => {
  stub({
    [LIST]: answers(
      () => list([comment("c1")], "next-1", 2),
      () => list([comment("c1"), comment("c2")]),
      () => list([comment("c1"), comment("c2")], "next-2", 3),
    ),
  });
  const { purges } = renderTask();
  const section = await loaded();
  within(section).getByRole("button", { name: LOAD_MORE }).focus();
  act(() => purges.purge(TASK_ID));
  await waitFor(() => expect(focusKey()).toBe("heading"));
  expect(within(section).queryByRole("button", { name: LOAD_MORE })).toBeNull();
  addBox().focus();
  act(() => purges.purge(TASK_ID));
  expect(await within(section).findByRole("button", { name: LOAD_MORE })).toBeTruthy();
  await settle();
  expect(document.activeElement).toBe(addBox());
});

// ---- Round 7 ----

// Finding 2: a purge closes an unchanged edit while its save waits. Each failed answer keeps the
// edit closed, and the purged body never returns. Focus goes to the message
test.each([
  ["403", () => json({ type: "forbidden" }, 403), "You cannot edit this comment. The task is possibly closed, or your access changed."],
  ["422", () => json({ detail: [{ loc: ["body", "body"], msg: "Value error, must not be blank" }] }, 422), "The comment was not saved. Check the text."],
  ["500", () => json({}, 500), SAVE_FAILED],
  ["network", null, SAVE_FAILED],
])("a %s answer after a purge keeps the purged edit closed", async (_name, answer, message) => {
  const held = deferred();
  const fetchMock = stub({
    [LIST]: answers(() => list([comment("c1", { body: SECRET })]), () => new Promise<Response>(() => undefined)),
    [edit("c1")]: () => held.promise,
  });
  const { purges } = renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  fireEvent.click(within(section).getByRole("button", { name: "Save comment" }));
  await waitFor(() => expect(callsTo(fetchMock, edit("c1"))).toHaveLength(1));
  act(() => purges.purge(TASK_ID));
  await settle();
  expect(within(section).queryByLabelText("Edit comment")).toBeNull();
  await settle();
  if (answer === null) {
    await act(async () => held.reject(new TypeError("Failed to fetch")));
    await settle();
  } else {
    await later(held, answer());
  }
  expect(await within(section).findByText(message)).toBeTruthy();
  expect(within(section).queryByLabelText("Edit comment")).toBeNull();
  expect(screen.queryByDisplayValue(SECRET)).toBeNull();
  expect(document.body.textContent).not.toContain(SECRET);
  await waitFor(() => expect(document.activeElement?.textContent).toBe(message));
});

// Finding 2 (generalising): a purge keeps a changed edit. A failed save then shows its message on
// that edit and keeps the typed text. No old body shows
test("a failed save after a purge keeps the changed text and no old body", async () => {
  const held = deferred();
  const fetchMock = stub({
    [LIST]: answers(() => list([comment("c1", { body: SECRET })]), () => new Promise<Response>(() => undefined)),
    [edit("c1")]: () => held.promise,
  });
  const { purges } = renderTask();
  const section = await loaded();
  fireEvent.click(within(section).getByRole("button", { name: /^Edit/ }));
  type(within(section).getByLabelText("Edit comment"), "My new words");
  fireEvent.click(within(section).getByRole("button", { name: "Save comment" }));
  await waitFor(() => expect(callsTo(fetchMock, edit("c1"))).toHaveLength(1));
  act(() => purges.purge(TASK_ID));
  await later(held, json({}, 500));
  expect(await within(section).findByText(SAVE_FAILED)).toBeTruthy();
  expect((within(section).getByLabelText("Edit comment") as HTMLTextAreaElement).value).toBe("My new words");
  expect(document.body.textContent).not.toContain(SECRET);
});
