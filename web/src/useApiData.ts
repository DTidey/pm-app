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
  reload: (interaction: Interaction) => Promise<void>;
}

export function useApiData<T>(load: Loader<T>, onSignedOut: () => void): ApiData<T> {
  const [result, setResult] = useState<ApiResult<T> | null>(null);
  const latest = useRef(0);

  const reload = useCallback(
    async (interaction: Interaction) => {
      const request = ++latest.current;
      const next = await load(interaction);
      if (request !== latest.current) {
        return;
      }
      if (next.kind === "signed-out") {
        onSignedOut();
      }
      setResult(next);
    },
    [load, onSignedOut],
  );

  useEffect(() => {
    void reload("user");
    const refresh = () => void reload("background");
    window.addEventListener("focus", refresh);
    return () => {
      latest.current += 1;
      window.removeEventListener("focus", refresh);
    };
  }, [reload]);

  return { result, reload };
}
