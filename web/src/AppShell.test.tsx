// Packet 064 (AC5, AC6, AC7): the top bar of the application shell. The logo mark and wordmark,
// the heading text, and the narrow navigation menu (a Base UI Collapsible, the disclosure
// pattern). jsdom applies no stylesheet, so tests/test_design_tokens.py checks the CSS rules.
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { afterEach, expect, test, vi } from "vitest";

import { TopBar } from "./AppShell";
import { PRODUCT_NAME, WORDMARK } from "./brand";
import { Link } from "./Link";
import { MY_TASKS_PATH, PROJECTS_PATH } from "./route";
import { pressEnter, stubViewport } from "./testSupport";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

function renderBar(visit = 0, navigate = vi.fn()) {
  return render(
    <main>
      <TopBar navigate={navigate} visit={visit}>
        <nav aria-label="Main">
          <a href={PROJECTS_PATH}>Projects</a>
        </nav>
        <label>
          Search projects <input type="search" />
        </label>
      </TopBar>
    </main>,
  );
}

function menuButton(): HTMLElement {
  return screen.getByRole("button", { name: "Menu" });
}

// AC5: the heading keeps the product name as its text. The visible wordmark is decorative.
test("the heading names the product and the wordmark links to the project list", () => {
  stubViewport(false);
  renderBar();
  const heading = screen.getByRole("heading", { level: 1 });
  expect(heading.textContent).toBe(PRODUCT_NAME);
  const link = screen.getByRole("link", { name: PRODUCT_NAME });
  expect(link.getAttribute("href")).toBe(PROJECTS_PATH);
  expect(heading.querySelector("svg")?.getAttribute("aria-hidden")).toBe("true");
  const word = heading.querySelector("[data-before]");
  expect(word?.getAttribute("aria-hidden")).toBe("true");
  expect(word?.getAttribute("data-before")).toBe(WORDMARK.before);
  expect(word?.getAttribute("data-after")).toBe(WORDMARK.after);
});

// AC5 adversarial: signed out, the wordmark is no link and the bar holds no user bar.
test("signed out, the top bar shows the mark and the name only", () => {
  stubViewport(false);
  render(<TopBar navigate={null} visit={0} />);
  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe(PRODUCT_NAME);
  expect(screen.queryByRole("link")).toBeNull();
  expect(screen.queryByRole("button")).toBeNull();
  expect(document.querySelector(".user-bar")).toBeNull();
});

// AC6: a wide viewport has no Menu button. The navigation always shows.
test("a wide viewport shows the navigation and no Menu button", () => {
  stubViewport(false);
  renderBar();
  expect(screen.queryByRole("button", { name: "Menu" })).toBeNull();
  expect(screen.getByRole("navigation", { name: "Main" }).closest("[hidden]")).toBeNull();
});

// AC6: the Menu button opens and closes the navigation, with aria-expanded and aria-controls.
test("on a narrow viewport the Menu button opens and closes the navigation", () => {
  stubViewport(true);
  renderBar();
  const button = menuButton();
  expect(button.getAttribute("aria-expanded")).toBe("false");
  expect(screen.queryByRole("navigation", { name: "Main" })).toBeNull();
  fireEvent.click(button);
  expect(button.getAttribute("aria-expanded")).toBe("true");
  const nav = screen.getByRole("navigation", { name: "Main" });
  expect(button.getAttribute("aria-controls")).toBe(nav.closest("#app-menu")?.id);
  fireEvent.click(button);
  expect(button.getAttribute("aria-expanded")).toBe("false");
  expect(screen.queryByRole("navigation", { name: "Main" })).toBeNull();
});

// AC6: Escape closes the open menu and returns focus to the Menu button.
test("Escape in the open menu closes it and focuses the Menu button", () => {
  stubViewport(true);
  renderBar();
  fireEvent.click(menuButton());
  const search = screen.getByRole("searchbox", { name: "Search projects" });
  search.focus();
  fireEvent.keyDown(search, { key: "Escape" });
  expect(menuButton().getAttribute("aria-expanded")).toBe("false");
  expect(document.activeElement).toBe(menuButton());
});

// AC6 adversarial: right after the Menu button opens the menu, the focus is still on the button.
// Escape there closes the menu too.
test("Escape on the Menu button closes the open menu", () => {
  stubViewport(true);
  renderBar();
  const button = menuButton();
  button.focus();
  fireEvent.click(button);
  expect(button.getAttribute("aria-expanded")).toBe("true");
  fireEvent.keyDown(button, { key: "Escape" });
  expect(button.getAttribute("aria-expanded")).toBe("false");
  expect(document.activeElement).toBe(button);
  expect(screen.queryByRole("navigation", { name: "Main" })).toBeNull();
});

// AC6: a navigation closes the menu.
test("a navigation closes the narrow menu", () => {
  stubViewport(true);
  const { rerender } = renderBar(0);
  fireEvent.click(menuButton());
  expect(menuButton().getAttribute("aria-expanded")).toBe("true");
  rerender(
    <main>
      <TopBar navigate={vi.fn()} visit={1}>
        <nav aria-label="Main">
          <a href={PROJECTS_PATH}>Projects</a>
        </nav>
      </TopBar>
    </main>,
  );
  expect(menuButton().getAttribute("aria-expanded")).toBe("false");
});

