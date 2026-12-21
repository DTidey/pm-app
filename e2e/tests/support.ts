// Shared steps and expected data of the browser smoke test (packet 015).
import { type Locator, type Page, expect } from "@playwright/test";

export type Username = "admin" | "owner" | "contributor" | "viewer";

export interface SyntheticUser {
  username: Username;
  email: string;
  password: string;
  role: string;
}

function user(username: Username, role: string): SyntheticUser {
  // README "Synthetic users": public, development-only Dex values.
  return {
    username,
    email: `${username}@example.invalid`,
    password: `dev-only-${username}-password`,
    role,
  };
}

export const USERS: Record<Username, SyntheticUser> = {
  admin: user("admin", "Service administrator"),
  owner: user("owner", "Contributor"),
  contributor: user("contributor", "Contributor"),
  viewer: user("viewer", "Portfolio viewer"),
};

// docs/reviews/gate-i2-evidence.md, section 6.2, plus the demo projects of README "Demo slice"
// (packet 012). Section 6.2 predates packet 012: every user also sees Website relaunch, and
// only admin, owner and contributor see Data warehouse. Packet 072: every user also sees the
// Completed demo project Kiosk rollout.
const DEMO_FOR_ALL = ["Website relaunch", "Kiosk rollout"];
const DEMO_FOR_PLATFORM = ["Data warehouse"];

export const EXPECTED: Record<Username, { projects: string[]; teams: string[] }> = {
  admin: {
    projects: [
      "Intranet refresh",
      "Research pipeline",
      "Finance review",
      "Board pack",
      "Private budget",
      ...DEMO_FOR_ALL,
      ...DEMO_FOR_PLATFORM,
    ],
    teams: ["Data", "Legacy", "Platform"],
  },
  owner: {
    projects: [
      "Intranet refresh",
      "Research pipeline",
      "Private budget",
      ...DEMO_FOR_ALL,
      ...DEMO_FOR_PLATFORM,
    ],
    teams: ["Data", "Platform"],
  },
  contributor: {
    projects: ["Intranet refresh", "Research pipeline", ...DEMO_FOR_ALL, ...DEMO_FOR_PLATFORM],
    teams: ["Data", "Platform"],
  },
  viewer: {
    projects: ["Intranet refresh", "Finance review", "Board pack", ...DEMO_FOR_ALL],
    teams: ["Data", "Platform"],
  },
};

export interface Named {
  id: string;
  name: string;
}

export function sortedNames(items: Named[]): string[] {
  return items.map((item) => item.name).sort();
}

// Texts that the application renders only for a signed-in user (web/src/App.tsx and the
// screens). The steps and the N-017 leak check (leaks.ts) use these same constants.
export const SIGNED_IN_PREFIX = "Signed in as";
export const SIGN_OUT = "Sign out";
export const SIGN_OUT_FAILED = "Sign-out failed. Try again.";
export const CREATE_PROJECT = "Create project";
export const CREATE_TASK = "Create task";
export const ALL_PROJECTS = "All projects";
// Packet 024 (MY-01): the user-bar links. My tasks is the landing page of Contributors and
// administrators. Portfolio viewers land on the project list and get no My tasks link.
export const MY_TASKS = "My tasks";
export const PROJECTS = "Projects";
// Packet 037 (FND-01): the user-bar search form of every signed-in role. Viewers see "Search
// projects", Contributors and administrators "Search projects and tasks".
export const SEARCH_PROJECTS = "Search projects";
// Packet 018: the user-bar link that only service administrators see.
export const ADMINISTRATION = "Administration";
// Packet 076 (AC-18): the user-bar link of Contributors and administrators to their team boards.
export const TEAM_BOARDS = "Team boards";

// The user bar as the page renders it: "Signed in as <name> (<role label>)". Dex gives the
// synthetic users their username as the name.
export function signedInText(person: SyntheticUser): string {
  return `${SIGNED_IN_PREFIX} ${person.username} (${person.role})`;
}

// Open the service, select "Sign in" and sign in on the Dex login form.
export async function signIn(page: Page, person: SyntheticUser): Promise<void> {
  await page.goto("/");
  await page.getByRole("link", { name: "Sign in" }).click();
  // Dex: the email field has a placeholder and a label, so its accessible name names "email".
  await page.getByRole("textbox", { name: /email/i }).fill(person.email);
  await page.getByLabel("Password").fill(person.password);
  await page.getByRole("button", { name: "Login" }).click();
  if (isNarrow(page)) {
    await expectSignedInThroughMenu(page, person);
    return;
  }
  await expect(page.getByText(signedInText(person))).toBeVisible();
}

// The one breakpoint of the web client: NARROW_QUERY "(max-width: 60rem)" in
// web/src/useNarrowView.ts. A media query reads rem from the initial font size, 16 px.
const NARROW_MAX_WIDTH = 960;

function isNarrow(page: Page): boolean {
  const width = page.viewportSize()?.width;
  return width !== undefined && width <= NARROW_MAX_WIDTH;
}

// Packet 064: a narrow screen puts the user bar in the collapsed Menu. Open it as a user taps it,
// read the signed-in text, then tap Menu again to close it. The focus stays on the Menu button.
async function expectSignedInThroughMenu(page: Page, person: SyntheticUser): Promise<void> {
  const menu = page.getByRole("button", { name: "Menu", exact: true });
  const text = page.getByText(signedInText(person));
  await expect(menu).toHaveAttribute("aria-expanded", "false");
  await menu.click();
  await expect(menu).toHaveAttribute("aria-expanded", "true");
  await expect(text).toBeVisible();
  await menu.click();
  await expect(menu).toHaveAttribute("aria-expanded", "false");
  await expect(text).toBeHidden();
  await expect(menu).toBeFocused();
}

// Select "Sign out" and land on the signed-out page of the API.
export async function signOut(page: Page): Promise<void> {
  await page.getByRole("button", { name: SIGN_OUT }).click();
  await expect(page).toHaveURL(/\/auth\/signed-out$/);
  await expect(page.getByRole("heading", { name: "Signed out" })).toBeVisible();
  await expect(page.getByText("You are signed out of the service.")).toBeVisible();
}

// Read an API address in the page with the token of GET /api/v1/me, as the web client does.
// Packet 051 (DEC-48): a navigation sends no X-PM-CSRF-Token, so the API answers it with
// 401 session_changed. The in-page read adds no history entry.
export async function openJson<T>(page: Page, path: string): Promise<T> {
  const answer = await page.evaluate(async (target) => {
    const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
    const response = await fetch(target, { cache: "no-store", headers: { "X-PM-CSRF-Token": me.csrf_token } });
    return { status: response.status, body: await response.text() };
  }, path);
  expect(answer.status, path).toBe(200);
  return JSON.parse(answer.body) as T;
}

// Packet 051 (DEC-48): an API address opened by navigation, without the token. The answer.
export async function navigateToApi(page: Page, path: string): Promise<{ status: number; body: unknown }> {
  const response = await page.goto(path);
  expect(response, path).not.toBeNull();
  return { status: response?.status() ?? 0, body: await response?.json() };
}

// A board column: a region named by its heading, for example "To Do (3)".
export function column(page: Page, label: string): Locator {
  return page.getByRole("region", { name: new RegExp(`^${label} \\(\\d+\\)$`) });
}

export function card(region: Locator, title: string): Locator {
  return region.getByRole("listitem").filter({ hasText: title });
}

export function escapeRegExp(text: string): string {
  return text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}
