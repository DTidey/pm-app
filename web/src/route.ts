// Packet 013: the URL scheme on the History API, without a routing library.
// The page address holds IDs only (DEC-29.5).
import { useCallback, useEffect, useState } from "react";

export type Route =
  | { name: "projects" }
  | { name: "board"; projectId: string }
  | { name: "not-found" };

export const PROJECTS_PATH = "/projects";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const BOARD_PATH = /^\/projects\/([^/]+)\/?$/;

export function parseRoute(pathname: string): Route {
  if (pathname === "/" || pathname === PROJECTS_PATH || pathname === `${PROJECTS_PATH}/`) {
    return { name: "projects" };
  }
  const match = BOARD_PATH.exec(pathname);
  if (match !== null && UUID.test(match[1])) {
    return { name: "board", projectId: match[1].toLowerCase() };
  }
  return { name: "not-found" };
}

export function projectPath(projectId: string): string {
  return `${PROJECTS_PATH}/${projectId}`;
}

export type Navigate = (path: string) => void;

// Packet 017 (KX-11): the board keeps its sort in the query of the current address. The entry
// is replaced, not added, so Back still leaves the board. The path stays the same.
export function replaceQuery(query: string): void {
  const path = window.location.pathname;
  window.history.replaceState(window.history.state, "", query === "" ? path : `${path}?${query}`);
}

// The current route, and a navigate function that adds a history entry. Back and Forward
// fire `popstate`, which updates the route.
export function useRoute(): [Route, Navigate] {
  const [pathname, setPathname] = useState(() => window.location.pathname);

  useEffect(() => {
    const onPopState = () => setPathname(window.location.pathname);
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  const navigate = useCallback((path: string) => {
    window.history.pushState(null, "", path);
    setPathname(window.location.pathname);
  }, []);

  return [parseRoute(pathname), navigate];
}
