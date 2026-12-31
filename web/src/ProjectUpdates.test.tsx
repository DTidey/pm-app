// Packet 160 AC1 to AC6 (spec 147 sections a and c, I4-06): the written updates section of the
// project page. AT-02.21, AT-02.22, AT-12.14, AT-12.26 and AT-38.47 of the Increment 4
// catalogue are the web cases. The live cases AT-87.9 and AT-87.10 are in ProjectUpdatesLive.test.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { ProjectOverview } from "./ProjectOverview";
import { ageText } from "./ProjectUpdates";
import {
  ADMIN,
  CONTRIBUTOR,
  NOT_RATED_RAG,
  OWNER,
  PROJECT_ID,
  VIEWER,
  bodyOf,
  callsTo,
  deferred,
  headersOf,
  json,
  stubApi,
} from "./testSupport";
import { UPDATE_CONFLICT_MESSAGE } from "./UpdateDialogs";

const READ = `GET /api/v1/projects/${PROJECT_ID}`;
const LIST = `GET /api/v1/projects/${PROJECT_ID}/updates`;
const ADMIN_LIST = `GET /api/v1/projects/${PROJECT_ID}/updates?include_withdrawn=true`;
const PUBLISH = `POST /api/v1/projects/${PROJECT_ID}/updates`;
const UPDATE_ID = "0190c000-0000-7000-8000-000000000001";
const OLDER_ID = "0190c000-0000-7000-8000-000000000002";
const action = (name: string, id = UPDATE_ID) => `POST /api/v1/progress-updates/${id}/${name}`;
const REVISIONS = `GET /api/v1/progress-updates/${UPDATE_ID}/revisions`;

const VIEW = {
  id: PROJECT_ID,
  display_id: "P-7",
  name: "Website relaunch",
  owner: OWNER,
  visibility: "organisation",
  lifecycle_status: "active",
  archived: false,
  description: null,
  start_date: null,
  target_date: null,
  priority: "high",
  task_counts: { todo: 0, in_progress: 0, blocked: 0, done: 0 },
  rag: NOT_RATED_RAG,
};
const MANAGED = { ...VIEW, revision: 3, grants: [] };
const OWNER_ME: Me = { ...CONTRIBUTOR, id: OWNER.id, name: OWNER.name };

function update(id: string, body: string, extra: Record<string, unknown> = {}) {
  return {
    id,
    project_id: PROJECT_ID,
    author: OWNER,
    progress_published_at: "2027-01-05T09:30:00Z",
    edited_at: null,
    body,
    revision: 1,
    withdrawn: false,
    withdrawal: null,
    ...extra,
  };
}

const LATEST = update(UPDATE_ID, "Phase one is done.", { progress_published_at: "2027-01-06T10:00:00Z" });
const OLDER = update(OLDER_ID, "Kick-off held.");

function page(items: object[], cursor: string | null = null) {
  return { items, total: items.length, next_cursor: cursor };
}

// Answers in order. The last answer repeats.
function answers(...bodies: (object | Response)[]) {
  let index = 0;
  return () => {
    const next = bodies[Math.min(index++, bodies.length - 1)];
    return next instanceof Response ? next : json(next);
  };
}

