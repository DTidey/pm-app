// Packet 019: the data and the requests of the task page (KX-07).
//
// One rule covers every request of the page, like the board queue of packet 017: a request starts
// only while the page is open, and its answer changes nothing after the page closed. A late 401
// still reaches the app shell, because it ends the session. Writes run one at a time. After a
// write, the page reloads the task and the activity from the server. Nothing changes on screen
// before the server answers.
//
// Packet 030 (AC-29 rules 3 and 4): `purge()` removes the task and the activity at once. Reloads in
// flight and write answers that arrive after the purge change nothing. Round 2 (RT-03 exception):
// every answer of this task that says not-found runs the same purge at once (`lose()`).
import { useCallback, useContext, useEffect, useLayoutEffect, useRef, useState } from "react";

import {
  type OnSignedOut,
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
import { useFieldPurges, withoutValueEntries, withoutValues } from "./fieldPurge";
import { MountInteraction } from "./useApiData";

// Packet 030 round 2: a not-found answer of a page request means that the user can no longer
// read the task, so the page purges at once. `purgeOnNotFound` false: the caller decides. The
// project-link write uses it, because its 404 is also the denial of the move (DEC-37.8).
export type Guarded = <T>(
  call: () => Promise<ApiResult<T>>,
  purgeOnNotFound?: boolean,
) => Promise<ApiResult<T> | null>;

export interface TaskPage {
  task: ApiResult<TaskDetail> | null;
  activity: ApiResult<Page<ActivityEntry>> | null;
  // Review round 1: true when the newest reload failed while a task was shown. The page keeps
  // the loaded task, so an open editor keeps its unsaved text.
  reloadFailed: boolean;
  // Packet 076 round 6: the kind of the newest task answer, also when the page keeps an older ok
  // task after a failed or denied reload. Null before the first answer and after a purge.
  latestTask: ApiResult<TaskDetail>["kind"] | null;
  busy: boolean;
  // A request under the page rule. Null when the page is closed as it starts or as it answers.
  request: Guarded;
  // A write under the page rule, one at a time. Null also when another write runs.
  write: Guarded;
  reload: (interaction: Interaction) => Promise<void>;
  loadMoreActivity: () => Promise<void>;
  purge: () => void;
  // Packet 077 round 5: the purge of a not-found answer, for a caller that first checks whether
  // its answer is still current (the project-link preview).
  lose: () => void;
}

// After these answers the server state can differ from the page, so the page reloads.
const RELOAD_AFTER = new Set(["ok", "conflict", "not-found", "forbidden", "invalid-reference"]);

// Round 3: `onPurge` runs in every purge, after the data went. The page uses it to drop the live
// window and to replace its notices (TaskDetail), so every purge path ends the same way.
export function useTaskPage(
  taskId: string,
  onSignedOut: OnSignedOut,
  onPurge: () => void = () => undefined,
): TaskPage {
  const mountInteraction = useContext(MountInteraction);
  const [task, setTask] = useState<ApiResult<TaskDetail> | null>(null);
  const [latestTask, setLatestTask] = useState<ApiResult<TaskDetail>["kind"] | null>(null);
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
  const onPurgeRef = useRef(onPurge);
  useEffect(() => {
    onPurgeRef.current = onPurge;
  }, [onPurge]);
  // Packet 086 (CF-17, AC-29): a value purge clears the values and their activity entries at once.
  // Reloads in flight change nothing, and a write that started before it shows no task.
  const fieldPurges = useFieldPurges();
  useEffect(
    () =>
      fieldPurges.subscribe((purged) => {
        if (purged !== taskId) {
          return;
        }
        loads.current += 1;
        setTask((shown) => (shown?.kind === "ok" ? { kind: "ok", data: withoutValues(shown.data) } : shown));
        setActivity((shown) => (shown?.kind === "ok" ? { kind: "ok", data: withoutValueEntries(shown.data) } : shown));
      }),
    [fieldPurges, taskId],
  );

  // Packet 030 (AC-29 rules 3 and 4): the task and its activity leave memory at once. Every
  // reload in flight and every write answer that arrives later changes nothing.
  const purge = useCallback(() => {
    access.current += 1;
    loads.current += 1;
    setTask(null);
    setLatestTask(null);
    setActivity(null);
    setReloadFailed(false);
    onPurgeRef.current();
  }, []);

  // Round 2 (RT-03 exception, AC-29): the user can no longer read the task. The same purge as
  // `subscription.closed`, then the not-found answer. An open editor closes (TaskDetail).
  const lose = useCallback(() => {
    purge();
    setTask({ kind: "not-found" });
    setLatestTask("not-found");
  }, [purge]);

  const request: Guarded = useCallback(
    async (call, purgeOnNotFound = true) => {
      if (!open.current) {
        return null;
      }
      const result = await call();
      if (result.kind === "signed-out") {
        onSignedOutRef.current(result.reason); // the app shell checks that the 401 belongs to its session
      }
      if (!open.current) {
        return null;
      }
      if (result.kind === "not-found" && purgeOnNotFound) {
        lose();
      }
      return result;
    },
    [lose],
  );

  // The newest load wins: an older answer that arrives later changes nothing.
  const reload = useCallback(
    async (interaction: Interaction) => {
      const load = ++loads.current;
      const session = currentSession();
      // Round 2: a not-found answer of either read of the newest load purges at once. It does
      // not wait for the other read, whose answer then changes nothing.
      const read = <T>(call: () => Promise<ApiResult<T>>) =>
        request(call, false).then((result) => {
          if (result?.kind === "not-found" && load === loads.current) {
            lose();
          }
          return result;
        });
      const [nextTask, nextActivity] = await Promise.all([
        read(() => inSession(session, () => getTask(taskId, interaction))),
        read(() => inSession(session, () => getActivity(taskId, undefined, interaction))),
      ]);
      if (load !== loads.current || nextTask === null || nextActivity === null) {
        return;
      }
      // A failed reload keeps what the page shows. Only an answer that the task is gone (404)
      // or a sign-out replaces it (RT-03 exception: the reader lost the task).
      const keep = (kind: string) => kind !== "ok" && kind !== "not-found" && kind !== "signed-out";
      setTask((shown) => (shown?.kind === "ok" && keep(nextTask.kind) ? shown : nextTask));
      setLatestTask(nextTask.kind);
      setActivity((shown) => (shown?.kind === "ok" && keep(nextActivity.kind) ? shown : nextActivity));
      if (!keep(nextActivity.kind)) {
        activitySession.current = session;
      }
      setReloadFailed(keep(nextTask.kind) || keep(nextActivity.kind));
    },
    [lose, request, taskId],
  );

  const write: Guarded = useCallback(
    async (call, purgeOnNotFound = true) => {
      if (writing.current) {
        return null;
      }
      writing.current = true;
      setBusy(true);
      const generation = access.current;
      const fieldGeneration = fieldPurges.generation(taskId);
      const current = () => open.current && generation === access.current;
      try {
        // Packet 051 round 3: the follow-up read only in the session of the write.
        const session = currentSession();
        const result = await request(call, purgeOnNotFound);
        // Packet 030 (AC-29 rule 4): an answer under the old authority is dropped after a purge.
        if (result === null || !current()) {
          return null;
        }
        // Review round 2 (CON-01, KX-07): a task in the answer (a saved task, or the `current`
        // record of a 409) shows at once, also when the reload below fails. So the conflict
        // message "The current values are shown" is true. Older reloads still in flight drop.
        const shown = result.kind === "ok" ? result.data : result.kind === "conflict" ? result.current : null;
        if (isTaskDetail(shown, taskId) && fieldGeneration === fieldPurges.generation(taskId)) {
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
    [fieldPurges, reload, request, taskId],
  );

  const loadMoreActivity = useCallback(async () => {
    const shown = activity?.kind === "ok" ? activity.data : null;
    if (shown === null || shown.next_cursor === null) {
      return;
    }
    const load = loads.current;
    const session = activitySession.current;
    const next = await request(
      () => inSession(session, () => getActivity(taskId, shown.next_cursor ?? undefined, "user")),
      false,
    );
    if (next === null || load !== loads.current) {
      return;
    }
    if (next.kind === "not-found") {
      lose(); // round 2: the same purge
      return;
    }
    if (next.kind !== "ok") {
      setActivity(next);
      return;
    }
    const items = [...shown.items, ...next.data.items];
    setActivity({ kind: "ok", data: { ...next.data, items } });
  }, [activity, lose, request, taskId]);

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

  return { task, activity, reloadFailed, latestTask, busy, request, write, reload, loadMoreActivity, purge, lose };
}
