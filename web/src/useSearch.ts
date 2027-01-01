// Packet 037: the data and the requests of the search results page (FND-01).
//
// The request rule of My tasks (packet 024): a request starts only while the page is open, and
// its answer changes nothing after the page closed. A late 401 still reaches the app shell. The
// newest load wins. Load more sends the cursor of the shown page, and its answer applies only
// while that page is still shown. A new search mounts a new page (the App key), so one page has
// one term.
import { useCallback, useContext, useEffect, useLayoutEffect, useRef, useState } from "react";

import { type OnSignedOut, type ApiResult, type Interaction, type SessionHandle, currentSession, inSession } from "./api";
import { type SearchPage, searchRecords } from "./searchApi";
import { MountInteraction } from "./useApiData";

export interface SearchData {
  result: ApiResult<SearchPage> | null;
  loadingMore: boolean;
  reload: (interaction: Interaction) => Promise<void>;
  loadMore: () => Promise<void>;
}

// Packet 167 (FND-01, DEC-62.5): `includeArchived` is the archive switch. A change reads the
// first page again, and a Load more of the old scope changes nothing.
export function useSearch(term: string, onSignedOut: OnSignedOut, includeArchived = false): SearchData {
  const mountInteraction = useContext(MountInteraction);
  const [result, setResult] = useState<ApiResult<SearchPage> | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const open = useRef(false);
  const loads = useRef(0);
  const shown = useRef<SearchPage | null>(null);
  // The shown page whose Load more is in flight, or null.
  const moreFor = useRef<SearchPage | null>(null);
  // Packet 051 round 2: the session that read the shown page. Load more stays in it.
  const shownSession = useRef<SessionHandle | null>(null);
  const latest = useRef(onSignedOut);
  useLayoutEffect(() => {
    latest.current = onSignedOut;
  });

  const request = useCallback(async <T,>(call: () => Promise<ApiResult<T>>) => {
    if (!open.current) {
      return null;
    }
    const answer = await call();
    if (answer.kind === "signed-out") {
      latest.current(answer.reason); // the app shell checks that the 401 belongs to its session
    }
    return open.current ? answer : null;
  }, []);

  const show = (next: ApiResult<SearchPage>, session: SessionHandle | null) => {
    shown.current = next.kind === "ok" ? next.data : null;
    shownSession.current = session;
    moreFor.current = null;
    setLoadingMore(false);
    setResult(next);
  };

  const reload = useCallback(
    async (interaction: Interaction) => {
      const load = ++loads.current;
      // Packet 139: no page of an earlier answer stays held while the reload runs.
      shown.current = null;
      moreFor.current = null;
      shownSession.current = null;
      setResult(null);
      const session = currentSession();
      const answer = await request(() =>
        inSession(session, () => searchRecords(term, null, interaction, includeArchived)),
      );
      if (answer !== null && load === loads.current) {
        show(answer, session);
      }
    },
    [request, term, includeArchived],
  );

  const loadMore = useCallback(async () => {
    const from = shown.current;
    if (from === null || from.next_cursor === null || moreFor.current === from) {
      return;
    }
    const load = loads.current;
    const session = shownSession.current;
    moreFor.current = from;
    setLoadingMore(true);
    const answer = await request(() =>
      inSession(session, () => searchRecords(term, from.next_cursor, "user", includeArchived)),
    );
    if (answer === null || load !== loads.current || shown.current !== from) {
      return;
    }
    show(
      answer.kind === "ok" ? { kind: "ok", data: { ...answer.data, items: [...from.items, ...answer.data.items] } } : answer,
      session,
    );
  }, [request, term, includeArchived]);

  // A layout effect, so the page closes in the same commit as the unmount (packet 018 round 3).
  useLayoutEffect(() => {
    open.current = true;
    return () => {
      open.current = false;
      loads.current += 1;
    };
  }, []);

  useEffect(() => {
    void reload(mountInteraction());
  }, [reload, mountInteraction]);

  return { result, loadingMore, reload, loadMore };
}