const problem = (status: number, type?: string, extra: object = {}) =>
  () => json(type === undefined ? { detail: [{ loc: ["body", "body"], msg: "too long" }] } : { type, ...extra }, status);

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderPage(me: Me = OWNER_ME) {
  render(<ProjectOverview projectId={PROJECT_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

function facts(): Record<string, string> {
  const list = screen.getByLabelText("Latest written update");
  const terms = within(list).getAllByRole("term").map((term) => term.textContent ?? "");
  const values = within(list).getAllByRole("definition").map((value) => value.textContent ?? "");
  return Object.fromEntries(terms.map((term, index) => [term, values[index]]));
}

async function published() {
  return within(await screen.findByRole("list", { name: "Published updates" })).getAllByRole("article");
}

// Round 2 (WCAG 2.5.3): each item button names its update, after its visible text.
function named(text: string, published = "2027-01-06 10:00 UTC") {
  return `${text}${text === "Revisions" ? " of" : ""} the update published ${published}`;
}

async function openOn(item: HTMLElement, name: string, title: string, published?: string) {
  fireEvent.click(within(item).getByRole("button", { name: named(name, published) }));
  return screen.findByRole("dialog", { name: title });
}

function type(label: string, value: string, scope: HTMLElement = document.body) {
  fireEvent.change(within(scope).getByLabelText(label), { target: { value } });
}

// AT-02.21 (PUB-02): every reader reads the latest update with its author and age, and the list
// newest first. A viewer gets the same section
test("AT-02.21: the section shows the latest update, its author and age, and the list newest first", async () => {
  stubApi({ [READ]: () => json(VIEW), [LIST]: () => json(page([LATEST, OLDER])) });
  renderPage(VIEWER);
  const items = await published();
  expect(items.map((item) => item.textContent)).toEqual([
    "Published 2027-01-06 10:00 UTC by Olive OwnerPhase one is done.",
    "Published 2027-01-05 09:30 UTC by Olive OwnerKick-off held.",
  ]);
  const shown = facts();
  expect(shown["Latest update"]).toBe("2027-01-06 10:00 UTC");
  expect(shown.Author).toBe("Olive Owner");
  expect(shown.Age).toMatch(/^\d+ days?$/);
});

test("ageText counts whole days and never goes below zero", () => {
  const now = Date.parse("2027-01-10T12:00:00Z");
  expect(ageText("2027-01-10T08:00:00Z", now)).toBe("0 days");
  expect(ageText("2027-01-09T11:59:00Z", now)).toBe("1 day");
  expect(ageText("2027-01-01T12:00:00Z", now)).toBe("9 days");
  expect(ageText("2027-01-11T12:00:00Z", now)).toBe("0 days");
});

// AC1 (PUB-02): no published update gives "No written update" and no stale age. AT-12.20, the only
// update withdrawn, is in ProjectUpdatesLive.test.tsx
test("AC1: a project with no published update shows No written update", async () => {
  stubApi({ [READ]: () => json(VIEW), [LIST]: () => json(page([])) });
  renderPage(VIEWER);
  expect(await screen.findByText("No written update")).toBeTruthy();
  expect(screen.queryByLabelText("Latest written update")).toBeNull();
  expect(screen.queryByRole("list", { name: "Published updates" })).toBeNull();
});

// AT-12.14 (PUB-01, PUB-02): a corrected update shows the Edited marker with its time. The
// publication time stays
test("AT-12.14: a corrected update shows the Edited marker and keeps its publication time", async () => {
  const edited = { ...LATEST, edited_at: "2027-01-07T08:15:00Z", revision: 2 };
  stubApi({ [READ]: () => json(VIEW), [LIST]: () => json(page([edited])) });
  renderPage(VIEWER);
  const [item] = await published();
  expect(within(item).getByText("Edited")).toBeTruthy();
  expect(item.textContent).toContain("Published 2027-01-06 10:00 UTC by Olive Owner Edited 2027-01-07 08:15 UTC");
  expect(facts()["Latest update"]).toBe("2027-01-06 10:00 UTC");
});

// AT-38.47 (AC-02), AT-02.22 (AC-10): a Portfolio viewer and a Contributor who is not the owner get
// no publish, correct or withdraw control, no administrator list and no revisions
test.each([
  ["AT-38.47: a Portfolio viewer", VIEWER],
  ["AT-02.22: a Contributor who is not the owner", CONTRIBUTOR],
])("%s gets no update control", async (_name, me) => {
  const fetchMock = stubApi({ [READ]: () => json(VIEW), [LIST]: () => json(page([LATEST])) });
  renderPage(me);
  const [item] = await published();
  expect(within(item).queryAllByRole("button")).toHaveLength(0);
  expect(screen.queryByRole("form", { name: "Publish an update" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Publish update" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Show withdrawn updates" })).toBeNull();
  expect(callsTo(fetchMock, ADMIN_LIST)).toHaveLength(0);
});

// AC4, AT-02.21: the owner publishes. The list reads again, and the update shows as the latest
test("AT-02.21: the owner publishes an update, and it shows as the latest written update", async () => {
  const mine = update(UPDATE_ID, "Design signed off.", { progress_published_at: "2027-01-08T09:00:00Z" });
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: answers(page([OLDER]), page([mine, OLDER])),
    [PUBLISH]: () => json(mine, 201),
  });
  renderPage();
  await published();
  type("New update", "Design signed off.");
  expect(screen.getByText("18 of 10,000 characters")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Publish update" }));
  expect(await screen.findByText("Update published.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, PUBLISH)[0])).toEqual({ body: "Design signed off." });
  await waitFor(() => expect(facts()["Latest update"]).toBe("2027-01-08 09:00 UTC"));
  expect((screen.getByLabelText("New update") as HTMLTextAreaElement).value).toBe("");
});

// AC4 (DEC-62.11): a blank body and a body over 10,000 characters are refused before the send. The
// box has no maxLength, so nothing is cut
test("AC4: a blank or too long update is refused before the send and is not cut", async () => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED), [LIST]: () => json(page([])) });
  renderPage();
  await screen.findByText("No written update");
  fireEvent.click(screen.getByRole("button", { name: "Publish update" }));
  expect(await screen.findByText("Enter the update text.")).toBeTruthy();
  const long = "a".repeat(10_001);
  type("New update", long);
  const box = screen.getByLabelText("New update") as HTMLTextAreaElement;
  expect(box.maxLength).toBe(-1);
  expect(box.value).toHaveLength(10_001);
  expect(screen.getByText("10,001 of 10,000 characters")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Publish update" }));
  expect(await screen.findByText("The update is too long. Remove 1 character.")).toBeTruthy();
  expect(callsTo(fetchMock, PUBLISH)).toHaveLength(0);
});

// Adversarial (AC4): characters outside the Basic Multilingual Plane count once each, as the server
// counts them. 10,000 of them are accepted
test("AC4: 10,000 astral characters count as 10,000 and are sent", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: () => json(page([])),
    [PUBLISH]: () => json(LATEST, 201),
  });
  renderPage();
  await screen.findByText("No written update");
  type("New update", "\u{1F600}".repeat(10_000));
  expect(screen.getByText("10,000 of 10,000 characters")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Publish update" }));
  await waitFor(() => expect(callsTo(fetchMock, PUBLISH)).toHaveLength(1));
});

