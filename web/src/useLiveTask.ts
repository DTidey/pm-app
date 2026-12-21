// Packet 030 (RT-01, RT-03, RT-07, spec 025 sections b and e): the live task page. The page
// subscribes to `task:{task_id}` while it is mounted, through the live client of packet 029. A
// `task.changed` frame opens a 300 ms window (C, DEC-31.4). When it ends, the page reloads the task
// and its activity once. The window starts at the first frame and does not restart. After each
// `subscribed`, the page reloads too: the server sends events only after its subscribe snapshot,
// so nothing is missed (RT-07). Frames carry identifiers only (DEC-29.1).
//
// Packet 077 (spec 065 section b, AC-29): the discussion of the task purges at once
// (`discussionPurge.ts`) on every path where the page learns that it may have changed:
// 1. `task.changed {comments}`: a comment add, edit, hide or unhide. Every tab purges.
// 2. `view.refetch`, also a folded one: the frames of the fold are lost. Every tab purges.
// 3. every `subscribed` (round 2): the first one, the one after a reconnect and the one after a
//    renew. A change before the subscribe snapshot sends no frame. This tab purges.
// 4. `subscription.closed {access}` and a denied subscribe: an access loss. This tab purges.
// 5. a purge message of another tab: `DiscussionPurges` applies it to the listeners of this tab.
import { useCallback, useEffect, useLayoutEffect, useRef } from "react";

import { useDiscussionPurges } from "./discussionPurge";
import type { LiveClient, LiveFrame, LiveSubscription } from "./live";
import { REFETCH_DEBOUNCE_MS } from "./useLiveBoard";

// What the live task page needs of the page (useTaskPage and TaskDetail).
export interface LiveTaskActions {
  // One background reload of the task and the activity. The newest load wins.
  reload: () => void;
  // AC-29: the user can no longer read the task. Remove its data and close the editor.
  purge: () => void;
}

export function useLiveTask(
  client: LiveClient | null,
  taskId: string,
  actions: LiveTaskActions,
  loaded: boolean,
): () => void {
  const purges = useDiscussionPurges();
  const latest = useRef(actions);
  useLayoutEffect(() => {
    latest.current = actions;
  });
  const subscription = useRef<LiveSubscription | null>(null);
  // After `subscription.closed`, the page subscribes again after its next ok load.
  const renewAfterLoad = useRef(false);
  // Round 3: drops the waiting window. Every purge of the page calls it (TaskDetail).
  const dropWindow = useRef<() => void>(() => undefined);

  useEffect(() => {
    if (client === null) {
      return undefined;
    }
    let timer: ReturnType<typeof setTimeout> | null = null;
    // The channel to the other tabs stays open while the page is mounted (path 5).
    const stopPurges = purges.subscribe(() => undefined);
    const clear = () => {
      if (timer !== null) {
        clearTimeout(timer);
        timer = null;
      }
    };
    const flush = () => {
      timer = null;
      latest.current.reload();
    };
    const onFrame = (frame: LiveFrame) => {
      if (frame.type === "task.changed" && frame.task_id === taskId) {
        if (frame.change === "comments") {
          purges.purge(taskId); // path 1
        }
        timer ??= setTimeout(flush, REFETCH_DEBOUNCE_MS);
      }
    };
    const page = client.subscribe(`task:${taskId}`, {
      frame: onFrame,
      subscribed: () => {
        purges.purge(taskId, false); // path 3
        latest.current.reload();
      },
      closed: (kind, code) => {
        clear();
        // AC-27 rules 4 and 19, AC-29: `subscription.closed {access}` and the denial of a
        // subscribe (`error {code: not_found}`, the same answer as for a missing task) purge at
        // once. The reload then gets the normal answer. Round 2: a failed reload keeps nothing.
        if (kind === "access" || code === "not_found") {
          renewAfterLoad.current = true;
          purges.purge(taskId, false); // path 4
          latest.current.purge();
        }
        // Another code (for example `limit`) is not an access loss. The draft stays.
        latest.current.reload();
      },
      // AC-29 rule 2: refetch, and drop what the refetch does not return. The reload drops the
      // older reloads in flight (the newest load wins).
      refetch: () => {
        clear();
        purges.purge(taskId); // path 2
        latest.current.reload();
      },
      // Every close drops the window of the old connection. A 4001 also unmounts the page
      // (packet 051 session-end path), so no reload goes out.
      reset: () => clear(),
    });
    subscription.current = page;
    dropWindow.current = clear;
    return () => {
      clear();
      stopPurges();
      page.close();
      subscription.current = null;
      dropWindow.current = () => undefined;
    };
  }, [client, taskId, purges]);

  useEffect(() => {
    if (loaded && renewAfterLoad.current) {
      renewAfterLoad.current = false;
      subscription.current?.renew();
    }
  }, [loaded]);

  return useCallback(() => dropWindow.current(), []);
}
