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

export const PURGE_CHANNEL = "pm-purge";
export const DISCUSSION_VIEW = "task-discussion";
const MAX_ID_LENGTH = 64;

export interface DiscussionPurge {
  view: typeof DISCUSSION_VIEW;
  task_id: string;
}

type Listener = (taskId: string) => void;

const listeners = new Set<Listener>();
const generations = new Map<string, number>();
let channel: BroadcastChannel | null = null;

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

function apply(taskId: string): void {
  generations.set(taskId, discussionGeneration(taskId) + 1);
  for (const listener of [...listeners]) {
    listener(taskId);
  }
}

function openChannel(): void {
  if (channel !== null || typeof BroadcastChannel === "undefined") {
    return;
  }
  channel = new BroadcastChannel(PURGE_CHANNEL);
  channel.onmessage = (event: MessageEvent) => {
    if (isDiscussionPurge(event.data)) {
      apply(event.data.task_id);
    }
  };
}

function closeChannel(): void {
  channel?.close();
  channel = null;
}

// The purge generation of the discussion of a task in this tab. It only rises.
export function discussionGeneration(taskId: string): number {
  return generations.get(taskId) ?? 0;
}

// Purge the discussion of the task in this tab, then tell the other tabs.
export function purgeDiscussion(taskId: string): void {
  apply(taskId);
  const message: DiscussionPurge = { view: DISCUSSION_VIEW, task_id: taskId };
  channel?.postMessage(message);
}

// Run `listener` on every purge of a discussion in this tab, also a purge of another tab. The
// channel is open while at least one listener is registered.
export function onDiscussionPurge(listener: Listener): () => void {
  listeners.add(listener);
  openChannel();
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0) {
      closeChannel();
    }
  };
}