// AC4: each refusal keeps the text and shows its message. 403 and 404 read the page again
test.each([
  ["422", problem(422), "Check the update text.", false],
  ["403", () => json({ type: "forbidden" }, 403), "You cannot publish an update on this project.", true],
  ["404", () => json({ type: "not_found" }, 404), "This project is no longer available.", true],
  ["503", () => json({ type: "service_unavailable" }, 503), "The update was not published. Try again.", false],
])("AC4: a publish answer %s keeps the text", async (_status, answer, message, rereads) => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED), [LIST]: () => json(page([])), [PUBLISH]: answer });
  renderPage();
  await screen.findByText("No written update");
  const reads = callsTo(fetchMock, READ).length;
  type("New update", "Kept text");
  fireEvent.click(screen.getByRole("button", { name: "Publish update" }));
  expect(await screen.findByText(message)).toBeTruthy();
  expect((screen.getByLabelText("New update") as HTMLTextAreaElement).value).toBe("Kept text");
  if (rereads) {
    await waitFor(() => expect(callsTo(fetchMock, READ).length).toBeGreaterThan(reads));
  }
});

// Adversarial (AC4): a second press during a pending publish sends nothing more
test("AC4: a double press of Publish sends one request", async () => {
  const held = deferred();
  const fetchMock = stubApi({ [READ]: () => json(MANAGED), [LIST]: () => json(page([])), [PUBLISH]: () => held.promise });
  renderPage();
  await screen.findByText("No written update");
  type("New update", "Once");
  fireEvent.click(screen.getByRole("button", { name: "Publish update" }));
  fireEvent.click(screen.getByRole("button", { name: "Publish update" }));
  expect(await screen.findByText("Publishing.")).toBeTruthy();
  expect(callsTo(fetchMock, PUBLISH)).toHaveLength(1);
  held.resolve(json(LATEST, 201));
  expect(await screen.findByText("Update published.")).toBeTruthy();
});

// AC3, LIF-03: an archived project offers no publish form. The owner still corrects and withdraws
test("AC3: an archived project has no publish form, and the owner still corrects", async () => {
  const fetchMock = stubApi({
    [READ]: () => json({ ...MANAGED, archived: true }),
    [LIST]: () => json(page([LATEST])),
    [action("correct")]: () => json({ ...LATEST, body: "Fixed", revision: 2 }),
  });
  renderPage();
  const [item] = await published();
  expect(screen.queryByRole("button", { name: "Publish update" })).toBeNull();
  expect(within(item).getByRole("button", { name: named("Withdraw") })).toBeTruthy();
  const dialog = await openOn(item, "Correct", "Correct update");
  type("Update text", "Fixed", dialog);
  type("Reason", "Typo", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Save correction" }));
  expect(await screen.findByText("Update corrected.")).toBeTruthy();
  expect(callsTo(fetchMock, action("correct"))).toHaveLength(1);
});

// AC5 (PUB-01, CON-01): the correction sends If-Match, the new body and the reason
test("AC5: the owner corrects an update with If-Match and a reason", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: answers(page([LATEST]), page([{ ...LATEST, body: "Phase one is complete.", revision: 2, edited_at: "2027-01-07T08:15:00Z" }])),
    [action("correct")]: () => json({ ...LATEST, body: "Phase one is complete.", revision: 2 }),
  });
  renderPage();
  const [item] = await published();
  const dialog = await openOn(item, "Correct", "Correct update");
  expect((within(dialog).getByLabelText("Update text") as HTMLTextAreaElement).value).toBe("Phase one is done.");
  fireEvent.click(within(dialog).getByRole("button", { name: "Save correction" }));
  expect(await within(dialog).findByText("Enter a reason.")).toBeTruthy();
  type("Reason", "r".repeat(501), dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Save correction" }));
  expect(await within(dialog).findByText("The reason is too long. Remove 1 character.")).toBeTruthy();
  expect(callsTo(fetchMock, action("correct"))).toHaveLength(0);
  type("Update text", "Phase one is complete.", dialog);
  type("Reason", "Wording", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Save correction" }));
  expect(await screen.findByText("Update corrected.")).toBeTruthy();
  const [call] = callsTo(fetchMock, action("correct"));
  expect(headersOf(call)["If-Match"]).toBe('"1"');
  expect(bodyOf(call)).toEqual({ body: "Phase one is complete.", reason: "Wording" });
  await waitFor(() => expect(screen.getByText("Phase one is complete.")).toBeTruthy());
  expect(screen.queryByRole("dialog")).toBeNull();
});

// AC5 (CON-01): a stale correction keeps the input. The current update becomes the base, so the
// next save sends its revision
test("AT-28: a stale correction keeps the input and saves on the current revision next", async () => {
  const currentUpdate = { ...LATEST, body: "Changed elsewhere", revision: 4 };
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: () => json(page([LATEST])),
    [action("correct")]: answers(
      json({ type: "revision_conflict", current: currentUpdate }, 409),
      json({ ...currentUpdate, body: "Mine", revision: 5 }),
    ),
  });
  renderPage();
  const [item] = await published();
  const dialog = await openOn(item, "Correct", "Correct update");
  type("Update text", "Mine", dialog);
  type("Reason", "Fix", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Save correction" }));
  expect(await within(dialog).findByText(UPDATE_CONFLICT_MESSAGE)).toBeTruthy();
  expect((within(dialog).getByLabelText("Update text") as HTMLTextAreaElement).value).toBe("Mine");
  expect((within(dialog).getByLabelText("Reason") as HTMLTextAreaElement).value).toBe("Fix");
  fireEvent.click(within(dialog).getByRole("button", { name: "Save correction" }));
  expect(await screen.findByText("Update corrected.")).toBeTruthy();
  const calls = callsTo(fetchMock, action("correct"));
  expect(headersOf(calls[1])["If-Match"]).toBe('"4"');
});

