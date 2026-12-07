// Packet 024: the data and the requests of the My tasks page (MY-01).
//
// The request rule of the task page (packet 019): a request starts only while the page is open,
// and its answer changes nothing after the page closed. A late 401 still reaches the app shell,
// because it ends the session. Each filter change starts a new load. An answer of an older load,
// and a Load more of an older load, change nothing.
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

export interface MyTasksData {
  result: ApiResult<MyTaskPage> | null;
  options: ApiResult<MyTaskOptions> | null;
  loadingMore: boolean;
  reload: (interaction: Interaction) => Promise<void>;
  loadMore: () => Promise<void>;
}

export function useMyTasks(filters: MyTaskFilters, onSignedOut: () => void): MyTasksData {
  const mountInteraction = useContext(MountInteraction);
  const [result, setResult] = useState<ApiResult<MyTaskPage> | null>(null);
  const [options, setOptions] = useState<ApiResult<MyTaskOptions> | null>(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const open = useRef(false);
  const loads = useRef(0);
  const shown = useRef<MyTaskPage | null>(null);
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

  const show = (next: ApiResult<MyTaskPage>) => {
    shown.current = next.kind === "ok" ? next.data : null;
    setResult(next);
  };

  // The newest load wins: an older answer that arrives later changes nothing.
  const reload = useCallback(
    async (interaction: Interaction) => {
      const load = ++loads.current;
      const current = latest.current.filters;
      const answer = await request(() => getMyTasks(current, null, interaction));
      if (answer !== null && load === loads.current) {
        show(answer);
      }
    },
    [request],
  );

  const loadMore = useCallback(async () => {
    const page = shown.current;
    if (page === null || page.next_cursor === null) {
      return;
    }
    const load = loads.current;
    const current = latest.current.filters;
    setLoadingMore(true);
    const answer = await request(() => getMyTasks(current, page.next_cursor, "user"));
    if (open.current) {
      setLoadingMore(false);
    }
    if (answer === null || load !== loads.current) {
      return;
    }
    show(answer.kind === "ok" ? { kind: "ok", data: { ...answer.data, items: [...page.items, ...answer.data.items] } } : answer);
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

  return { result, options, loadingMore, reload, loadMore };
}
