// Packet 077 (spec 065 section b, AT-105): the load of the project-link preview. Round 6: moved
// from TaskProjectLink.tsx into this hook, with no change of behaviour.
//
// Each answer keeps the task load that asked for it (`load`). The choices reload after every load
// of the task. An older answer changes nothing. `complete` is false while later pages of the
// preview comments load. The one rule of `DiscussionPurges` applies: no load without a confirmed
// subscription, and no answer applies after the confirmation ends. A 404 purges the page only for
// a current answer.
import { useCallback, useEffect, useRef, useState } from "react";

import { useDiscussionPurges } from "./discussionPurge";
import { type ProjectLinkOptions, type TaskDetail, getPreviewComments, getProjectLinkOptions } from "./taskApi";
import type { Guarded } from "./useTaskPage";

export interface PreviewAnswer {
  data: ProjectLinkOptions;
  load: TaskDetail;
  complete: boolean;
}

export interface PreviewLoad {
  answer: PreviewAnswer | null;
  // Drop the shown answer and every answer in flight.
  discard: () => void;
  // Load the preview again.
  reload: () => void;
}

// The steps of one load, shared by its helpers.
interface LoadSteps {
  task: TaskDetail;
  request: Guarded;
  lose: () => void;
  stale: () => boolean;
  show: (answer: PreviewAnswer | null) => void;
  discard: () => void;
  reload: () => void;
}

// Packet 077 round 2: only a cursor string means that more preview comments follow.
export function hasMore(options: ProjectLinkOptions): boolean {
  return typeof options.comments_next_cursor === "string";
}

// One later page of the preview comments, added to `data`. Null ends the load: the page closed, a
// newer load asked again, the task is gone (404), or the page failed. A 409 (a change between
// the pages) loads the preview again. Another failure shows no control.
async function nextPage(steps: LoadSteps, data: ProjectLinkOptions): Promise<ProjectLinkOptions | null> {
  const cursor = String(data.comments_next_cursor);
  const page = await steps.request(() => getPreviewComments(steps.task.id, cursor, "background"), false);
  if (page === null || steps.stale()) {
    return null;
  }
  if (page.kind === "not-found") {
    steps.lose();
    return null;
  }
  if (page.kind !== "ok") {
    steps.discard();
    if (page.kind === "conflict") {
      steps.reload();
    }
    return null;
  }
  return {
    ...data,
    comments: [...data.comments, ...page.data.items],
    comment_total: page.data.total,
    comments_next_cursor: page.data.next_cursor,
  };
}

// The options, then every later page of the preview comments, oldest first.
async function loadPreview(steps: LoadSteps): Promise<void> {
  const result = await steps.request(() => getProjectLinkOptions(steps.task.id, "background"), false);
  if (result === null || steps.stale()) {
    return; // the page closed, or a newer load asked again
  }
  if (result.kind === "not-found") {
    steps.lose();
    return;
  }
  // A denied or failed list shows no control. The server still checks every request.
  if (result.kind !== "ok") {
    steps.show(null);
    return;
  }
  let data: ProjectLinkOptions | null = result.data;
  while (data !== null) {
    steps.show({ data, load: steps.task, complete: !hasMore(data) });
    data = hasMore(data) ? await nextPage(steps, data) : null;
  }
}

export function usePreviewLoad(task: TaskDetail, request: Guarded, lose: () => void): PreviewLoad {
  const purges = useDiscussionPurges();
  const [answer, setAnswer] = useState<PreviewAnswer | null>(null);
  const [refresh, setRefresh] = useState(0);
  const loads = useRef(0);
  const discard = useCallback(() => {
    loads.current += 1;
    setAnswer(null);
  }, []);
  const reload = useCallback(() => setRefresh((value) => value + 1), []);
  // AC-29 rules 3 and 4: a purge of the discussion drops the preview at once. A new load follows
  // only while the task has a confirmed subscription.
  useEffect(
    () =>
      purges.subscribe((purged) => {
        if (purged === task.id) {
          discard();
          if (purges.canShowDiscussion(task.id)) {
            reload();
          }
        }
      }),
    [purges, task.id, discard, reload],
  );
  useEffect(() => {
    const load = ++loads.current;
    const stale = () => load !== loads.current || !purges.canShowDiscussion(task.id);
    if (stale()) {
      setAnswer(null);
      return;
    }
    void loadPreview({ task, request, lose, stale, show: setAnswer, discard, reload });
  }, [request, task, refresh, purges, lose, discard, reload]);
  return { answer, discard, reload };
}