// Adversarial (CON-01): a 409 whose `current` is no update record keeps the base until the list
// reads a newer revision of the update
test("AT-28: a conflict with no current record takes the newer revision of the list reread", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: answers(page([LATEST]), page([{ ...LATEST, revision: 7 }])),
    [action("withdraw")]: answers(json({ type: "revision_conflict", current: { id: "other" } }, 409), new Response(null, { status: 204 })),
  });
  renderPage();
  const [item] = await published();
  const dialog = await openOn(item, "Withdraw", "Withdraw update");
  type("Reason", "Wrong project", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Withdraw update" }));
  expect(await within(dialog).findByText(UPDATE_CONFLICT_MESSAGE)).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
  fireEvent.click(within(dialog).getByRole("button", { name: "Withdraw update" }));
  expect(await screen.findByText("Update withdrawn.")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, action("withdraw"))[1])["If-Match"]).toBe('"7"');
});

// AC5: every other refusal shows its message and keeps the input. A state refusal reads the list
test.each([
  ["409 update_withdrawn", problem(409, "update_withdrawn"), "This update is withdrawn."],
  ["404", () => json({ type: "not_found" }, 404), "This update is no longer available."],
  ["403", () => json({ type: "forbidden" }, 403), "You cannot change this update."],
  ["422", problem(422), "Check the text and the reason."],
  ["503", () => json({ type: "service_unavailable" }, 503), "The change was not saved. Try again."],
])("AC5: a correction answer %s shows its message", async (_name, answer, message) => {
  stubApi({ [READ]: () => json(MANAGED), [LIST]: () => json(page([LATEST])), [action("correct")]: answer });
  renderPage();
  const [item] = await published();
  const dialog = await openOn(item, "Correct", "Correct update");
  type("Reason", "Because", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Save correction" }));
  expect(await within(dialog).findByText(message)).toBeTruthy();
  expect((within(dialog).getByLabelText("Reason") as HTMLTextAreaElement).value).toBe("Because");
});

// AC5, PUB-01: the owner withdraws with If-Match and a reason. The update leaves with no placeholder
test("AC5: the owner withdraws an update, and it leaves the list", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: answers(page([LATEST, OLDER]), page([OLDER])),
    [action("withdraw")]: () => new Response(null, { status: 204 }),
  });
  renderPage();
  const [item] = await published();
  const dialog = await openOn(item, "Withdraw", "Withdraw update");
  type("Reason", "Posted on the wrong project", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Withdraw update" }));
  expect(await screen.findByText("Update withdrawn.")).toBeTruthy();
  const [call] = callsTo(fetchMock, action("withdraw"));
  expect(headersOf(call)["If-Match"]).toBe('"1"');
  expect(bodyOf(call)).toEqual({ reason: "Posted on the wrong project" });
  await waitFor(() => expect(screen.queryByText("Phase one is done.")).toBeNull());
  expect(facts()["Latest update"]).toBe("2027-01-05 09:30 UTC");
  expect(document.activeElement?.id).toBe("project-updates-heading");
});

// AC6: the owner who is not an administrator gets no administrator list and no revisions
test("AC6: the owner gets no withdrawn list, no Restore and no Revisions", async () => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED), [LIST]: () => json(page([LATEST])) });
  renderPage();
  const [item] = await published();
  expect(within(item).queryByRole("button", { name: named("Revisions") })).toBeNull();
  expect(screen.queryByRole("button", { name: "Show withdrawn updates" })).toBeNull();
  expect(callsTo(fetchMock, ADMIN_LIST)).toHaveLength(0);
});

// AT-12.26 (AC-20): an administrator opens the withdrawn list. It shows the withdrawn update with its
// reason and Restore. The restore sends a reason and no If-Match
test("AT-12.26: an administrator reads a withdrawn update with its reason and restores it", async () => {
  const gone = {
    ...OLDER,
    withdrawn: true,
    revision: 2,
    withdrawal: { withdrawn_at: "2027-01-06T12:00:00Z", withdrawn_by: OWNER, reason: "Duplicate" },
  };
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: answers(page([LATEST]), page([LATEST, OLDER])),
    [ADMIN_LIST]: answers(page([LATEST, gone]), page([LATEST, { ...OLDER, revision: 3 }])),
    [action("restore", OLDER_ID)]: () => json({ ...OLDER, revision: 3 }),
  });
  renderPage(ADMIN);
  await published();
  const toggle = screen.getByRole("button", { name: "Show withdrawn updates" });
  fireEvent.click(toggle);
  const list = await screen.findByRole("list", { name: "Withdrawn updates" });
  const items = within(list).getAllByRole("article");
  expect(items).toHaveLength(1);
  expect(items[0].textContent).toContain("Withdrawn 2027-01-06 12:00 UTC by Olive Owner. Reason: Duplicate");
  expect(items[0].textContent).toContain("Kick-off held.");
  const dialog = await openOn(items[0], "Restore", "Restore update", "2027-01-05 09:30 UTC");
  type("Reason", "Not a duplicate", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Restore update" }));
  expect(await screen.findByText("Update restored.")).toBeTruthy();
  const [call] = callsTo(fetchMock, action("restore", OLDER_ID));
  expect(headersOf(call)["If-Match"]).toBeUndefined();
  expect(bodyOf(call)).toEqual({ reason: "Not a duplicate" });
  expect(await screen.findByText("No withdrawn update.")).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
});

