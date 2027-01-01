// Packet 024: the data and the requests of the My tasks page (MY-01).
//
// The request rule of the task page (packet 019): a request starts only while the page is open,
// and its answer changes nothing after the page closed. A late 401 still reaches the app shell,
// because it ends the session. Each filter change starts a new load. An answer of an older load,
// and a Load more of an older load, change nothing.
//
// Review round 2: each shown page keeps the filters and the load that produced it. Load more
// sends the cursor with those filters, and only while no replacement load is in flight and the
// filters are still the chosen ones. Its answer applies only to the same shown page.
//
// Final round: the pending state of Load more belongs to the shown page that sent it. A Load more
// of an old filter that answers late neither blocks nor clears the Load more of the new page.
import { useCallback, useContext, useEffect, useLayoutEffect, useRef, useState } from "react";

import { type OnSignedOut, type ApiResult, type Interaction, type SessionHandle, currentSession, inSession } from "./api";
import {
  type MyTaskFilters,
  type MyTaskOptions,
  type MyTaskPage,
  getMyTaskOptions,
  getMyTasks,
  myFilterQuery,
} from "./myTasksApi";
import { MountInteraction } from "./useApiData";

// A shown page with the filters and the load (generation) that produced it.
interface Shown {
  page: MyTaskPage;
  filters: MyTaskFilters;
  load: number;
  // Packet 051 round 2: the session that read the page. Load more stays in it.
  session: SessionHandle | null;
}

export interface MyTasksData {
  result: ApiResult<MyTaskPage> | null;
  options: ApiResult<MyTaskOptions> | null;
  loadingMore: boolean;
  // True while a load that replaces the list is in flight. Load more waits for it.
  reloading: boolean;
  reload: (interaction: Interaction) => Promise<void>;
  loadMore: () => Promise<void>;
}

export function useMyTasks(filters: MyTaskFilters, onSignedOut: OnSignedOut): MyTasksData {
  const mountInteraction = useContext(MountInteraction);
  const [result, setResult] = useState<ApiResult<MyTaskPage> | null>(null);
  const [options, setOptions] = useState<ApiResult<MyTaskOptions> | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [reloading, setReloading] = useState(false);
  const open = useRef(false);
  const loads = useRef(0);
  const inFlight = useRef<number | null>(null);
  // The shown page whose Load more is in flight, or null.
  const moreFor = useRef<Shown | null>(null);
  const shown = useRef<Shown | null>(null);
  const latest = useRef({ filters, onSignedOut });
  useLayoutEffect(() => {
    latest.current = { filters, onSignedOut };
  });

  // A request under the page rule. Null when the page is closed as it starts or as it answers.
  const request = useCallback(async <T,>(call: () => Promise<ApiResult<T>>) => {
    if (!open.current) {
      return null;
    }
    const answer = await call();
    if (answer.kind === "signed-out") {
      latest.current.onSignedOut(answer.reason); // the app shell checks that the 401 belongs to its session
    }
    return open.current ? answer : null;
  }, []);

  const show = (
    next: ApiResult<MyTaskPage>,
    filters: MyTaskFilters,
    load: number,
    session: SessionHandle | null,
  ) => {
    shown.current = next.kind === "ok" ? { page: next.data, filters, load, session } : null;
    setResult(next);
  };

  // A new shown page owns no Load more yet. A pending one of an older page is no longer shown.
  const releaseMore = () => {
    moreFor.current = null;
    setLoadingMore(false);
  };

  // The newest load wins: an older answer that arrives later changes nothing.
  const reload = useCallback(
    async (interaction: Interaction) => {
      const load = ++loads.current;
      inFlight.current = load;
      setReloading(true);
      const current = latest.current.filters;
      const session = currentSession();
      const answer = await request(() => inSession(session, () => getMyTasks(current, null, interaction)));
      if (answer === null || load !== loads.current) {
        return;
      }
      inFlight.current = null;
      setReloading(false);
      releaseMore();
      show(answer, current, load, session);
    },
    [request],
  );

  const loadMore = useCallback(async () => {
    const from = shown.current;
    if (from === null || from.page.next_cursor === null || moreFor.current === from) {
      return;
    }
    // The cursor belongs to the filters of the shown page. A replacement load in flight, or
    // another chosen filter, makes it stale.
    const stale =
      inFlight.current !== null ||
      from.load !== loads.current ||
      myFilterQuery(from.filters) !== myFilterQuery(latest.current.filters);
    if (stale) {
      return;
    }
    const cursor = from.page.next_cursor;
    moreFor.current = from;
    setLoadingMore(true);
    const answer = await request(() => inSession(from.session, () => getMyTasks(from.filters, cursor, "user")));
    // Only the owner of the pending state clears it, and only while its page is shown.
    if (answer === null || moreFor.current !== from || shown.current !== from) {
      return;
    }
    releaseMore();
    if (from.load !== loads.current) {
      return;
    }
    const items = [...from.page.items, ...(answer.kind === "ok" ? answer.data.items : [])];
    const next: ApiResult<MyTaskPage> = answer.kind === "ok" ? { kind: "ok", data: { ...answer.data, items } } : answer;
    show(next, from.filters, from.load, from.session);
  }, [request]);

  // A layout effect, so the page closes in the same commit as the unmount (packet 018 round 3).
  useLayoutEffect(() => {
    open.current = true;
    return () => {
      open.current = false;
      loads.current += 1;
    };
  }, []);

  const first = useRef(true);
  const key = myFilterQuery(filters);
  useEffect(() => {
    const interaction = first.current ? mountInteraction() : "user";
    first.current = false;
    void reload(interaction);
  }, [key, reload, mountInteraction]);

  // Packet 167 (D-06): the options follow the archive switch. The newest switch answer wins.
  const includeArchived = filters.includeArchived === true;
  const optionLoads = useRef(0);
  useEffect(() => {
    const load = ++optionLoads.current;
    void request(() => getMyTaskOptions("background", includeArchived)).then((answer) => {
      if (answer !== null && load === optionLoads.current) {
        setOptions(answer);
      }
    });
  }, [request, includeArchived]);

  return { result, options, loadingMore, reloading, reload, loadMore };
}
