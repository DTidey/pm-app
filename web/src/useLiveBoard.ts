// Packet 029 (RT-02, RT-07, spec 025 section b): the live project board. The board subscribes to
// `project-board:{project_id}` while it is mounted. Packet 081: the team board uses the same rules
// with `team-board:{team_id}`, so the caller names the topic. A `column.changed` frame opens a 300 ms window
// (C, DEC-31.4). When it ends, each named column gets one reload unit in the useBoard() queue. The
// window starts at the first frame and does not restart, so a stream of frames cannot hold the
// reloads past about 1 second (RT-01). After each `subscribed`, the board loads again: the server
// sends events only after its subscribe snapshot, so nothing is missed (RT-07).
//
// Packet 109 (I3-17): a `column.changed` with the change `fields` (packet 102) also reads the
// fields that the board offers in its filters and Sort by again, once for each window.
import { useEffect, useLayoutEffect, useRef, useState } from "react";

import type { LiveClient, LiveFrame, LiveSubscription } from "./live";
import { WORKFLOW_STATES, type WorkflowState } from "./labels";

export const REFETCH_DEBOUNCE_MS = 300;

// What the live board needs of the board (useBoard).
export interface LiveBoardActions {
  liveColumns: (columns: WorkflowState[], left: string[]) => void;
  purge: () => void;
  dropQueued: () => void;
  dropLive: () => void;
  liveLoad: () => unknown;
  // Packet 109: the fields of the board filters and Sort by changed.
  fieldsChanged?: () => void;
}

function isColumn(value: unknown): value is WorkflowState {
  return typeof value === "string" && (WORKFLOW_STATES as readonly string[]).includes(value);
}

// The 300 ms window of the board frames (C, DEC-31.4). It starts at the first frame and does not
// restart. When it ends, the named columns and departed tasks go to `liveColumns`, and a `fields`
// change reads the offered fields again (packet 109). Round 3 of packet 109: split out of
// `useLiveBoard` with no change of behaviour.
function frameWindow(latest: { current: LiveBoardActions }) {
  let timer: ReturnType<typeof setTimeout> | null = null;
  const columns = new Set<WorkflowState>();
  const left = new Set<string>();
  let fields = false;
  const clear = () => {
    fields = false;
    if (timer !== null) {
      clearTimeout(timer);
      timer = null;
    }
    columns.clear();
    left.clear();
  };
  const flush = () => {
    timer = null;
    const batch = [...columns];
    const departed = [...left];
    const fieldsChanged = fields;
    columns.clear();
    left.clear();
    fields = false;
    latest.current.liveColumns(batch, departed);
    if (fieldsChanged) {
      latest.current.fieldsChanged?.();
    }
  };
  const onFrame = (frame: LiveFrame) => {
    if (frame.type === "column.changed" && isColumn(frame.column)) {
      columns.add(frame.column);
      fields ||= frame.change === "fields";
    } else if (frame.type === "task.left_board" && typeof frame.task_id === "string") {
      left.add(frame.task_id);
    } else {
      return;
    }
    timer ??= setTimeout(flush, REFETCH_DEBOUNCE_MS);
  };
  return { clear, onFrame };
}

// Returns true while the board is live: the connection is open and the server confirmed the
// board subscription (the connection indicator, RT-02).
export function useLiveBoard(
  client: LiveClient | null,
  topic: string,
  actions: LiveBoardActions,
  loaded: boolean,
): boolean {
  const latest = useRef(actions);
  useLayoutEffect(() => {
    latest.current = actions;
  });
  const subscription = useRef<LiveSubscription | null>(null);
  // After `subscription.closed`, the board subscribes again after its next ok load.
  const renewAfterLoad = useRef(false);
  const [live, setLive] = useState(false);

  useEffect(() => {
    if (client === null) {
      return undefined;
    }
    const { clear, onFrame } = frameWindow(latest);
    const board = client.subscribe(topic, {
      frame: onFrame,
      // Round 3 (finding 5): the load carries the connection and access generations.
      subscribed: () => {
        void latest.current.liveLoad();
      },
      closed: (kind) => {
        clear();
        renewAfterLoad.current = kind === "access";
        latest.current.purge();
      },
      refetch: () => {
        clear();
        latest.current.purge();
      },
      // Round 2 (finding 4): every close drops the work of the old connection, also its queued and
      // held reloads. A 4001 also stops the queued board reads.
      reset: (ended) => {
        clear();
        if (ended) {
          latest.current.dropQueued();
        } else {
          latest.current.dropLive();
        }
      },
    });
    subscription.current = board;
    const off = client.onChange(() => setLive(client.state === "open" && board.confirmed));
    return () => {
      clear();
      off();
      board.close();
      subscription.current = null;
      setLive(false);
    };
  }, [client, topic]);

  useEffect(() => {
    if (loaded && renewAfterLoad.current) {
      renewAfterLoad.current = false;
      subscription.current?.renew();
    }
  }, [loaded]);

  return client !== null && live;
}