// AC6 (PUB-01, AC-20): an administrator reads the revisions with kind, actor, time and reason
test("AC6: an administrator reads the revisions of an update", async () => {
  stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: () => json(page([LATEST])),
    [REVISIONS]: () =>
      json(
        page([
          { id: "r1", kind: "published", body: "Phase one done.", reason: null, actor: OWNER, occurred_at: "2027-01-06T10:00:00Z" },
          { id: "r2", kind: "corrected", body: "Phase one is done.", reason: "Grammar", actor: { id: ADMIN.id, name: ADMIN.name }, occurred_at: "2027-01-07T10:00:00Z" },
        ]),
      ),
  });
  renderPage(ADMIN);
  const [item] = await published();
  const dialog = await openOn(item, "Revisions", "Update revisions");
  const entries = within(await within(dialog).findByRole("list", { name: "Revisions" })).getAllByRole("listitem");
  expect(entries.map((entry) => entry.textContent)).toEqual([
    "Published 2027-01-06 10:00 UTC by Olive OwnerPhase one done.",
    "Corrected 2027-01-07 10:00 UTC by Ada AdminReason: GrammarPhase one is done.",
  ]);
  fireEvent.click(within(dialog).getByRole("button", { name: "Close" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  expect(document.activeElement).toBe(within(item).getByRole("button", { name: named("Revisions") }));
});

// AC1: Load more reads the next page with the cursor and appends it
test("AC1: Load more appends the next page of updates", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(VIEW),
    [LIST]: () => json(page([LATEST], "next-1")),
    [`${LIST}?cursor=next-1`]: () => json(page([OLDER])),
  });
  renderPage(VIEWER);
  await published();
  fireEvent.click(screen.getByRole("button", { name: "Load more updates" }));
  await waitFor(async () => expect(await published()).toHaveLength(2));
  expect(screen.queryByRole("button", { name: "Load more updates" })).toBeNull();
  expect(callsTo(fetchMock, `${LIST}?cursor=next-1`)).toHaveLength(1);
});

// AC1: a failed read says so. Refresh reads the list again
test("AC1: a failed read shows a message, and Refresh reads the updates again", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(VIEW),
    [LIST]: answers(json({ type: "service_unavailable" }, 503), page([LATEST])),
  });
  renderPage(VIEWER);
  expect(await screen.findByText("The updates did not load. Try Refresh.")).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await published();
  expect(callsTo(fetchMock, LIST)).toHaveLength(2);
});

// Round 2: the role and state matrix of the administrator, the withdrawn list states and the restore
// and withdraw refusals.
const GONE = {
  ...OLDER,
  withdrawn: true,
  revision: 2,
  withdrawal: { withdrawn_at: "2027-01-06T12:00:00Z", withdrawn_by: OWNER, reason: "Duplicate" },
};

async function openWithdrawn() {
  fireEvent.click(await screen.findByRole("button", { name: "Show withdrawn updates" }));
  return screen.findByRole("list", { name: "Withdrawn updates" });
}

// AC3, AC6, LIF-03: an administrator on an archived project gets no publish form, but Correct and
// Withdraw on a published update, and Restore and Revisions on a withdrawn one
test("AC3, AC6: an administrator on an archived project corrects, withdraws, restores and reads revisions", async () => {
  stubApi({
    [READ]: () => json({ ...MANAGED, archived: true }),
    [LIST]: () => json(page([LATEST])),
    [ADMIN_LIST]: () => json(page([LATEST, GONE])),
  });
  renderPage(ADMIN);
  const [item] = await published();
  expect(screen.queryByRole("button", { name: "Publish update" })).toBeNull();
  expect(screen.queryByLabelText("New update")).toBeNull();
  for (const text of ["Correct", "Withdraw", "Revisions"]) {
    expect(within(item).getByRole("button", { name: named(text) })).toBeTruthy();
  }
  const [gone] = within(await openWithdrawn()).getAllByRole("article");
  for (const text of ["Restore", "Revisions"]) {
    expect(within(gone).getByRole("button", { name: named(text, "2027-01-05 09:30 UTC") })).toBeTruthy();
  }
  expect(within(gone).queryByRole("button", { name: named("Correct", "2027-01-05 09:30 UTC") })).toBeNull();
});

