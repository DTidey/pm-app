// Packet 153 (spec 147 section h, AC-29): the purge of the project page data of a project. A
// `subscription.closed {access}`, a denied subscribe and a `view.refetch` of the `project:` topic
// drop the shown project and its counts, then the view reads again. The view discards every answer
// to a request that it sent before the purge (useApiData: the newest load wins).
//
// Every tab applies the same purge over the existing `pm-purge` channel of `discussionPurge.ts`. A
// project message names only the view and the project. The discussion purges ignore it, and the
// project purges ignore a discussion message. It never ends a session and never reads /me.
import { createContext, useContext } from "react";

import { PURGE_CHANNEL } from "./discussionPurge";
import { sessionFrozen } from "./sessionFreeze";

export const PROJECT_VIEW = "project-page";
const MAX_ID_LENGTH = 64;

export interface ProjectPurge {
  view: typeof PROJECT_VIEW;
  project_id: string;
}

type Listener = (projectId: string) => void;

export function isProjectPurge(data: unknown): data is ProjectPurge {
  if (typeof data !== "object" || data === null) {
    return false;
  }
  const message = data as { view?: unknown; project_id?: unknown };
  return (
    message.view === PROJECT_VIEW &&
    typeof message.project_id === "string" &&
    message.project_id.length > 0 &&
    message.project_id.length <= MAX_ID_LENGTH
  );
}

export class ProjectPurges {
  private readonly listeners = new Set<Listener>();
  private channel: BroadcastChannel | null = null;

  // Purge the project page data of the project in this tab. `share` (default true): tell the
  // other tabs too.
  purge(projectId: string, share = true): void {
    this.apply(projectId);
    if (share) {
      const message: ProjectPurge = { view: PROJECT_VIEW, project_id: projectId };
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

  private apply(projectId: string): void {
    // As the discussion purge (packet 085, AC-29 rule 7): during a session freeze the App
    // replaces every view after its own purge, so no view is told.
    if (sessionFrozen()) {
      return;
    }
    for (const listener of [...this.listeners]) {
      listener(projectId);
    }
  }

  private open(): void {
    if (this.channel !== null || typeof BroadcastChannel === "undefined") {
      return;
    }
    const channel = new BroadcastChannel(PURGE_CHANNEL);
    // A received purge is applied here and not posted again, so two tabs do not echo.
    channel.onmessage = (event: MessageEvent) => {
      if (isProjectPurge(event.data)) {
        this.apply(event.data.project_id);
      }
    };
    this.channel = channel;
  }
}

// The project page purges of this browser tab.
export const browserProjectPurges = new ProjectPurges();

export const ProjectPurgeContext = createContext<ProjectPurges>(browserProjectPurges);

export function useProjectPurges(): ProjectPurges {
  return useContext(ProjectPurgeContext);
}
