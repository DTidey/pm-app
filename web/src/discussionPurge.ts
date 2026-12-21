// Packet 077 (spec 065 sections b and f, AC-29 rules 3 to 5): the purge of the discussion of a
// task. A hide is a partial access loss for every ordinary reader, so a `comments` change drops
// the cached comment pages and the cached link preview of the task, and raises the purge
// generation of the task. A view discards every answer to a request that it sent before.
//
// Every tab applies the same purge. The tabs share it over their own BroadcastChannel, not over
// SESSION_CHANNEL: `openSessionSignal()` treats every message there as a session check. A purge
// message names only the view and the task. It never ends a session and never reads /me. A
// message of another shape changes nothing. Without BroadcastChannel, each tab still purges on
// its own live frames.
//
// Round 2: one `DiscussionPurges` for each tab (the app uses `browserPurges`), so a test can mount
// two tabs with separate state on one channel.
import { createContext, useContext } from "react";

export const PURGE_CHANNEL = "pm-purge";
export const DISCUSSION_VIEW = "task-discussion";
const MAX_ID_LENGTH = 64;

export interface DiscussionPurge {
  view: typeof DISCUSSION_VIEW;
  task_id: string;
}

type Listener = (taskId: string) => void;

export function isDiscussionPurge(data: unknown): data is DiscussionPurge {
  if (typeof data !== "object" || data === null) {
    return false;
  }
  const message = data as { view?: unknown; task_id?: unknown };
  return (
    message.view === DISCUSSION_VIEW &&
    typeof message.task_id === "string" &&
    message.task_id.length > 0 &&
    message.task_id.length <= MAX_ID_LENGTH
  );
}

export class DiscussionPurges {
  private readonly listeners = new Set<Listener>();
  private readonly generations = new Map<string, number>();
  private channel: BroadcastChannel | null = null;

  // The purge generation of the discussion of a task in this tab. It only rises.
  generation(taskId: string): number {
    return this.generations.get(taskId) ?? 0;
  }

  // Purge the discussion of the task in this tab. `share`: tell the other tabs too. A purge that
  // only this tab needs (its own subscription confirmed again) does not go out.
  purge(taskId: string, share = true): void {
    this.apply(taskId);
    if (share) {
      const message: DiscussionPurge = { view: DISCUSSION_VIEW, task_id: taskId };
      this.channel?.postMessage(message);
    }
  }

  // Run `listener` on every purge of a discussion in this tab, also a purge of another tab. The
  // channel is open while at least one listener is registered.
  subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    this.open();
    return () => {
      this.listeners.delete(listener);
      if (this.listeners.size === 0) {
        this.channel?.close();
        this.channel = null;
      }
    };
  }

  private apply(taskId: string): void {
    this.generations.set(taskId, this.generation(taskId) + 1);
    for (const listener of [...this.listeners]) {
      listener(taskId);
    }
  }

  private open(): void {
    if (this.channel !== null || typeof BroadcastChannel === "undefined") {
      return;
    }
    const channel = new BroadcastChannel(PURGE_CHANNEL);
    // A received purge is applied here and not posted again, so two tabs do not echo.
    channel.onmessage = (event: MessageEvent) => {
      if (isDiscussionPurge(event.data)) {
        this.apply(event.data.task_id);
      }
    };
    this.channel = channel;
  }
}

// The purges of this browser tab.
export const browserPurges = new DiscussionPurges();

export const DiscussionPurgeContext = createContext<DiscussionPurges>(browserPurges);

export function useDiscussionPurges(): DiscussionPurges {
  return useContext(DiscussionPurgeContext);
}