// AC3: an administrator on a project that is not archived gets the publish form
test("AC3: an administrator on an open project gets the publish form", async () => {
  stubApi({ [READ]: () => json(MANAGED), [LIST]: () => json(page([LATEST])) });
  renderPage(ADMIN);
  await published();
  expect(screen.getByRole("form", { name: "Publish an update" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Publish update" })).toBeTruthy();
});

// AC6: Hide withdrawn updates closes the list. Opening it again reads it again
test("AC6: Hide withdrawn updates closes the administrator list", async () => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED), [LIST]: () => json(page([LATEST])), [ADMIN_LIST]: () => json(page([GONE])) });
  renderPage(ADMIN);
  await openWithdrawn();
  const hide = screen.getByRole("button", { name: "Hide withdrawn updates" });
  expect(hide.getAttribute("aria-expanded")).toBe("true");
  fireEvent.click(hide);
  await waitFor(() => expect(screen.queryByRole("list", { name: "Withdrawn updates" })).toBeNull());
  expect(screen.getByRole("button", { name: "Show withdrawn updates" }).getAttribute("aria-expanded")).toBe("false");
  await openWithdrawn();
  expect(callsTo(fetchMock, ADMIN_LIST)).toHaveLength(2);
});

// AC6: a page with no withdrawn item but a next cursor shows no empty state, only Load more. The
// next page holds the withdrawn update
test("AC6: the withdrawn list loads more and shows the empty state only on the last page", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: () => json(page([LATEST])),
    [ADMIN_LIST]: () => json(page([LATEST], "w-2")),
    [`${ADMIN_LIST}&cursor=w-2`]: () => json(page([GONE])),
  });
  renderPage(ADMIN);
  await published();
  fireEvent.click(screen.getByRole("button", { name: "Show withdrawn updates" }));
  const more = await screen.findByRole("button", { name: "Load more withdrawn updates" });
  expect(screen.queryByText("No withdrawn update.")).toBeNull();
  fireEvent.click(more);
  const list = await screen.findByRole("list", { name: "Withdrawn updates" });
  expect(within(list).getAllByRole("article")[0].textContent).toContain("Reason: Duplicate");
  expect(screen.queryByRole("button", { name: "Load more withdrawn updates" })).toBeNull();
  expect(callsTo(fetchMock, `${ADMIN_LIST}&cursor=w-2`)).toHaveLength(1);
});

test("AC6: the withdrawn list with no withdrawn update and no next page shows the empty state", async () => {
  stubApi({ [READ]: () => json(MANAGED), [LIST]: () => json(page([LATEST])), [ADMIN_LIST]: () => json(page([LATEST])) });
  renderPage(ADMIN);
  await published();
  fireEvent.click(screen.getByRole("button", { name: "Show withdrawn updates" }));
  expect(await screen.findByText("No withdrawn update.")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Load more withdrawn updates" })).toBeNull();
});

// AC6: a restore of an update that is no longer withdrawn shows the state message
test("AC6: a restore answer 409 update_not_withdrawn shows its message", async () => {
  stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: () => json(page([LATEST])),
    [ADMIN_LIST]: () => json(page([GONE])),
    [action("restore", OLDER_ID)]: problem(409, "update_not_withdrawn"),
  });
  renderPage(ADMIN);
  const [gone] = within(await openWithdrawn()).getAllByRole("article");
  const dialog = await openOn(gone, "Restore", "Restore update", "2027-01-05 09:30 UTC");
  type("Reason", "Back", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Restore update" }));
  expect(await within(dialog).findByText("This update is not withdrawn.")).toBeTruthy();
});

// AC5: the withdraw Dialog shows each refusal and keeps the reason
test.each([
  ["404", () => json({ type: "not_found" }, 404), "This update is no longer available."],
  ["403", () => json({ type: "forbidden" }, 403), "You cannot change this update."],
  ["503", () => json({ type: "service_unavailable" }, 503), "The change was not saved. Try again."],
])("AC5: a withdrawal answer %s shows its message", async (_name, answer, message) => {
  stubApi({ [READ]: () => json(MANAGED), [LIST]: () => json(page([LATEST])), [action("withdraw")]: answer });
  renderPage();
  const [item] = await published();
  const dialog = await openOn(item, "Withdraw", "Withdraw update");
  type("Reason", "Because", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Withdraw update" }));
  expect(await within(dialog).findByText(message)).toBeTruthy();
  expect((within(dialog).getByLabelText("Reason") as HTMLTextAreaElement).value).toBe("Because");
});

// Round 3: the focus after a Dialog closes. It returns to the opener, unless the item leaves its
// list (a withdrawal or a restoration). The withdrawal case is in "AC5: the owner withdraws ..."
test("AC5: after a successful correction the focus returns to Correct", async () => {
  stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: answers(page([LATEST]), page([{ ...LATEST, body: "Fixed", revision: 2 }])),
    [action("correct")]: () => json({ ...LATEST, body: "Fixed", revision: 2 }),
  });
  renderPage();
  const [item] = await published();
  const dialog = await openOn(item, "Correct", "Correct update");
  type("Update text", "Fixed", dialog);
  type("Reason", "Typo", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Save correction" }));
  expect(await screen.findByText("Update corrected.")).toBeTruthy();
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  await waitFor(() => expect(screen.getByText("Fixed")).toBeTruthy());
  expect(document.activeElement).toBe(within(item).getByRole("button", { name: named("Correct") }));
});

test.each([
  ["Correct", "Correct update"],
  ["Withdraw", "Withdraw update"],
])("AC5: Cancel on the %s Dialog returns the focus to its opener", async (opener, title) => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED), [LIST]: () => json(page([LATEST])) });
  renderPage();
  const [item] = await published();
  const dialog = await openOn(item, opener, title);
  fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  expect(document.activeElement).toBe(within(item).getByRole("button", { name: named(opener) }));
  expect(callsTo(fetchMock, action("correct"))).toHaveLength(0);
  expect(callsTo(fetchMock, action("withdraw"))).toHaveLength(0);
});

