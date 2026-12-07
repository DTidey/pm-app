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
import { useCallback, useContext, useEffect, useLayoutEffect, useRef, useState } from "react";

import type { ApiResult, Interaction } from "./api";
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

export function useMyTasks(filters: MyTaskFilters, onSignedOut: () => void): MyTasksData {
  const mountInteraction = useContext(MountInteraction);
  const [result, setResult] = useState<ApiResult<MyTaskPage> | null>(null);
  const [options, setOptions] = useState<ApiResult<MyTaskOptions> | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [reloading, setReloading] = useState(false);
  const open = useRef(false);
  const loads = useRef(0);
  const inFlight = useRef<number | null>(null);
  const moreInFlight = useRef(false);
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
      latest.current.onSignedOut(); // the app shell checks that the 401 belongs to its session
    }
    return open.current ? answer : null;
  }, []);

  const show = (next: ApiResult<MyTaskPage>, filters: MyTaskFilters, load: number) => {
    shown.current = next.kind === "ok" ? { page: next.data, filters, load } : null;
    setResult(next);
  };

  // The newest load wins: an older answer that arrives later changes nothing.
  const reload = useCallback(
    async (interaction: Interaction) => {
      const load = ++loads.current;
      inFlight.current = load;
      setReloading(true);
      const current = latest.current.filters;
      const answer = await request(() => getMyTasks(current, null, interaction));
      if (answer === null || load !== loads.current) {
        return;
      }
      inFlight.current = null;
      setReloading(false);
      show(answer, current, load);
    },
    [request],
  );

  const loadMore = useCallback(async () => {
    const from = shown.current;
    if (from === null || from.page.next_cursor === null || moreInFlight.current) {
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
    moreInFlight.current = true;
    setLoadingMore(true);
    const answer = await request(() => getMyTasks(from.filters, cursor, "user"));
    moreInFlight.current = false;
    if (open.current) {
      setLoadingMore(false);
    }
    if (answer === null || shown.current !== from || from.load !== loads.current) {
      return;
    }
    const items = [...from.page.items, ...(answer.kind === "ok" ? answer.data.items : [])];
    show(answer.kind === "ok" ? { kind: "ok", data: { ...answer.data, items } } : answer, from.filters, from.load);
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

  useEffect(() => {
    void request(() => getMyTaskOptions("background")).then((answer) => {
      if (answer !== null) {
        setOptions(answer);
      }
    });
  }, [request]);

  return { result, options, loadingMore, reloading, reload, loadMore };
}
