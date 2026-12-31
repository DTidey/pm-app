// Packet 153 (spec 147 section h, RT-01, RT-07, AC-29): the live project page. A view subscribes to
// `project:{project_id}` while it is mounted. The project page and the project board header use it.
// - `project.changed` of this project with a change type that the view names opens a 300 ms window
//   (C, DEC-31.4). When it ends, the view reloads once. The window starts at the first frame and
//   does not restart. The frame names the change type only, never a field, value or count.
//   Packet 160: `reload` gets the change types of the window, so the page reads only those parts.
// - `subscribed`: the view can reload, because the server sends events only after its subscribe
//   snapshot (RT-07).
// - `subscription.closed {access}`, a denied subscribe (`error {code: not_found}`) and
//   `view.refetch` purge the project data in every tab over the `pm-purge` channel
//   (`projectPurge.ts`). The purge of each view drops its data and reads again. After a closure
//   or a denial, the view subscribes again after its next ok answer. `loaded` is the data of the
//   newest ok answer, a new object for each answer, so a reload that keeps the view shown renews
//   too. A view with no project page data (the
//   board header) has no `purge`: it opens no channel and only reloads.
// - every close of the connection drops the window.
import { useEffect, useLayoutEffect, useRef } from "react";

import type { LiveClient, LiveFrame, LiveSubscription } from "./live";
import { useProjectPurges } from "./projectPurge";
import { REFETCH_DEBOUNCE_MS } from "./useLiveBoard";

export function projectTopic(projectId: string): string {
  return `project:${projectId}`;
}

// What the live project page needs of the view.
export interface LiveProjectActions {
  // The `project.changed` change types that make the view reload, for example `detail`.
  changes: ReadonlySet<string>;
  // One background reload. The newest load wins. Packet 160: `changes` holds the change types of
  // the window, empty for a reload after an access loss.
  reload: (changes: ReadonlySet<string>) => void;
  // AC-29: drop the shown project data, then read again. Only a view that holds project page data.
  purge?: () => void;
  // The server confirmed the subscription. The project page reloads here (RT-07).
  subscribed?: () => void;
}

export function useLiveProject(
  client: LiveClient | null,
  projectId: string,
  actions: LiveProjectActions,
  loaded: object | null,
): void {
  const purges = useProjectPurges();
  const latest = useRef(actions);
  useLayoutEffect(() => {
    latest.current = actions;
  });
  const subscription = useRef<LiveSubscription | null>(null);
  // After `subscription.closed` or a denial, the view subscribes again after its next ok load.
  const renewAfterLoad = useRef(false);

  useEffect(() => {
    if (client === null) {
      return undefined;
    }
    let timer: ReturnType<typeof setTimeout> | null = null;
    let pending = new Set<string>();
    const clear = () => {
      if (timer !== null) {
        clearTimeout(timer);
        timer = null;
      }
      pending = new Set();
    };
    const flush = () => {
      const changes = pending;
      timer = null;
      pending = new Set();
      latest.current.reload(changes);
    };
    const onFrame = (frame: LiveFrame) => {
      if (
        frame.type === "project.changed" &&
        frame.project_id === projectId &&
        typeof frame.change === "string" &&
        latest.current.changes.has(frame.change)
      ) {
        pending.add(frame.change);
        timer ??= setTimeout(flush, REFETCH_DEBOUNCE_MS);
      }
    };
    const holdsData = latest.current.purge !== undefined;
    // A purge of this tab or of another tab. Other projects are not this view's data.
    const stopPurges = holdsData
      ? purges.subscribe((purged) => {
          if (purged === projectId) {
            clear();
            latest.current.purge?.();
          }
        })
      : () => undefined;
    const lost = () => {
      clear();
      if (holdsData) {
        purges.purge(projectId);
      } else {
        latest.current.reload(new Set());
      }
    };
    const page = client.subscribe(projectTopic(projectId), {
      frame: onFrame,
      subscribed: () => latest.current.subscribed?.(),
      closed: (kind, code) => {
        clear();
        // AC-27 rules 4 and 19, AC-29: an access closure and a denial (the answer of a missing
        // project) purge in every tab. Another code, for example `limit`, is no access loss.
        if (kind === "access" || code === "not_found") {
          renewAfterLoad.current = true;
          lost();
        }
      },
      // AC-29 rule 2: refetch, and drop what the refetch does not return.
      refetch: lost,
      reset: () => clear(),
    });
    subscription.current = page;
    return () => {
      clear();
      stopPurges();
      page.close();
      subscription.current = null;
    };
  }, [client, projectId, purges]);

  useEffect(() => {
    if (loaded !== null && renewAfterLoad.current) {
      renewAfterLoad.current = false;
      subscription.current?.renew();
    }
  }, [loaded]);
}