// Round 3 (AC6): the revisions Dialog pages, a denied read and a failed read
const revision = (id: string, kind: string, body: string, occurred: string) => ({
  id,
  kind,
  body,
  reason: kind === "published" ? null : "Because",
  actor: OWNER,
  occurred_at: occurred,
});

async function openRevisions() {
  const [item] = await published();
  return openOn(item, "Revisions", "Update revisions");
}

test("AC6: Load more revisions appends the next page with the cursor", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: () => json(page([LATEST])),
    [REVISIONS]: () => json(page([revision("r1", "published", "First body", "2027-01-06T10:00:00Z")], "r-2")),
    [`${REVISIONS}?cursor=r-2`]: () => json(page([revision("r2", "corrected", "Second body", "2027-01-07T10:00:00Z")])),
  });
  renderPage(ADMIN);
  const dialog = await openRevisions();
  fireEvent.click(await within(dialog).findByRole("button", { name: "Load more revisions" }));
  await waitFor(() => expect(within(dialog).getAllByRole("listitem")).toHaveLength(2));
  const bodies = within(dialog).getAllByRole("listitem").map((entry) => entry.textContent ?? "");
  expect(bodies[0]).toContain("First body");
  expect(bodies[1]).toContain("Second body");
  expect(within(dialog).queryByRole("button", { name: "Load more revisions" })).toBeNull();
  expect(callsTo(fetchMock, `${REVISIONS}?cursor=r-2`)).toHaveLength(1);
  expect(callsTo(fetchMock, REVISIONS)).toHaveLength(1);
});

test.each([
  ["403", () => json({ type: "forbidden" }, 403), "You cannot read the revisions of this update."],
  ["503", () => json({ type: "service_unavailable" }, 503), "The revisions did not load. Close and try again."],
])("AC6: a revisions answer %s shows its message and no revision", async (_name, answer, message) => {
  stubApi({ [READ]: () => json(MANAGED), [LIST]: () => json(page([LATEST])), [REVISIONS]: answer });
  renderPage(ADMIN);
  const dialog = await openRevisions();
  expect(await within(dialog).findByText(message)).toBeTruthy();
  expect(within(dialog).queryByRole("list", { name: "Revisions" })).toBeNull();
  expect(within(dialog).queryByText("Loading.")).toBeNull();
});

test.each([
  ["403", () => json({ type: "forbidden" }, 403), "You cannot read the revisions of this update.", false],
  ["503", () => json({ type: "service_unavailable" }, 503), "The revisions did not load. Close and try again.", true],
])("AC6: a Load more revisions answer %s shows its message", async (_name, answer, message, kept) => {
  stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: () => json(page([LATEST])),
    [REVISIONS]: () => json(page([revision("r1", "published", "First body", "2027-01-06T10:00:00Z")], "r-2")),
    [`${REVISIONS}?cursor=r-2`]: answer,
  });
  renderPage(ADMIN);
  const dialog = await openRevisions();
  fireEvent.click(await within(dialog).findByRole("button", { name: "Load more revisions" }));
  expect(await within(dialog).findByText(message)).toBeTruthy();
  expect(within(dialog).queryByText("First body") !== null).toBe(kept);
});

// Round 3 (generalising check): the list reads and the restore refusals that had no test
test("AC1: a denied update list shows no update", async () => {
  stubApi({ [READ]: () => json(VIEW), [LIST]: () => json({ type: "forbidden" }, 403) });
  renderPage(VIEWER);
  expect(await screen.findByText("You cannot read these updates.")).toBeTruthy();
  expect(screen.queryByRole("list", { name: "Published updates" })).toBeNull();
  expect(screen.queryByLabelText("Latest written update")).toBeNull();
});

test.each([
  ["403", () => json({ type: "forbidden" }, 403), "You cannot read these updates.", false],
  ["503", () => json({ type: "service_unavailable" }, 503), "More updates did not load. Try again.", true],
])("AC1: a Load more answer %s shows its message", async (_name, answer, message, kept) => {
  stubApi({ [READ]: () => json(VIEW), [LIST]: () => json(page([LATEST], "next-1")), [`${LIST}?cursor=next-1`]: answer });
  renderPage(VIEWER);
  await published();
  fireEvent.click(screen.getByRole("button", { name: "Load more updates" }));
  expect(await screen.findByText(message)).toBeTruthy();
  expect(screen.queryByText("Phase one is done.") !== null).toBe(kept);
});

test.each([
  ["403", () => json({ type: "forbidden" }, 403), "You cannot change this update."],
  ["503", () => json({ type: "service_unavailable" }, 503), "The change was not saved. Try again."],
])("AC6: a restore answer %s shows its message and keeps the reason", async (_name, answer, message) => {
  stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: () => json(page([LATEST])),
    [ADMIN_LIST]: () => json(page([GONE])),
    [action("restore", OLDER_ID)]: answer,
  });
  renderPage(ADMIN);
  const [gone] = within(await openWithdrawn()).getAllByRole("article");
  const dialog = await openOn(gone, "Restore", "Restore update", "2027-01-05 09:30 UTC");
  type("Reason", "Back", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Restore update" }));
  expect(await within(dialog).findByText(message)).toBeTruthy();
  expect((within(dialog).getByLabelText("Reason") as HTMLTextAreaElement).value).toBe("Back");
});

