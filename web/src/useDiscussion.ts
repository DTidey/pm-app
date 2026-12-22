// Packet 082 (spec 065 section b, AC-29 rules 3 to 5, AT-29): the comment pages of the Discussion
// section of the task page, oldest first (DEC-52.4).
//
// The one rule of packet 077 (`DiscussionPurges.canShowDiscussion`) applies: the section loads and
// shows comments only while a `subscribed` of the task confirms its subscription. Every purge of
// the discussion (a `comments` change, a `view.refetch`, a purge message of another tab, a close of
// the connection, a new `subscribed`) drops the loaded pages at once and raises the load counter.
// An answer to a request from before the purge, or from another session, changes nothing. A new
// load follows only while the subscription is confirmed. It asks for as many comments as the
// section showed (at most 200), so a refetch keeps the loaded part of a long discussion.
//
// A 404 of a comment read does not purge the page. The comment routes also answer 404 in deploy
// step 1 (packet 077). The page reloads the task instead, and the task read decides.
import { useCallback, useEffect, useRef, useState } from "react";

import { type ApiResult, type SessionHandle, currentSession, inSession } from "./api";
import { COMMENT_PAGE, COMMENT_PAGE_MAX, listComments } from "./commentsApi";
import { useDiscussionPurges } from "./discussionPurge";
import type { Page, TaskComment } from "./taskApi";
import type { Guarded } from "./useTaskPage";

export interface Discussion {
  // Null while held or loading. A failed first load keeps its failure kind.
  comments: ApiResult<Page<TaskComment>> | null;
  loadingMore: boolean;
  // The ID of the first comment of the added page, or null when no page was added.
  loadMore: () => Promise<string | null>;
  // Load the first pages again (after an own write). Ends when the answer is shown or dropped.
  refresh: () => Promise<void>;
}

function sizeFor(shown: number): number {
  return Math.min(Math.max(shown, COMMENT_PAGE), COMMENT_PAGE_MAX);
}

export function useDiscussion(taskId: string, request: Guarded, reloadPage: () => void): Discussion {
  const purges = useDiscussionPurges();
  const [comments, setComments] = useState<ApiResult<Page<TaskComment>> | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const loads = useRef(0);
  // Round 2: every Show more request adds 1. A load or a purge also adds 1, so a stale answer of
  // an earlier request never leaves `loadingMore` set.
  const more = useRef(0);
  // The number of comments shown before the last purge, and the session of the shown pages.
  const shown = useRef(0);
  const session = useRef<SessionHandle | null>(null);

  // True while an answer of load `load`, sent at purge generation `generation`, can still apply.
  const current = useCallback(
    (load: number, generation: number) =>
      load === loads.current && generation === purges.generation(taskId) && purges.canShowDiscussion(taskId),
    [purges, taskId],
  );

  // A new load makes every Show more request in flight stale, so it ends their pending state.
  const endMore = useCallback(() => {
    more.current += 1;
    setLoadingMore(false);
  }, []);

  const load = useCallback(async () => {
    const mine = ++loads.current;
    endMore();
    const generation = purges.generation(taskId);
    if (!purges.canShowDiscussion(taskId)) {
      setComments(null);
      return;
    }
    const start = currentSession();
    const result = await request(
      () => inSession(start, () => listComments(taskId, sizeFor(shown.current), null, "background")),
      false,
    );
    if (result === null || !current(mine, generation)) {
      return;
    }
    if (result.kind === "not-found") {
      reloadPage();
    }
    if (result.kind === "ok") {
      shown.current = result.data.items.length;
      session.current = start;
    }
    setComments(result);
  }, [current, endMore, purges, reloadPage, request, taskId]);

  // AC-29 rules 3 and 4: a purge drops the pages at once. Then a new load, only while confirmed.
  useEffect(
    () =>
      purges.subscribe((purged) => {
        if (purged === taskId) {
          loads.current += 1;
          setComments(null);
          void load();
        }
      }),
    [purges, taskId, load],
  );

  useEffect(() => {
    void load();
    return () => {
      loads.current += 1; // the end of the page or a change of its task
    };
  }, [load]);

  const loadMore = useCallback(async (): Promise<string | null> => {
    const page = comments?.kind === "ok" ? comments.data : null;
    if (page === null || page.next_cursor === null) {
      return null;
    }
    const mine = loads.current;
    const requested = ++more.current;
    const generation = purges.generation(taskId);
    const cursor = page.next_cursor;
    setLoadingMore(true);
    const next = await request(
      () => inSession(session.current, () => listComments(taskId, COMMENT_PAGE, cursor, "user")),
      false,
    );
    if (requested === more.current) {
      setLoadingMore(false); // round 2: also for a closed page or a stale answer
    }
    if (next === null || !current(mine, generation)) {
      return null;
    }
    if (next.kind === "not-found") {
      reloadPage();
    }
    if (next.kind !== "ok") {
      setComments(next);
      return null;
    }
    const items = [...page.items, ...next.data.items];
    shown.current = items.length;
    setComments({ kind: "ok", data: { ...next.data, items } });
    return next.data.items[0]?.id ?? null;
  }, [comments, current, purges, reloadPage, request, taskId]);

  const refresh = useCallback(() => load(), [load]);

  return { comments, loadingMore, loadMore, refresh };
}
