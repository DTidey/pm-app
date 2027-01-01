// Packet 160 (PUB-02, AC-20, AC-29): one list of written updates, newest first, 50 to a page, with
// Load more. The ordinary list goes to every reader. The `includeWithdrawn` list is the
// administrator list. Packet 162 moved the list rules to `usePagedList.ts`, shared with the
// risks/issues register. The rules and the messages of this list do not change.
import { useCallback } from "react";

import type { Interaction, OnSignedOut } from "./api";
import { type UpdateView, listUpdates } from "./updatesApi";
import { type ListSignal, type PagedList, type ShownPage, usePagedList } from "./usePagedList";

export type UpdateSignal = ListSignal;
export type ShownUpdates = ShownPage<UpdateView>;
export type UpdateList = PagedList<UpdateView>;

interface ListOptions {
  projectId: string;
  includeWithdrawn: boolean;
  // False: the list neither reads nor shows anything (a closed administrator list).
  active: boolean;
  signal: UpdateSignal;
  refreshes: number;
  onSignedOut: OnSignedOut;
}

export function useUpdateList(options: ListOptions): UpdateList {
  const { projectId, includeWithdrawn } = options;
  const load = useCallback(
    (cursor: string | null, interaction: Interaction) => listUpdates(projectId, cursor, includeWithdrawn, interaction),
    [projectId, includeWithdrawn],
  );
  return usePagedList({ ...options, load, noun: "updates" });
}
