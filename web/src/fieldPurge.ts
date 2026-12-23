// Packet 086 (spec 065 section f, CF-17, AC-29, AC-25 rule 23): the purge of the custom field
// values of a task after a project move. A move removes the source project's values and hides
// their history, so the task page clears every value, every value activity entry and every cached
// copy before its refetch. It discards every answer to a request that it sent before the purge.
//
// The trigger is the task topic event of the move (`task.changed {scope}`). The frame names no
// field, so every scope change purges. A `view.refetch` purges too. After a reconnect (a later
// `subscribed`), the page purges in this tab, because a move while the socket was down sends no
// frame. Every tab applies a shared purge over its own channel, next to the discussion channel of
// packet 077 and never `SESSION_CHANNEL`. A message names only the view and the task. A message of
// another shape changes nothing.
import { createContext, useContext } from "react";

import type { ActivityEntry, Page, TaskDetail } from "./taskApi";

export const FIELD_VIEW = "task-fields";
export const FIELD_PURGE_CHANNEL = "pm-purge-fields";
const MAX_ID_LENGTH = 64;
const VALUE_ACTIONS = new Set(["task.custom_values_changed", "task.custom_values_removed"]);

export interface FieldPurge {
  view: typeof FIELD_VIEW;
  task_id: string;
}

type Listener = (taskId: string) => void;

export function isFieldPurge(data: unknown): data is FieldPurge {
  if (typeof data !== "object" || data === null) {
    return false;
  }
  const message = data as { view?: unknown; task_id?: unknown };
  return (
    message.view === FIELD_VIEW &&
    typeof message.task_id === "string" &&
    message.task_id.length > 0 &&
    message.task_id.length <= MAX_ID_LENGTH
  );
}

// The task without its values: each field stays, with a null value, until the refetch. Packet
// 094: the people of a person field go with the value.
export function withoutValues(task: TaskDetail): TaskDetail {
  if (task.custom_fields === undefined) {
    return task;
  }
  const custom_fields = task.custom_fields.map((field) => ({ ...field, value: null, people: null }));
  return { ...task, custom_fields };
}

// The activity page without its value entries. The total counts the entries that stay.
export function withoutValueEntries(page: Page<ActivityEntry>): Page<ActivityEntry> {
  const items = page.items.filter((entry) => !VALUE_ACTIONS.has(entry.action));
  return { ...page, items, total: page.total - (page.items.length - items.length) };
}

export class FieldPurges {
  private readonly listeners = new Set<Listener>();
  private readonly generations = new Map<string, number>();
  private channel: BroadcastChannel | null = null;

  // The purge generation of the values of a task in this tab. It only rises.
  generation(taskId: string): number {
    return this.generations.get(taskId) ?? 0;
  }

  // Purge the values of the task in this tab. `share` (default true): tell the other tabs too.
  purge(taskId: string, share = true): void {
    this.apply(taskId);
    if (share) {
      const message: FieldPurge = { view: FIELD_VIEW, task_id: taskId };
      this.channel?.postMessage(message);
    }
  }

  // Run `listener` on every purge in this tab, also a purge of another tab. The channel is open
  // while at least one listener is registered.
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
    const channel = new BroadcastChannel(FIELD_PURGE_CHANNEL);
    // A received purge is applied here and not posted again, so two tabs do not echo.
    channel.onmessage = (event: MessageEvent) => {
      if (isFieldPurge(event.data)) {
        this.apply(event.data.task_id);
      }
    };
    this.channel = channel;
  }
}

// The value purges of this browser tab.
export const browserFieldPurges = new FieldPurges();

export const FieldPurgeContext = createContext<FieldPurges>(browserFieldPurges);

export function useFieldPurges(): FieldPurges {
  return useContext(FieldPurgeContext);
}
