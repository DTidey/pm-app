// Packet 030 (RT-01, RT-03, RT-07, spec 025 sections b and e): the live task page. The page
// subscribes to `task:{task_id}` while it is mounted, through the live client of packet 029. A
// `task.changed` frame opens a 300 ms window (C, DEC-31.4). When it ends, the page reloads the task
// and its activity once. The window starts at the first frame and does not restart. After each
// `subscribed`, the page reloads too: the server sends events only after its subscribe snapshot,
// so nothing is missed (RT-07). Frames carry identifiers only (DEC-29.1).
//
// Packet 077 (spec 065 section b, AC-29), round 4: the discussion of the task follows one rule
// (`DiscussionPurges.canShowDiscussion`). The page shows discussion data only while a `subscribed`
// of this task confirms its subscription on an open socket. A new page starts held.
// - `subscribed` (first, after a reconnect, after a renew): confirm. It purges in every tab first,
//   because a change before the subscribe snapshot sends no frame.
// - every event that ends or doubts the subscription revokes: a close of any code (an error, a
//   refused handshake, 1006, 1011, 4001, 4003, a client close), so also the wait for focus or for
//   a retry after it, every `subscription.closed` and every `error` frame (`not_found`, `limit`
//   and any other code), and the end of the page or a change of its task (unsubscribe).
// - `task.changed {comments}` and `view.refetch`: purge in every tab. The subscription stays.
// - a purge message of another tab: purge here. It never confirms.
// A `task.changed` frame of another change type does not purge: it names no comment change.
//
// Packet 086 (CF-17, AC-29): the custom field values follow `fieldPurge.ts`. A `task.changed
// {scope}` frame (a project move) and a `view.refetch` purge the values in every tab. A later
// `subscribed` (a reconnect) purges them in this tab. Then the page reloads.
import { useCallback, useEffect, useLayoutEffect, useRef } from "react";

import { useDiscussionPurges } from "./discussionPurge";
import { useFieldPurges } from "./fieldPurge";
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
  const fieldPurges = useFieldPurges();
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
    let subscribedBefore = false;
    // The channel to the other tabs stays open while the page is mounted.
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
          purges.purge(taskId);
        }
        if (frame.change === "scope") {
          fieldPurges.purge(taskId);
        }
        timer ??= setTimeout(flush, REFETCH_DEBOUNCE_MS);
      }
    };
    const page = client.subscribe(`task:${taskId}`, {
      frame: onFrame,
      subscribed: () => {
        purges.confirm(taskId);
        if (subscribedBefore) {
          fieldPurges.purge(taskId, false);
        }
        subscribedBefore = true;
        latest.current.reload();
      },
      closed: (kind, code) => {
        clear();
        // AC-27 rules 4 and 19, AC-29: `subscription.closed {access}` and the denial of a
        // subscribe (`error {code: not_found}`, the same answer as for a missing task) purge at
        // once. The reload then gets the normal answer. Round 2: a failed reload keeps nothing.
        purges.revoke(taskId);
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
        purges.purge(taskId);
        fieldPurges.purge(taskId);
        latest.current.reload();
      },
      // Every close drops the window of the old connection. A 4001 also unmounts the page
      // (packet 051 session-end path), so no reload goes out.
      reset: () => {
        clear();
        purges.revoke(taskId);
      },
    });
    subscription.current = page;
    dropWindow.current = clear;
    return () => {
      clear();
      purges.revoke(taskId); // the end of the page or a change of its task
      stopPurges();
      page.close();
      subscription.current = null;
      dropWindow.current = () => undefined;
    };
  }, [client, taskId, purges, fieldPurges]);

  useEffect(() => {
    if (loaded && renewAfterLoad.current) {
      renewAfterLoad.current = false;
      subscription.current?.renew();
    }
  }, [loaded]);

  return useCallback(() => dropWindow.current(), []);
}
