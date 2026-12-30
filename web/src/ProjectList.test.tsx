// Packet 013 AC3, AC12, AC13: the project list, the viewer rule and the focus refresh.
import { act, cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { ProjectList } from "./ProjectList";
import {
  CONTRIBUTOR,
  PROJECT_ID,
  READ_TOKEN,
  VIEWER,
  callsTo,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const LIST = "GET /api/v1/projects?limit=200";
const PROJECT = {
  id: PROJECT_ID,
  display_id: "P-7",
  name: "Website relaunch",
  lifecycle_status: "on_hold",
  task_counts: { todo: 2, in_progress: 1, blocked: 3, done: 4 },
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderList(me = CONTRIBUTOR, onSignedOut = vi.fn<() => void>()) {
  const navigate = vi.fn<(path: string) => void>();
  render(<ProjectList me={me} navigate={navigate} onSignedOut={onSignedOut} />);
  return { navigate, onSignedOut };
}

test("shows display ID, name, status and the four task counts. Opening is a user action", async () => {
  const fetchMock = stubApi({ [LIST]: () => json({ items: [PROJECT], total: 1, next_cursor: null }) });
  renderList();
  const row = (await screen.findByText("P-7")).closest("tr") as HTMLElement;
  const cells = within(row).getAllByRole("cell").map((cell) => cell.textContent);
  expect(cells).toEqual(["P-7", "Website relaunch", "On Hold", "2", "1", "3", "4"]);
  const headers = screen.getAllByRole("columnheader").map((cell) => cell.textContent);
  expect(headers).toEqual(["ID", "Name", "Status", "To Do", "In Progress", "Blocked", "Done"]);
  expect(headersOf(callsTo(fetchMock, LIST)[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
});

test("a Contributor gets Create project and a board link", async () => {
  stubApi({ [LIST]: () => json({ items: [PROJECT], total: 1, next_cursor: null }) });
  const { navigate } = renderList();
  const link = await screen.findByRole("link", { name: "Website relaunch" });
  expect(link.getAttribute("href")).toBe(`/projects/${PROJECT_ID}`);
  link.click();
  expect(navigate).toHaveBeenCalledWith(`/projects/${PROJECT_ID}`);
  expect(screen.getByRole("button", { name: "Create project" })).toBeTruthy();
});

// Packet 152 AC7 (spec 147 section a, AT-38): the name links a viewer to the project page, never
// to the board.
test("a Portfolio viewer gets no Create project and no board link, only the project page link", async () => {
  stubApi({ [LIST]: () => json({ items: [PROJECT], total: 1, next_cursor: null }) });
  const { navigate } = renderList(VIEWER);
  const link = await screen.findByRole("link", { name: "Website relaunch" });
  expect(screen.queryByRole("button", { name: "Create project" })).toBeNull();
  expect(screen.getAllByRole("link")).toHaveLength(1);
  expect(link.getAttribute("href")).toBe(`/projects/${PROJECT_ID}/overview`);
  link.click();
  expect(navigate).toHaveBeenCalledWith(`/projects/${PROJECT_ID}/overview`);
  expect(screen.getByText("4")).toBeTruthy();
});

test("says how many are shown when the API has more", async () => {
  stubApi({ [LIST]: () => json({ items: [PROJECT], total: 250, next_cursor: "c" }) });
  renderList();
  expect(await screen.findByText("1 of 250 shown.")).toBeTruthy();
});

test("an empty list says No projects.", async () => {
  stubApi({ [LIST]: () => json({ items: [], total: 0, next_cursor: null }) });
  renderList();
  expect(await screen.findByText("No projects.")).toBeTruthy();
});

test("a failed load shows an alert", async () => {
  stubApi({ [LIST]: () => json({}, 500) });
  renderList();
  expect((await screen.findByRole("alert")).textContent).toBe(
    "The projects could not be loaded. Try Refresh.",
  );
});

test("401 signs the user out on screen", async () => {
  stubApi({ [LIST]: () => json({ type: "unauthenticated" }, 401) });
  const { onSignedOut } = renderList();
  await waitFor(() => expect(onSignedOut).toHaveBeenCalledOnce());
});

test("a focus refresh reloads the list without the marker", async () => {
  const fetchMock = stubApi({ [LIST]: () => json({ items: [PROJECT], total: 1, next_cursor: null }) });
  renderList();
  await screen.findByText("P-7");
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, LIST)[1])).toEqual(READ_TOKEN);
  expect(window.localStorage.length + window.sessionStorage.length).toBe(0);
});

// Packet 064, round 2 (KX-09): the table scrolls sideways in its own box on a phone. Round 6
// (PM-165 A): only while the table is wider than the box is the box a named region with a Tab
// stop, so a keyboard user can scroll it. A table that fits leaves the page as on main.
function stubOverflow(scroll: number, client: number) {
  const box = (element: Element) => element.classList.contains("table-scroll");
  Object.defineProperty(HTMLElement.prototype, "scrollWidth", {
    configurable: true,
    get(this: HTMLElement) {
      return box(this) ? scroll : 0;
    },
  });
  Object.defineProperty(HTMLElement.prototype, "clientWidth", {
    configurable: true,
    get(this: HTMLElement) {
      return box(this) ? client : 0;
    },
  });
  return () => {
    delete (HTMLElement.prototype as { scrollWidth?: number }).scrollWidth;
    delete (HTMLElement.prototype as { clientWidth?: number }).clientWidth;
  };
}

test("a project table that fits has no region and no Tab stop", async () => {
  const restore = stubOverflow(600, 600);
  try {
    stubApi({ [LIST]: () => json({ items: [PROJECT], total: 1, next_cursor: null }) });
    renderList();
    await screen.findByText("P-7");
    expect(screen.queryByRole("region", { name: "Projects table" })).toBeNull();
    const box = screen.getByRole("table").parentElement as HTMLElement;
    expect(box.className).toBe("table-scroll");
    expect(box.getAttribute("role")).toBeNull();
    expect(box.getAttribute("aria-label")).toBeNull();
    expect(box.getAttribute("tabindex")).toBeNull();
  } finally {
    restore();
  }
});

test("a project table that overflows sits in a focusable scroll region named Projects table", async () => {
  const restore = stubOverflow(900, 320);
  try {
    stubApi({ [LIST]: () => json({ items: [PROJECT], total: 1, next_cursor: null }) });
    renderList();
    await screen.findByText("P-7");
    const region = await screen.findByRole("region", { name: "Projects table" });
    expect(region.className).toBe("table-scroll");
    expect(region.getAttribute("tabindex")).toBe("0");
    expect(within(region).getByRole("table")).toBeTruthy();
  } finally {
    restore();
  }
});
