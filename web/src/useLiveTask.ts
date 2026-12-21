// Packet 030 (RT-01, RT-03, RT-07, spec 025 sections b and e): the live task page. The page
// subscribes to `task:{task_id}` while it is mounted, through the live client of packet 029. A
// `task.changed` frame opens a 300 ms window (C, DEC-31.4). When it ends, the page reloads the task
// and its activity once. The window starts at the first frame and does not restart. After each
// `subscribed`, the page reloads too: the server sends events only after its subscribe snapshot,
// so nothing is missed (RT-07). Frames carry identifiers only (DEC-29.1).
//
// Packet 077 (spec 065 section b, AC-29): a `comments` change can hide a comment, so it purges the
// discussion of the task at once (`discussionPurge.ts`), before the reload. So do a
// `view.refetch` (also a folded one) and the first `subscribed` after a reconnect, because the
// frames of the gap are lost. The purge reaches every tab.
import { useCallback, useEffect, useLayoutEffect, useRef } from "react";

import { onDiscussionPurge, purgeDiscussion } from "./discussionPurge";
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
    // Packet 077: a reconnect lost the frames of the gap, so its `subscribed` purges too.
    let reconnected = false;
    // The channel to the other tabs stays open while the page is mounted.
    const stopPurges = onDiscussionPurge(() => undefined);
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
          purgeDiscussion(taskId);
        }
        timer ??= setTimeout(flush, REFETCH_DEBOUNCE_MS);
      }
    };
    const page = client.subscribe(`task:${taskId}`, {
      frame: onFrame,
      subscribed: () => {
        if (reconnected) {
          reconnected = false;
          purgeDiscussion(taskId);
        }
        latest.current.reload();
      },
      closed: (kind, code) => {
        clear();
        // AC-27 rules 4 and 19, AC-29: `subscription.closed {access}` and the denial of a
        // subscribe (`error {code: not_found}`, the same answer as for a missing task) purge at
        // once. The reload then gets the normal answer. Round 2: a failed reload keeps nothing.
        if (kind === "access" || code === "not_found") {
          renewAfterLoad.current = true;
          latest.current.purge();
        }
        // Another code (for example `limit`) is not an access loss. The draft stays.
        latest.current.reload();
      },
      // AC-29 rule 2: refetch, and drop what the refetch does not return. The reload drops the
      // older reloads in flight (the newest load wins).
      refetch: () => {
        clear();
        purgeDiscussion(taskId);
        latest.current.reload();
      },
      // Every close drops the window of the old connection. A 4001 also unmounts the page
      // (packet 051 session-end path), so no reload goes out.
      reset: () => {
        clear();
        reconnected = true;
      },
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
  }, [client, taskId]);

  useEffect(() => {
    if (loaded && renewAfterLoad.current) {
      renewAfterLoad.current = false;
      subscription.current?.renew();
    }
  }, [loaded]);

  return useCallback(() => dropWindow.current(), []);
}