// Round 4 (AC5): the refusal drops the update from the list reread, so the Dialog shows no body.
// The specific message of the refusal still shows
test.each([
  ["correction", "Correct", "Correct update", "Save correction"],
  ["withdrawal", "Withdraw", "Withdraw update", "Withdraw update"],
])("AC5: a %s answer 409 update_withdrawn keeps its message after the update leaves the list", async (_name, opener, title, submit) => {
  stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: answers(page([LATEST]), page([])),
    [action("correct")]: problem(409, "update_withdrawn"),
    [action("withdraw")]: problem(409, "update_withdrawn"),
  });
  renderPage();
  const [item] = await published();
  const dialog = await openOn(item, opener, title);
  type("Reason", "Because", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: submit }));
  expect(await within(dialog).findByText("This update is no longer available.")).toBeTruthy();
  expect(within(dialog).getByText("This update is withdrawn.")).toBeTruthy();
  expect(within(dialog).queryByLabelText("Reason")).toBeNull();
  expect(dialog.textContent).not.toContain("Phase one is done.");
});

// Round 5 (AC-29): every path that learns of a withdrawal removes the update, also when the list
// reread after it fails
const unavailable = () => json({ type: "service_unavailable" }, 503);

test("AC5: after an own withdrawal a failed reread shows neither the update nor its buttons", async () => {
  stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: answers(page([LATEST, OLDER]), json({ type: "service_unavailable" }, 503)),
    [action("withdraw")]: () => new Response(null, { status: 204 }),
  });
  renderPage();
  const [item] = await published();
  const dialog = await openOn(item, "Withdraw", "Withdraw update");
  type("Reason", "Wrong project", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Withdraw update" }));
  expect(await screen.findByText("Update withdrawn.")).toBeTruthy();
  await waitFor(() => expect(screen.queryByText("Phase one is done.")).toBeNull());
  expect(screen.queryByRole("button", { name: named("Correct") })).toBeNull();
  expect(screen.queryByRole("button", { name: named("Withdraw") })).toBeNull();
  await waitFor(() => expect(screen.getByText("The updates did not reload. Try Refresh.")).toBeTruthy());
  expect(screen.queryByText("Phase one is done.")).toBeNull();
});

test.each([
  ["a withdrawal answer 404", "Withdraw", "Withdraw update", "Withdraw update", () => json({ type: "not_found" }, 404)],
  ["a correction answer 409 update_withdrawn", "Correct", "Correct update", "Save correction", problem(409, "update_withdrawn")],
])("AC5: after %s a failed reread does not show the update", async (_name, opener, title, submit, answer) => {
  stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: answers(page([LATEST, OLDER]), json({ type: "service_unavailable" }, 503)),
    [action("withdraw")]: answer,
    [action("correct")]: answer,
  });
  renderPage();
  const [item] = await published();
  const dialog = await openOn(item, opener, title);
  type("Reason", "Because", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: submit }));
  // The 404 message and the gone description have the same text.
  expect((await within(dialog).findAllByText("This update is no longer available.")).length).toBeGreaterThan(0);
  expect(dialog.textContent).not.toContain("Phase one is done.");
  await waitFor(() => expect(screen.getByText("The updates did not reload. Try Refresh.")).toBeTruthy());
  expect(screen.queryByRole("list", { name: "Published updates" })).toBeNull();
});

// Round 5 (AC4): a new publish clears the status line of the one before
test("AC4: a failed publish after a successful one does not show the old success text", async () => {
  stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: () => json(page([LATEST])),
    [PUBLISH]: answers(json(LATEST, 201), unavailable()),
  });
  renderPage();
  await published();
  type("New update", "First");
  fireEvent.click(screen.getByRole("button", { name: "Publish update" }));
  expect(await screen.findByText("Update published.")).toBeTruthy();
  type("New update", "Second");
  fireEvent.click(screen.getByRole("button", { name: "Publish update" }));
  expect(await screen.findByText("The update was not published. Try again.")).toBeTruthy();
  expect(screen.queryByText("Update published.")).toBeNull();
});

// Round 6: a restore 404 names an update that is not in the ordinary list. The ordinary list does
// not fail closed, so a failed reread keeps it
test("AC6: a restore answer 404 keeps the ordinary list when its reread fails", async () => {
  stubApi({
    [READ]: () => json(MANAGED),
    [LIST]: answers(page([LATEST]), json({ type: "service_unavailable" }, 503)),
    [ADMIN_LIST]: () => json(page([GONE])),
    [action("restore", OLDER_ID)]: () => json({ type: "not_found" }, 404),
  });
  renderPage(ADMIN);
  const [gone] = within(await openWithdrawn()).getAllByRole("article");
  const dialog = await openOn(gone, "Restore", "Restore update", "2027-01-05 09:30 UTC");
  type("Reason", "Back", dialog);
  fireEvent.click(within(dialog).getByRole("button", { name: "Restore update" }));
  expect(await within(dialog).findByText("This update is no longer available.")).toBeTruthy();
  expect(await screen.findByText("The updates did not load. Try Refresh.")).toBeTruthy();
  // The open modal Dialog hides the page from role queries, so the check reads the text.
  expect(screen.getByText("Phase one is done.")).toBeTruthy();
});
