// Packet 031: the in-app inbox (NT-01-NT-03) for Contributors and administrators (AC-21).
// Unread and All filters, newest first, a direct link to each task, Mark read and Mark all read.
// The server decides every row, label and count with current task access (NT-02). Packet 032: each
// change of `liveRefresh` (a live event, a reconnect or a poll) refreshes the rows from the top.
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { NativeSelect } from "@/components/ui/native-select";

import type { ApiResult, Me } from "./api";
import { WORKFLOW_LABELS } from "./labels";
import { Link } from "./Link";
import type { InboxItem, InboxPage, InboxState } from "./notificationsApi";
import { type Navigate, taskPath } from "./route";
import { serverTime } from "./TaskActivity";
import { useInbox } from "./useInbox";
import type { OnSignedOut } from "./api";

interface InboxProps {
  me: Me;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
  onCountChanged: () => void;
  // Round 3: a 403 on a mark. The app shell checks the session again.
  onAccessLost?: () => void;
  // Packet 032: the reload signal of the notification feed.
  liveRefresh?: number;
  // Round 5: the guard of a poll, checked when the refresh starts.
  liveStart?: () => boolean;
}

const STATE_LABELS: Record<InboxState, string> = { all: "All", unread: "Unread" };

export function Inbox(props: InboxProps) {
  const { me, navigate, onSignedOut, onCountChanged, onAccessLost, liveRefresh = 0, liveStart } = props;
  const [state, setState] = useState<InboxState>("all");
  const data = useInbox(state, me.csrf_token, { onSignedOut, onCountChanged, onAccessLost, liveStart }, liveRefresh);
  return (
    <section aria-labelledby="inbox-heading">
      <h2 id="inbox-heading">Inbox</h2>
      <div className="actions">
        <label>
          Show{" "}
          <NativeSelect value={state} onChange={(event) => setState(event.target.value as InboxState)}>
            <option value="all">{STATE_LABELS.all}</option>
            <option value="unread">{STATE_LABELS.unread}</option>
          </NativeSelect>
        </label>
        <Button variant="outline" type="button" onClick={() => void data.markAll()}>
          Mark all read
        </Button>
      </div>
      {data.markFailed && <p role="alert">The notification could not be marked read. Try again.</p>}
      <InboxList
        result={data.result}
        state={state}
        busy={data.busy}
        pending={data.pending}
        onRetry={() => void data.load("user")}
        onMore={() => void data.loadMore()}
        onMark={(id) => void data.markOne(id)}
        navigate={navigate}
      />
    </section>
  );
}

interface InboxListProps {
  result: ApiResult<InboxPage> | null;
  state: InboxState;
  busy: boolean;
  pending: ReadonlySet<string>;
  onRetry: () => void;
  onMore: () => void;
  onMark: (id: string) => void;
  navigate: Navigate;
}

function InboxList(props: InboxListProps) {
  const { result, state, busy, pending, onRetry, onMore, onMark, navigate } = props;
  if (result === null) {
    return <p>Loading.</p>;
  }
  if (result.kind === "signed-out") {
    return null;
  }
  if (result.kind !== "ok") {
    const text =
      result.kind === "forbidden"
        ? "The inbox is not available for your role."
        : "Your notifications could not be loaded.";
    return (
      <div className="actions">
        <p role="alert">{text}</p>
        <Button variant="outline" type="button" onClick={onRetry}>
          Try again
        </Button>
      </div>
    );
  }
  const { items, total, next_cursor: next } = result.data;
  // Round 2: an empty page with a next cursor still offers Load more.
  if (items.length === 0 && next === null) {
    return <p>{state === "unread" ? "No unread notifications." : "No notifications."}</p>;
  }
  return (
    <>
      <p>
        {items.length} of {total} shown
      </p>
      <ul className="inbox" role="list">
        {items.map((item) => (
          <InboxRow
            key={item.id}
            item={item}
            pending={pending.has(item.id)}
            onMark={onMark}
            navigate={navigate}
          />
        ))}
      </ul>
      {next !== null && (
        <Button variant="outline" type="button" className="load-more" disabled={busy} onClick={onMore}>
          Load more
        </Button>
      )}
    </>
  );
}

interface InboxRowProps {
  item: InboxItem;
  pending: boolean;
  onMark: (id: string) => void;
  navigate: Navigate;
}

// Packet 088 (spec 065 section c): the words of each kind. A status row names the destination
// state of its event, not the current state. No row shows comment text (NT-02).
function InboxLabel({ item, navigate }: { item: InboxItem; navigate: Navigate }) {
  const actor = item.actor.name || "An unnamed user";
  const id = <span className="card-id">{item.task.display_id}</span>;
  const title = (
    <Link to={taskPath(item.task.id)} navigate={navigate}>
      {item.task.title}
    </Link>
  );
  if (item.kind === "status" && item.to_state !== null) {
    return (
      <p>
        {actor} moved {id} to {WORKFLOW_LABELS[item.to_state]}: {title}
      </p>
    );
  }
  if (item.kind === "comment") {
    return (
      <p>
        {actor} commented on {id} {title}
      </p>
    );
  }
  return (
    <p>
      {actor} assigned you to {id} {title}
    </p>
  );
}

// NT-01: one notification. The unread state is text, not colour only.
function InboxRow({ item, pending, onMark, navigate }: InboxRowProps) {
  return (
    <li className={item.read ? "card" : "card inbox-unread"}>
      <p className="inbox-state">{item.read ? "Read" : <strong>Unread</strong>}</p>
      <InboxLabel item={item} navigate={navigate} />
      <p>
        <time dateTime={item.created_at}>{serverTime(item.created_at)}</time>
      </p>
      {!item.read && (
        <Button
          variant="outline"
          type="button"
          disabled={pending}
          aria-label={`Mark read: ${item.task.display_id} ${item.task.title}`}
          onClick={() => onMark(item.id)}
        >
          Mark read
        </Button>
      )}
    </li>
  );
}
