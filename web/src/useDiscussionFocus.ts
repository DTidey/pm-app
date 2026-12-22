// Packet 082 (AT-31, DEC-47.7): focus in the Discussion section. Each action names a target by its
// `data-focus` key, and a fallback for a target that is gone:
// - "item": the comment of the key, for example after a hide that removes the Hide button
// - "alert": the message of the section, for example after a refusal that closed the edit
// - "heading": the heading of the section, after Try again loaded the list (round 4).
// The request waits until the target is in the page and enabled, so an answer that arrives after
// React rendered still moves focus to a defined control.
//
// A live change does not move focus (C, DEC-47.7). A purge removes the list at once, so the key of
// a focused control of the list is kept, and focus returns to it after the next load.
import { type RefObject, useCallback, useEffect, useState } from "react";

import { useDiscussionPurges } from "./discussionPurge";

export type FocusFallback = "item" | "alert" | "heading";

interface FocusRequest {
  key: string;
  fallback: FocusFallback;
}

// The element of `key`, or its fallback. Null while the target is disabled, or while the list is
// not shown and the target is not in the page. Round 6: once the list is shown, a missing target
// always resolves, at the latest to the heading, so no request stays pending.
function targetOf(scope: HTMLElement, request: FocusRequest, listShown: boolean): HTMLElement | null {
  const find = (key: string) => scope.querySelector<HTMLElement>(`[data-focus="${key}"]`);
  const exact = find(request.key);
  if (exact !== null) {
    return (exact as HTMLButtonElement | HTMLTextAreaElement).disabled ? null : exact;
  }
  if (!listShown) {
    return null;
  }
  const item = request.key.includes(":") ? find(`${request.key.split(":")[0]}:item`) : null;
  const fallback = request.fallback === "item" ? item : find(request.fallback);
  return fallback ?? item ?? find("heading");
}

// `listShown`: the list answer is in the page (not held, not loading). A fallback waits for it.
export function useDiscussionFocus(
  taskId: string,
  section: RefObject<HTMLElement | null>,
  listShown: unknown,
): (key: string, fallback?: FocusFallback) => void {
  const [request, setRequest] = useState<FocusRequest | null>(null);
  const focus = useCallback((key: string, fallback: FocusFallback = "item") => setRequest({ key, fallback }), []);
  useEffect(() => {
    if (request === null || section.current === null) {
      return;
    }
    const target = targetOf(section.current, request, listShown !== null);
    if (target !== null) {
      target.focus();
      setRequest(null);
    }
  });
  const purges = useDiscussionPurges();
  useEffect(
    () =>
      purges.subscribe((purged) => {
        const active = document.activeElement;
        const key = active instanceof HTMLElement ? active.dataset.focus : undefined;
        if (purged === taskId && key !== undefined && section.current?.contains(active) === true) {
          focus(key);
        }
      }),
    [purges, taskId, section, focus],
  );
  return focus;
}
