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
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { type ApiResult, type SessionHandle, currentSession, inSession } from "./api";
import { COMMENT_PAGE, COMMENT_PAGE_MAX, listComments } from "./commentsApi";
import { type DiscussionPurges, useDiscussionPurges } from "./discussionPurge";
import type { Page, TaskComment } from "./taskApi";
import type { Guarded } from "./useTaskPage";

export interface Discussion {
  // Null while held or loading. A failed first load keeps its failure kind.
  comments: ApiResult<Page<TaskComment>> | null;
  loadingMore: boolean;
  // Round 4: true when a refetch failed and the section keeps the list that it showed. Only a list
  // with no purge since its load stays. A purge always drops the list.
  stale: boolean;
  // The ID of the first comment of the added page, or null when no page was added.
  loadMore: () => Promise<string | null>;
  // Load the first pages again (after an own write). Ends when the answer is shown or dropped.
  refresh: () => Promise<void>;
}

function sizeFor(shown: number): number {
  return Math.min(Math.max(shown, COMMENT_PAGE), COMMENT_PAGE_MAX);
}

// The mutable parts of the discussion state. Round 5: one object for the split hooks below. The
// object, its refs and its setters keep their identity, so the callbacks keep theirs.
interface Pager {
  refs: {
    // Every load and every purge adds 1. An answer of an older load changes nothing.
    loads: number;
    // Round 2: every Load more request adds 1. A load or a purge also adds 1, so a stale answer of
    // an earlier request never leaves `loadingMore` set.
    more: number;
    // The number of comments shown before the last purge.
    shown: number;
    // The session of the shown pages.
    session: SessionHandle | null;
    // Round 4: true while an ok list is on screen. A purge, a hold and a replaced list end it.
    listed: boolean;
  };
  setComments: (comments: ApiResult<Page<TaskComment>> | null) => void;
  setStale: (stale: boolean) => void;
  setLoadingMore: (loading: boolean) => void;
}

interface Source {
  taskId: string;
  request: Guarded;
  reloadPage: () => void;
}

// True while an answer of load `load`, sent at purge generation `generation`, can still apply.
function isCurrent(pager: Pager, purges: DiscussionPurges, taskId: string, load: number, generation: number) {
  return load === pager.refs.loads && generation === purges.generation(taskId) && purges.canShowDiscussion(taskId);
}

// The first pages. A new load makes every Load more request in flight stale, so it ends their
// pending state.
function useLoad(pager: Pager, purges: DiscussionPurges, { taskId, request, reloadPage }: Source) {
  return useCallback(async () => {
    const { refs } = pager;
    const mine = ++refs.loads;
    refs.more += 1;
    pager.setLoadingMore(false);
    const generation = purges.generation(taskId);
    if (!purges.canShowDiscussion(taskId)) {
      refs.listed = false;
      pager.setComments(null);
      pager.setStale(false);
      return;
    }
    const start = currentSession();
    const result = await request(
      () => inSession(start, () => listComments(taskId, sizeFor(refs.shown), null, "background")),
      false,
    );
    if (result === null || !isCurrent(pager, purges, taskId, mine, generation)) {
      return;
    }
    if (result.kind === "not-found") {
      reloadPage();
    }
    if (result.kind === "ok") {
      refs.shown = result.data.items.length;
      refs.session = start;
    }
    // Round 4, finding 3: a failed refetch keeps a shown list, as `useTaskPage` keeps the task. A
    // `404` or a sign-out replaces it. After a purge no list is shown, so nothing stays.
    const keep = refs.listed && result.kind !== "ok" && result.kind !== "not-found" && result.kind !== "signed-out";
    refs.listed = keep || result.kind === "ok";
    pager.setStale(keep);
    if (!keep) {
      pager.setComments(result);
    }
  }, [pager, purges, reloadPage, request, taskId]);
}

// The next page. Returns the ID of the first added comment, or null when no page was added.
function useLoadMore(pager: Pager, purges: DiscussionPurges, comments: Discussion["comments"], source: Source) {
  const { taskId, request, reloadPage } = source;
  return useCallback(async (): Promise<string | null> => {
    const { refs } = pager;
    const page = comments?.kind === "ok" ? comments.data : null;
    if (page === null || page.next_cursor === null) {
      return null;
    }
    const mine = refs.loads;
    const requested = ++refs.more;
    const generation = purges.generation(taskId);
    const cursor = page.next_cursor;
    pager.setLoadingMore(true);
    const next = await request(() => inSession(refs.session, () => listComments(taskId, COMMENT_PAGE, cursor, "user")), false);
    if (requested === refs.more) {
      pager.setLoadingMore(false); // round 2: also for a closed page or a stale answer
    }
    if (next === null || !isCurrent(pager, purges, taskId, mine, generation)) {
      return null;
    }
    if (next.kind === "not-found") {
      reloadPage();
    }
    if (next.kind === "not-found" || next.kind === "signed-out") {
      refs.listed = false;
      pager.setComments(next);
      return null;
    }
    if (next.kind !== "ok") {
      pager.setStale(true); // round 4: the shown pages stay, with Try again
      return null;
    }
    const items = [...page.items, ...next.data.items];
    refs.shown = items.length;
    pager.setComments({ kind: "ok", data: { ...next.data, items } });
    return next.data.items[0]?.id ?? null;
  }, [comments, pager, purges, reloadPage, request, taskId]);
}

// AC-29 rules 3 and 4: a purge drops the pages at once. Then a new load, only while confirmed. The
// first load runs at the start of the page, and the end of the page stops every load in flight.
function usePurgeReload(pager: Pager, purges: DiscussionPurges, taskId: string, load: () => Promise<void>) {
  useEffect(
    () =>
      purges.subscribe((purged) => {
        if (purged === taskId) {
          pager.refs.loads += 1;
          pager.refs.listed = false;
          pager.setComments(null);
          pager.setStale(false);
          void load();
        }
      }),
    [pager, purges, taskId, load],
  );
  useEffect(() => {
    void load();
    return () => {
      pager.refs.loads += 1; // the end of the page or a change of its task
    };
  }, [pager, load]);
}

export function useDiscussion(taskId: string, request: Guarded, reloadPage: () => void): Discussion {
  const purges = useDiscussionPurges();
  const [comments, setComments] = useState<ApiResult<Page<TaskComment>> | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [stale, setStale] = useState(false);
  const refs = useRef<Pager["refs"]>({ loads: 0, more: 0, shown: 0, session: null, listed: false });
  const pager = useMemo(() => ({ refs: refs.current, setComments, setStale, setLoadingMore }), []);
  const source = { taskId, request, reloadPage };
  const load = useLoad(pager, purges, source);
  usePurgeReload(pager, purges, taskId, load);
  const loadMore = useLoadMore(pager, purges, comments, source);
  const refresh = useCallback(() => load(), [load]);
  return { comments, stale, loadingMore, loadMore, refresh };
}
