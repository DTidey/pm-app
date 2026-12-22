// Packet 018: one administration write at a time. The screen shows the server's answer, then
// reloads its data from the server, also after a failure. Nothing on screen changes before the
// server answers, so the screen never disagrees with the server.
import { useCallback, useRef, useState } from "react";

import { type OnSignedOut, type ApiResult, type Interaction, currentSession, isCurrentSession } from "./api";
import { failureMessage } from "./adminMessages";

export interface AdminWrite {
  pending: boolean;
  notice: string;
  alert: string;
  // Resolves true when the server accepted the write. `losesAccess` tells, from the accepted
  // answer, whether the write ended the user's own admin access (round 5).
  run: <T>(
    write: () => Promise<ApiResult<T>>,
    done: (data: T) => string,
    losesAccess?: (data: T) => boolean,
  ) => Promise<boolean>;
}

export function useAdminWrite(
  reload: (interaction: Interaction) => Promise<void>,
  onSignedOut: OnSignedOut,
  onAccessLost: () => void,
): AdminWrite {
  const [pending, setPending] = useState(false);
  const pendingRef = useRef(false);
  const [notice, setNotice] = useState("");
  const [alert, setAlert] = useState("");

  const run = useCallback(
    async <T,>(
      write: () => Promise<ApiResult<T>>,
      done: (data: T) => string,
      losesAccess?: (data: T) => boolean,
    ) => {
      if (pendingRef.current) {
        return false;
      }
      pendingRef.current = true;
      setPending(true);
      setNotice("");
      setAlert("");
      const session = currentSession();
      const result = await write();
      pendingRef.current = false;
      setPending(false);
      // Round 5: decide a loss of access first. adminRequest() already reported a 401 or 403 to
      // the rule. After a loss no follow-up request goes out: no reload.
      if (result.kind === "signed-out") {
        onSignedOut(result.reason);
        return false;
      }
      if (result.kind === "forbidden") {
        setAlert(failureMessage(result));
        return false;
      }
      if (result.kind === "ok" && losesAccess?.(result.data)) {
        onAccessLost();
        return true;
      }
      if (result.kind === "ok") {
        setNotice(done(result.data));
      } else {
        setAlert(failureMessage(result));
      }
      // A reload after a write is a refetch, not a user action (SES-01 item 3). Packet 051 round 3:
      // only in the session of the write.
      if (isCurrentSession(session)) {
        void reload("background");
      }
      return result.kind === "ok";
    },
    [reload, onSignedOut, onAccessLost],
  );

  return { pending, notice, alert, run };
}