// AC6 adversarial: the closed menu keeps its content mounted, so a draft search term stays.
test("closing the narrow menu keeps the draft search term", () => {
  stubViewport(true);
  renderBar();
  fireEvent.click(menuButton());
  const search = screen.getByRole("searchbox", { name: "Search projects" }) as HTMLInputElement;
  fireEvent.change(search, { target: { value: "draft" } });
  fireEvent.click(menuButton());
  expect(search.isConnected).toBe(true);
  expect(search.closest("[hidden]")).not.toBeNull();
  fireEvent.click(menuButton());
  expect(screen.getByRole<HTMLInputElement>("searchbox", { name: "Search projects" }).value).toBe("draft");
});

// AC6 adversarial: a resize from narrow to wide shows the navigation and removes the Menu button.
test("a resize to wide shows the navigation without the Menu button", () => {
  const viewport = stubViewport(true);
  renderBar();
  expect(screen.queryByRole("navigation", { name: "Main" })).toBeNull();
  viewport.resize(false);
  expect(screen.queryByRole("button", { name: "Menu" })).toBeNull();
  expect(screen.getByRole("navigation", { name: "Main" })).toBeTruthy();
});

// AC5: the resumed tab hides the user bar until /me answers, and shows no Menu button.
test("a hidden user bar shows no Menu button and no navigation", () => {
  stubViewport(true);
  render(
    <TopBar navigate={vi.fn()} visit={0} hidden>
      <nav aria-label="Main">x</nav>
    </TopBar>,
  );
  expect(screen.queryByRole("button", { name: "Menu" })).toBeNull();
  act(() => undefined);
  expect(screen.queryByRole("navigation", { name: "Main" })).toBeNull();
  // Round 2 (DEC-29.5): the wordmark is no link until /me answers.
  expect(screen.queryByRole("link")).toBeNull();
  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe(PRODUCT_NAME);
});

// Round 2: a top bar whose real links count a visit, as App does on each navigation.
function NavigatingBar() {
  const [visit, setVisit] = useState(0);
  const navigate = () => setVisit((count) => count + 1);
  return (
    <main>
      <TopBar navigate={navigate} visit={visit}>
        <nav aria-label="Main">
          <Link to={MY_TASKS_PATH} navigate={navigate}>
            My tasks
          </Link>
          <Link to={PROJECTS_PATH} navigate={navigate}>
            Projects
          </Link>
        </nav>
      </TopBar>
      <p>Page {visit}</p>
      {/* Round 3: a screen link that unmounts with its screen, as a task link on the board. */}
      {visit === 0 && (
        <Link to="/tasks/1" navigate={navigate}>
          Open task
        </Link>
      )}
      <button type="button" onClick={navigate}>
        Go
      </button>
    </main>
  );
}

// AC6, round 2: Enter on a link in the open narrow menu navigates and closes the menu. The
// focused link is hidden then, so the focus moves to the Menu button, never to the page body.
test("a keyboard navigation from the open narrow menu moves the focus to the Menu button", () => {
  stubViewport(true);
  render(<NavigatingBar />);
  fireEvent.click(menuButton());
  const projects = screen.getByRole("link", { name: "Projects" });
  pressEnter(projects);
  expect(screen.getByText("Page 1")).toBeTruthy();
  expect(menuButton().getAttribute("aria-expanded")).toBe("false");
  expect(projects.closest("[hidden]")).not.toBeNull();
  expect(document.activeElement).toBe(menuButton());
});

// AC6, round 2: on a wide screen a navigation leaves the focus where it was, as on main.
test("a keyboard navigation on a wide screen keeps the focus on the link", () => {
  stubViewport(false);
  render(<NavigatingBar />);
  const projects = screen.getByRole("link", { name: "Projects" });
  pressEnter(projects);
  expect(screen.getByText("Page 1")).toBeTruthy();
  expect(document.activeElement).toBe(projects);
});

// AC6, round 2 adversarial: a navigation that starts on the page, with the narrow menu closed,
// leaves the focus where the page put it.
test("a navigation from the page with the narrow menu closed keeps the focus", () => {
  stubViewport(true);
  render(<NavigatingBar />);
  const go = screen.getByRole("button", { name: "Go" });
  pressEnter(go);
  expect(screen.getByText("Page 1")).toBeTruthy();
  expect(document.activeElement).toBe(go);
});

// AC6, round 3: with the narrow menu open, Enter on a page link navigates and unmounts the old
// screen. The focus started outside the menu, so it does not go to the Menu button.
test("a navigation from a page link with the narrow menu open does not focus the Menu button", () => {
  stubViewport(true);
  render(<NavigatingBar />);
  fireEvent.click(menuButton());
  expect(menuButton().getAttribute("aria-expanded")).toBe("true");
  pressEnter(screen.getByRole("link", { name: "Open task" }));
  expect(screen.getByText("Page 1")).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Open task" })).toBeNull();
  expect(menuButton().getAttribute("aria-expanded")).toBe("false");
  expect(document.activeElement).not.toBe(menuButton());
});
