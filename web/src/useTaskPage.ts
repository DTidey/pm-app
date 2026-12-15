// Packet 019: the data and the requests of the task page (KX-07).
//
// One rule covers every request of the page, like the board queue of packet 017: a request starts
// only while the page is open, and its answer changes nothing after the page closed. A late 401
// still reaches the app shell, because it ends the session. Writes run one at a time. After a
// write, the page reloads the task and the activity from the server. Nothing changes on screen
// before the server answers.
//
// Packet 030 (AC-29 rules 3 and 4): `purge()` removes the task and the activity at once. Reloads in
// flight and write answers that arrive after the purge change nothing.
import { useCallback, useContext, useEffect, useLayoutEffect, useRef, useState } from "react";

import {
  type ApiResult,
  type Interaction,
  type SessionHandle,
  currentSession,
  inSession,
  isCurrentSession,
} from "./api";
import {
  type ActivityEntry,
  type Page,
  type TaskDetail,
  getActivity,
  getTask,
  isTaskDetail,
} from "./taskApi";
import { MountInteraction } from "./useApiData";

export type Guarded = <T>(call: () => Promise<ApiResult<T>>) => Promise<ApiResult<T> | null>;

export interface TaskPage {
  task: ApiResult<TaskDetail> | null;
  activity: ApiResult<Page<ActivityEntry>> | null;
  // Review round 1: true when the newest reload failed while a task was shown. The page keeps
  // the loaded task, so an open editor keeps its unsaved text.
  reloadFailed: boolean;
  busy: boolean;
  // A request under the page rule. Null when the page is closed as it starts or as it answers.
  request: Guarded;
  // A write under the page rule, one at a time. Null also when another write runs.
  write: Guarded;
  reload: (interaction: Interaction) => Promise<void>;
  loadMoreActivity: () => Promise<void>;
  purge: () => void;
}

// After these answers the server state can differ from the page, so the page reloads.
const RELOAD_AFTER = new Set(["ok", "conflict", "not-found", "forbidden", "invalid-reference"]);

export function useTaskPage(taskId: string, onSignedOut: () => void): TaskPage {
  const mountInteraction = useContext(MountInteraction);
  const [task, setTask] = useState<ApiResult<TaskDetail> | null>(null);
  const [activity, setActivity] = useState<ApiResult<Page<ActivityEntry>> | null>(null);
  const [reloadFailed, setReloadFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const open = useRef(false);
  const writing = useRef(false);
  const loads = useRef(0);
  // Packet 030: every purge adds 1. A write that started before it reports and loads nothing.
  const access = useRef(0);
  // Packet 051 round 2: the session that read the shown activity. Load more stays in it.
  const activitySession = useRef<SessionHandle | null>(null);
  const onSignedOutRef = useRef(onSignedOut);
  useEffect(() => {
    onSignedOutRef.current = onSignedOut;
  }, [onSignedOut]);

  const request: Guarded = useCallback(async (call) => {
    if (!open.current) {
      return null;
    }
    const result = await call();
    if (result.kind === "signed-out") {
      onSignedOutRef.current(); // the app shell checks that the 401 belongs to its session
    }
    return open.current ? result : null;
  }, []);

  // The newest load wins: an older answer that arrives later changes nothing.
  const reload = useCallback(
    async (interaction: Interaction) => {
      const load = ++loads.current;
      const session = currentSession();
      const [nextTask, nextActivity] = await Promise.all([
        request(() => inSession(session, () => getTask(taskId, interaction))),
        request(() => inSession(session, () => getActivity(taskId, undefined, interaction))),
      ]);
      if (load !== loads.current || nextTask === null || nextActivity === null) {
        return;
      }
      // A failed reload keeps what the page shows. Only an answer that the task is gone (404)
      // or a sign-out replaces it (RT-03 exception: the reader lost the task).
      const keep = (kind: string) => kind !== "ok" && kind !== "not-found" && kind !== "signed-out";
      setTask((shown) => (shown?.kind === "ok" && keep(nextTask.kind) ? shown : nextTask));
      setActivity((shown) => (shown?.kind === "ok" && keep(nextActivity.kind) ? shown : nextActivity));
      if (!keep(nextActivity.kind)) {
        activitySession.current = session;
      }
      setReloadFailed(keep(nextTask.kind) || keep(nextActivity.kind));
    },
    [request, taskId],
  );

  const write: Guarded = useCallback(
    async (call) => {
      if (writing.current) {
        return null;
      }
      writing.current = true;
      setBusy(true);
      const generation = access.current;
      const current = () => open.current && generation === access.current;
      try {
        // Packet 051 round 3: the follow-up read only in the session of the write.
        const session = currentSession();
        const result = await request(call);
        // Packet 030 (AC-29 rule 4): an answer under the old authority is dropped after a purge.
        if (result === null || !current()) {
          return null;
        }
        // Review round 2 (CON-01, KX-07): a task in the answer (a saved task, or the `current`
        // record of a 409) shows at once, also when the reload below fails. So the conflict
        // message "The current values are shown" is true. Older reloads still in flight drop.
        const shown = result.kind === "ok" ? result.data : result.kind === "conflict" ? result.current : null;
        if (isTaskDetail(shown, taskId)) {
          loads.current += 1;
          setTask({ kind: "ok", data: shown });
        }
        if (RELOAD_AFTER.has(result.kind) && isCurrentSession(session)) {
          await reload("background");
        }
        // Review round 2: the page can close during the reload. Then the caller gets null and
        // changes nothing. Packet 030: the same after a purge.
        return current() ? result : null;
      } finally {
        writing.current = false;
        if (open.current) {
          setBusy(false);
        }
      }
    },
    [reload, request, taskId],
  );

  const loadMoreActivity = useCallback(async () => {
    const shown = activity?.kind === "ok" ? activity.data : null;
    if (shown === null || shown.next_cursor === null) {
      return;
    }
    const load = loads.current;
    const session = activitySession.current;
    const next = await request(() =>
      inSession(session, () => getActivity(taskId, shown.next_cursor ?? undefined, "user")),
    );
    if (next === null || load !== loads.current) {
      return;
    }
    if (next.kind !== "ok") {
      setActivity(next);
      return;
    }
    const items = [...shown.items, ...next.data.items];
    setActivity({ kind: "ok", data: { ...next.data, items } });
  }, [activity, request, taskId]);

  // Packet 030 (AC-29 rules 3 and 4): the task and its activity leave memory at once. Every
  // reload in flight and every write answer that arrives later changes nothing.
  const purge = useCallback(() => {
    access.current += 1;
    loads.current += 1;
    setTask(null);
    setActivity(null);
    setReloadFailed(false);
  }, []);

  // A layout effect, so the page closes in the same commit as the unmount (packet 018 round 3).
  useLayoutEffect(() => {
    open.current = true;
    const refresh = () => void reload("background");
    window.addEventListener("focus", refresh);
    return () => {
      open.current = false;
      loads.current += 1;
      window.removeEventListener("focus", refresh);
    };
  }, [reload]);

  useEffect(() => {
    void reload(mountInteraction());
  }, [reload, mountInteraction]);

  return { task, activity, reloadFailed, busy, request, write, reload, loadMoreActivity, purge };
}
