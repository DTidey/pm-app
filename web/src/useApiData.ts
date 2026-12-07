// Packet 013: the data of one screen, always as the server returned it last.
//
// Opening the screen is a navigation, so the first load is a user action (SES-01 item 3).
// A refresh on window focus is background traffic without the marker. An answer that arrives
// after a newer request started is dropped, so an old answer never replaces a newer one.
import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";

import type { ApiResult, Interaction } from "./api";

export type Loader<T> = (interaction: Interaction) => Promise<ApiResult<T>>;

// Round 5 (SES-01 item 3): the interaction that mounted the current screen. A screen that mounts
// after a background session check loads without the marker. Every other mount is a navigation.
export const MountInteraction = createContext<() => Interaction>(() => "user");

export type ReloadKind = ApiResult<unknown>["kind"] | "unmounted";

export interface ApiData<T> {
  result: ApiResult<T> | null;
  // Resolves when the newest request has its answer, whether or not this call's own request
  // ever answers. An unmount also resolves it. Packet 017 review round 1: it resolves with the
  // kind of that newest answer, or "unmounted", so a caller only claims a reload that worked.
  reload: (interaction: Interaction) => Promise<ReloadKind>;
}

export function useApiData<T>(load: Loader<T>, onSignedOut: () => void): ApiData<T> {
  const [result, setResult] = useState<ApiResult<T> | null>(null);
  const mountInteraction = useContext(MountInteraction);
  // The first loader and the interaction of the mount. A later loader (for example another Done
  // scope) comes from a user action.
  const firstLoad = useRef<{ load: Loader<T>; interaction: Interaction } | null>(null);
  // The current loader and callback. `reload` stays the same function, so a caller that kept an
  // old `reload` (for example a pending move) still loads with the current scope.
  const loadRef = useRef(load);
  const onSignedOutRef = useRef(onSignedOut);
  const latest = useRef(0);
  // False after unmount: a late caller, for example a move that answers after navigation, then
  // sends no request.
  const mounted = useRef(false);
  // Every caller that waits for the newest answer. The newest answer releases all of them, so a
  // stalled older request cannot hold a caller.
  const waiting = useRef<((kind: ReloadKind) => void)[]>([]);

  const release = useCallback((kind: ReloadKind) => {
    const callers = waiting.current;
    waiting.current = [];
    callers.forEach((resolve) => resolve(kind));
  }, []);

  const reload = useCallback(
    (interaction: Interaction) => {
      if (!mounted.current) {
        return Promise.resolve<ReloadKind>("unmounted");
      }
      const request = ++latest.current;
      const settled = new Promise<ReloadKind>((resolve) => waiting.current.push(resolve));
      void loadRef.current(interaction).then((next) => {
        if (request !== latest.current || !mounted.current) {
          return;
        }
        if (next.kind === "signed-out") {
          onSignedOutRef.current();
        }
        setResult(next);
        release(next.kind);
      });
      return settled;
    },
    [release],
  );

  // Declared first, so it runs before the effect that loads.
  useEffect(() => {
    mounted.current = true;
    const refresh = () => void reload("background");
    window.addEventListener("focus", refresh);
    return () => {
      mounted.current = false;
      latest.current += 1;
      window.removeEventListener("focus", refresh);
      release("unmounted");
    };
  }, [reload, release]);

  useEffect(() => {
    onSignedOutRef.current = onSignedOut;
  }, [onSignedOut]);

  useEffect(() => {
    loadRef.current = load;
    firstLoad.current ??= { load, interaction: mountInteraction() };
    void reload(load === firstLoad.current.load ? firstLoad.current.interaction : "user");
  }, [load, reload, mountInteraction]);

  return { result, reload };
}
