// Packet 013: the data of one screen, always as the server returned it last.
//
// Opening the screen is a navigation, so the first load is a user action (SES-01 item 3).
// A refresh on window focus is background traffic without the marker. An answer that arrives
// after a newer request started is dropped, so an old answer never replaces a newer one.
import { useCallback, useEffect, useRef, useState } from "react";

import type { ApiResult, Interaction } from "./api";

export type Loader<T> = (interaction: Interaction) => Promise<ApiResult<T>>;

export interface ApiData<T> {
  result: ApiResult<T> | null;
  // Resolves when the newest request has its answer, also when a later request replaced this one.
  reload: (interaction: Interaction) => Promise<void>;
}

export function useApiData<T>(load: Loader<T>, onSignedOut: () => void): ApiData<T> {
  const [result, setResult] = useState<ApiResult<T> | null>(null);
  // The current loader and callback. `reload` stays the same function, so a caller that kept an
  // old `reload` (for example a pending move) still loads with the current scope.
  const loadRef = useRef(load);
  const onSignedOutRef = useRef(onSignedOut);
  const latest = useRef(0);
  // False after unmount: a late caller, for example a move that answers after navigation, then
  // sends no request.
  const mounted = useRef(false);
  const newest = useRef<Promise<void>>(Promise.resolve());

  const reload = useCallback(async (interaction: Interaction) => {
    if (!mounted.current) {
      return;
    }
    const request = ++latest.current;
    const answered = loadRef.current(interaction).then((next) => {
      if (request !== latest.current) {
        return;
      }
      if (next.kind === "signed-out") {
        onSignedOutRef.current();
      }
      setResult(next);
    });
    newest.current = answered;
    let waiting = answered;
    await waiting;
    while (newest.current !== waiting) {
      waiting = newest.current;
      await waiting;
    }
  }, []);

  // Declared first, so it runs before the effect that loads.
  useEffect(() => {
    mounted.current = true;
    const refresh = () => void reload("background");
    window.addEventListener("focus", refresh);
    return () => {
      mounted.current = false;
      latest.current += 1;
      window.removeEventListener("focus", refresh);
    };
  }, [reload]);

  useEffect(() => {
    onSignedOutRef.current = onSignedOut;
  }, [onSignedOut]);

  useEffect(() => {
    loadRef.current = load;
    void reload("user");
  }, [load, reload]);

  return { result, reload };
}
