// Packet 018: one administration write at a time. The screen shows the server's answer, then
// reloads its data from the server, also after a failure. Nothing on screen changes before the
// server answers, so the screen never disagrees with the server.
import { useCallback, useRef, useState } from "react";

import type { ApiResult, Interaction } from "./api";
import { failureMessage } from "./adminMessages";
import { reportSession } from "./adminSession";

export { useRefreshOnForbidden } from "./adminSession";

export interface AdminWrite {
  pending: boolean;
  notice: string;
  alert: string;
  // Resolves true when the server accepted the write.
  run: <T>(write: () => Promise<ApiResult<T>>, done: (data: T) => string) => Promise<boolean>;
}

export function useAdminWrite(
  reload: (interaction: Interaction) => Promise<void>,
  onSignedOut: () => void,
  onSessionChanged: () => void,
): AdminWrite {
  const [pending, setPending] = useState(false);
  const pendingRef = useRef(false);
  const [notice, setNotice] = useState("");
  const [alert, setAlert] = useState("");

  const run = useCallback(
    async <T,>(write: () => Promise<ApiResult<T>>, done: (data: T) => string) => {
      if (pendingRef.current) {
        return false;
      }
      pendingRef.current = true;
      setPending(true);
      setNotice("");
      setAlert("");
      const result = await write();
      pendingRef.current = false;
      setPending(false);
      // Round 3: the shared rule for 401 and 403 (adminSession.ts).
      reportSession(result, { onSignedOut, onSessionChanged });
      if (result.kind === "signed-out") {
        return false;
      }
      if (result.kind === "ok") {
        setNotice(done(result.data));
      } else {
        setAlert(failureMessage(result));
      }
      // A reload after a write is a refetch, not a user action (SES-01 item 3).
      void reload("background");
      return result.kind === "ok";
    },
    [reload, onSignedOut, onSessionChanged],
  );

  return { pending, notice, alert, run };
}
