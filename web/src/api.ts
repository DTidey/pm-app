// Packet 007: calls to the API and sign-out (ARCHITECTURE.md 4.1 and 4.3).
//
// SES-01 item 3: only a request that comes directly from a user action carries
// `X-PM-Interaction: user`. Refetches, polling and prefetches never carry it.

export type Interaction = "user" | "background";

export type Role = "portfolio_viewer" | "contributor" | "service_administrator";

export interface Me {
  id: string;
  name: string;
  email: string | null;
  role: Role;
  csrf_token: string;
}

export const ROLE_LABELS: Record<Role, string> = {
  portfolio_viewer: "Portfolio viewer",
  contributor: "Contributor",
  service_administrator: "Service administrator",
};

export const SIGN_IN_PATH = "/auth/login";
export const SIGNED_OUT_PATH = "/auth/signed-out";

interface RequestOptions {
  interaction: Interaction;
  method?: "GET" | "POST";
  csrfToken?: string;
}

export function apiFetch(path: string, options: RequestOptions): Promise<Response> {
  const headers: Record<string, string> = {};
  if (options.interaction === "user") {
    headers["X-PM-Interaction"] = "user";
  }
  if (options.csrfToken !== undefined) {
    headers["X-PM-CSRF-Token"] = options.csrfToken;
  }
  return fetch(path, {
    method: options.method ?? "GET",
    headers,
    credentials: "same-origin",
    cache: "no-store",
  });
}

// The signed-in user, or null without a valid session.
export async function fetchMe(interaction: Interaction): Promise<Me | null> {
  const response = await apiFetch("/api/v1/me", { interaction });
  if (response.status === 401) {
    return null;
  }
  if (!response.ok) {
    throw new Error(`GET /api/v1/me failed with status ${response.status}`);
  }
  return (await response.json()) as Me;
}

// DEC-29.5: remove every piece of application data that the browser holds.
export async function clearBrowserState(): Promise<void> {
  window.localStorage.clear();
  window.sessionStorage.clear();
  if ("caches" in window) {
    const names = await window.caches.keys();
    await Promise.all(names.map((name) => window.caches.delete(name)));
  }
  window.history.replaceState(null, "", "/");
}

export interface SignOutSteps {
  clearMemory: () => void;
  navigate: (url: string) => void;
}

export type SignOutResult = "signed-out" | "failed";

// Sign-out is a user action. The order matters: end the session on the server, clear the
// browser state, and only then render the signed-out page (C, DEC-29.5).
//
// 204 and 401 count as signed out: with 401 the server session is already gone. Any other
// status, or a network error, means the session can still be active. Then nothing is cleared,
// the page does not change, and the caller shows an error.
export async function signOut(csrfToken: string, steps: SignOutSteps): Promise<SignOutResult> {
  let response: Response;
  try {
    response = await apiFetch("/auth/logout", { interaction: "user", method: "POST", csrfToken });
  } catch {
    return "failed";
  }
  if (!response.ok && response.status !== 401) {
    return "failed";
  }
  steps.clearMemory();
  await clearBrowserState();
  steps.navigate(SIGNED_OUT_PATH);
  return "signed-out";
}
