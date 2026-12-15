// Packet 030 (RT-01, RT-03, RT-07, spec 025 sections b and e): the live task page. The page
// subscribes to `task:{task_id}` while it is mounted, through the live client of packet 029. A
// `task.changed` frame opens a 300 ms window (C, DEC-31.4). When it ends, the page reloads the task
// and its activity once. The window starts at the first frame and does not restart. After each
// `subscribed`, the page reloads too: the server sends events only after its subscribe snapshot,
// so nothing is missed (RT-07). Frames carry identifiers only (DEC-29.1).
import { useEffect, useLayoutEffect, useRef } from "react";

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
): void {
  const latest = useRef(actions);
  useLayoutEffect(() => {
    latest.current = actions;
  });
  const subscription = useRef<LiveSubscription | null>(null);
  // After `subscription.closed`, the page subscribes again after its next ok load.
  const renewAfterLoad = useRef(false);

  useEffect(() => {
    if (client === null) {
      return undefined;
    }
    let timer: ReturnType<typeof setTimeout> | null = null;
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
        timer ??= setTimeout(flush, REFETCH_DEBOUNCE_MS);
      }
    };
    const page = client.subscribe(`task:${taskId}`, {
      frame: onFrame,
      subscribed: () => latest.current.reload(),
      closed: (kind) => {
        clear();
        if (kind === "access") {
          // AC-27 rule 19, AC-29: purge at once, then the reload gets the normal answer.
          renewAfterLoad.current = true;
          latest.current.purge();
        }
        // An `error` (for example `not_found` or `limit`) is not proof of an access loss. The
        // reload decides: a not-found answer closes the editor (RT-03 exception).
        latest.current.reload();
      },
      // AC-29 rule 2: refetch, and drop what the refetch does not return. The reload drops the
      // older reloads in flight (the newest load wins).
      refetch: () => {
        clear();
        latest.current.reload();
      },
      // Every close drops the window of the old connection. A 4001 also unmounts the page
      // (packet 051 session-end path), so no reload goes out.
      reset: () => clear(),
    });
    subscription.current = page;
    return () => {
      clear();
      page.close();
      subscription.current = null;
    };
  }, [client, taskId]);

  useEffect(() => {
    if (loaded && renewAfterLoad.current) {
      renewAfterLoad.current = false;
      subscription.current?.renew();
    }
  }, [loaded]);
}
