// Packet 160 (spec 147 sections a and c, I4-06): the written updates section of the project page.
// - Every reader reads the latest update with its author and age, or "No written update" (PUB-02),
//   and the published updates, newest first, with an "Edited" marker after a correction (PUB-01).
// - The owner and administrators publish on a project that is not archived (AC-10, LIF-03). They
//   correct and withdraw in every project state.
// - Administrators also read the withdrawn updates, restore them and read the revisions (AC-20).
// The page knows the owner and administrators by the manager view (the answer with `revision`).
// The server checks every request again. A withdrawn update gives no placeholder (PUB-01).
import { useRef, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

import { type Me, type OnSignedOut, type SessionHandle, isCurrentSession } from "./api";
import type { ProjectDetail } from "./projectsApi";
import { serverTime } from "./TaskActivity";
import { type UpdateAction, UpdateActionDialog } from "./UpdateDialogs";
import { UpdatePublishForm } from "./UpdatePublishForm";
import { UpdateRevisions } from "./UpdateRevisions";
import type { UpdateView } from "./updatesApi";
import { type UpdateList, type UpdateSignal, useUpdateList } from "./useUpdateList";

const DAY_MS = 86_400_000;

const DONE_NOTICES: Record<UpdateAction, string> = {
  correct: "Update corrected.",
  withdraw: "Update withdrawn.",
  restore: "Update restored.",
};

// Spec 147 section a: the age of the latest update in whole days.
export function ageText(published: string, now: number): string {
  const time = Date.parse(published);
  const days = Number.isNaN(time) ? 0 : Math.max(0, Math.floor((now - time) / DAY_MS));
  return days === 1 ? "1 day" : `${days} days`;
}

interface ProjectUpdatesProps {
  project: ProjectDetail;
  me: Me;
  signal: UpdateSignal;
  refreshes: number;
  // A denial: the project page reads again, so the controls follow the current authority.
  onDenied: () => void;
  onSignedOut: OnSignedOut;
}

type Opened = { kind: UpdateAction | "revisions"; update: UpdateView };

// The actions that each item offers to this reader.
interface ItemControls {
  manage: boolean;
  admin: boolean;
  open: (kind: Opened["kind"], update: UpdateView, opener: HTMLElement) => void;
}

// The lists, the status line, the open Dialog and the focus target of the section.
function useUpdateSection({ project, me, signal, refreshes, onSignedOut }: ProjectUpdatesProps) {
  const admin = me.role === "service_administrator";
  const [withdrawnOpen, setWithdrawnOpen] = useState(false);
  const common = { projectId: project.id, signal, refreshes, onSignedOut };
  const ordinary = useUpdateList({ ...common, includeWithdrawn: false, active: true });
  const withdrawn = useUpdateList({ ...common, includeWithdrawn: true, active: admin && withdrawnOpen });
  const [notice, setNotice] = useState("");
  const [opened, setOpened] = useState<Opened | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  // The focus returns to the button that opened the Dialog. A withdrawal or a restoration moves the
  // item out of its list, so the focus then goes to the heading.
  const focusTarget = useRef<HTMLElement | null>(null);
  // AC-29: a known withdrawal drops the update at once. The reread then fails closed.
  const readAll = (withdrawnId?: string) => {
    if (withdrawnId !== undefined) {
      ordinary.drop(withdrawnId);
    }
    ordinary.read(withdrawnId !== undefined);
    withdrawn.read();
  };
  const controls: ItemControls = {
    manage: project.revision !== undefined,
    admin,
    open: (kind, update, opener) => {
      setNotice("");
      focusTarget.current = opener;
      setOpened({ kind, update });
    },
  };
  const lists = { ordinary, withdrawn, withdrawnOpen, setWithdrawnOpen };
  return { lists, notice, setNotice, opened, setOpened, heading, focusTarget, readAll, controls };
}

type UpdateSection = ReturnType<typeof useUpdateSection>;

// After a write: the status line, and a reread only in the session of the write (packet 051 round
// 3). An own withdrawal drops the update even when the session changed.
function afterWrite(section: UpdateSection, text: string, session: SessionHandle | null, withdrawnId?: string) {
  section.setNotice(text);
  if (isCurrentSession(session)) {
    section.readAll(withdrawnId);
  } else if (withdrawnId !== undefined) {
    section.lists.ordinary.drop(withdrawnId);
  }
}

export function ProjectUpdates(props: ProjectUpdatesProps) {
  const { project, me, onDenied, onSignedOut } = props;
  const section = useUpdateSection(props);
  const { lists, controls } = section;
  return (
    <section className="panel" aria-labelledby="project-updates-heading">
      <h3 id="project-updates-heading" ref={section.heading} tabIndex={-1}>
        Written updates
      </h3>
      <LatestUpdate list={lists.ordinary} />
      {controls.manage && !project.archived && (
        <UpdatePublishForm
          projectId={project.id}
          csrfToken={me.csrf_token}
          onStart={() => section.setNotice("")}
          onPublished={(session) => afterWrite(section, "Update published.", session)}
          onDenied={onDenied}
          onSignedOut={onSignedOut}
        />
      )}
      <p role="status">{section.notice}</p>
      <UpdateItems list={lists.ordinary} label="Published updates" controls={controls} more="Load more updates" />
      {controls.admin && (
        <WithdrawnUpdates open={lists.withdrawnOpen} setOpen={lists.setWithdrawnOpen} list={lists.withdrawn} controls={controls} />
      )}
      <UpdateDialogHost section={section} csrfToken={me.csrf_token} onDenied={onDenied} onSignedOut={onSignedOut} />
    </section>
  );
}

interface UpdateDialogHostProps {
  section: UpdateSection;
  csrfToken: string;
  onDenied: () => void;
  onSignedOut: OnSignedOut;
}

function UpdateDialogHost({ section, csrfToken, onDenied, onSignedOut }: UpdateDialogHostProps) {
  const { opened, lists, focusTarget, heading } = section;
  if (opened === null) {
    return null;
  }
  const close = () => section.setOpened(null);
  const finalFocus = () => (focusTarget.current?.isConnected ? focusTarget.current : heading.current);
  if (opened.kind === "revisions") {
    return <UpdateRevisions update={opened.update} onClose={close} onSignedOut={onSignedOut} finalFocus={finalFocus} />;
  }
  const id = opened.update.id;
  return (
    <UpdateActionDialog
      key={`${opened.kind}-${id}`}
      action={opened.kind}
      update={current(opened.update, lists.ordinary, lists.withdrawn)}
      gone={opened.kind !== "restore" && goneFrom(opened.update, lists.ordinary)}
      csrfToken={csrfToken}
      onStart={() => section.setNotice("")}
      onDone={(action, session) => {
        if (action !== "correct") {
          focusTarget.current = heading.current;
        }
        close();
        afterWrite(section, DONE_NOTICES[action], session, action === "withdraw" ? id : undefined);
      }}
      onRefused={(withdrawn) => section.readAll(withdrawn ? id : undefined)}
      onDenied={() => {
        section.readAll();
        onDenied();
      }}
      onClose={close}
      onSignedOut={onSignedOut}
      finalFocus={finalFocus}
    />
  );
}

// True when the ordinary list must hold the update but does not, for example after a withdrawal in
// another tab. A list that shows nothing (a denial or a failed read after a withdrawal) counts too.
function goneFrom(update: UpdateView, list: UpdateList): boolean {
  const shown = list.shown;
  if (shown === null) {
    return true;
  }
  if (shown.items.some((item) => item.id === update.id)) {
    return false;
  }
  const last = shown.items.at(-1);
  return shown.cursor === null || last === undefined || listedBefore(update, last);
}

// The list order: newest `progress_published_at` first, then the newest ID.
function listedBefore(a: UpdateView, b: UpdateView): boolean {
  const timeA = Date.parse(a.progress_published_at);
  const timeB = Date.parse(b.progress_published_at);
  return timeA > timeB || (timeA === timeB && a.id > b.id);
}

// The update of an open Dialog as the lists show it now, or as it was when the Dialog opened.
function current(update: UpdateView, ...lists: UpdateList[]): UpdateView {
  for (const list of lists) {
    const found = list.shown?.items.find((item) => item.id === update.id);
    if (found !== undefined) {
      return found;
    }
  }
  return update;
}

// PUB-02: the first item of the ordinary list is the latest update.
function LatestUpdate({ list }: { list: UpdateList }) {
  if (list.shown === null) {
    return null;
  }
  const latest = list.shown.items[0];
  if (latest === undefined) {
    return <p className="font-semibold">No written update</p>;
  }
  return (
    <dl className="task-facts" aria-label="Latest written update">
      <dt>Latest update</dt>
      <dd>
        <time dateTime={latest.progress_published_at}>{serverTime(latest.progress_published_at)}</time>
      </dd>
      <dt>Author</dt>
      <dd>{latest.author.name}</dd>
      <dt>Age</dt>
      <dd>{ageText(latest.progress_published_at, Date.now())}</dd>
    </dl>
  );
}

interface UpdateItemsProps {
  list: UpdateList;
  label: string;
  controls: ItemControls;
  more: string;
  // The administrator list shows the withdrawn items only.
  withdrawnOnly?: boolean;
}

function UpdateItems({ list, label, controls, more, withdrawnOnly = false }: UpdateItemsProps) {
  const { shown, problem } = list;
  const items = shown === null ? [] : shown.items.filter((item) => !withdrawnOnly || item.withdrawn);
  return (
    <>
      {problem !== "" && <p role="alert">{problem}</p>}
      {shown === null && problem === "" && <p>Loading.</p>}
      {withdrawnOnly && shown !== null && items.length === 0 && shown.cursor === null && <p>No withdrawn update.</p>}
      {items.length > 0 && (
        <ol aria-label={label} role="list">
          {items.map((update) => (
            <li key={update.id} className="mb-4">
              <UpdateItem update={update} controls={controls} />
            </li>
          ))}
        </ol>
      )}
      {shown !== null && shown.cursor !== null && (
        <Button variant="outline" type="button" aria-disabled={list.loadingMore || undefined} onClick={() => void list.more()}>
          {more}
        </Button>
      )}
    </>
  );
}

function UpdateItem({ update, controls }: { update: UpdateView; controls: ItemControls }) {
  const metaId = `update-${update.id}-meta`;
  const { withdrawal } = update;
  return (
    <article aria-labelledby={metaId} className="grid gap-2">
      <p id={metaId} className="text-sm">
        {"Published "}
        <time dateTime={update.progress_published_at}>{serverTime(update.progress_published_at)}</time>
        {` by ${update.author.name}`}
        {update.edited_at !== null && (
          <>
            {" "}
            <Badge>Edited</Badge> <time dateTime={update.edited_at}>{serverTime(update.edited_at)}</time>
          </>
        )}
      </p>
      {update.withdrawn && withdrawal !== null && (
        <p className="text-sm break-words">
          {"Withdrawn "}
          <time dateTime={withdrawal.withdrawn_at}>{serverTime(withdrawal.withdrawn_at)}</time>
          {` by ${withdrawal.withdrawn_by.name}.`}
          {withdrawal.reason !== null && ` Reason: ${withdrawal.reason}`}
        </p>
      )}
      <p className="whitespace-pre-wrap break-words">{update.body}</p>
      <ItemActions update={update} controls={controls} />
    </article>
  );
}

// WCAG 2.5.3: each name starts with the visible text and names the item, for example "Correct the
// update published 2027-01-06 10:00 UTC".
function ItemActions({ update, controls }: { update: UpdateView; controls: ItemControls }) {
  const published = serverTime(update.progress_published_at);
  const actions: [Opened["kind"], string][] = [];
  if (controls.manage && !update.withdrawn) {
    actions.push(["correct", "Correct"], ["withdraw", "Withdraw"]);
  }
  if (controls.admin && update.withdrawn) {
    actions.push(["restore", "Restore"]);
  }
  if (controls.admin) {
    actions.push(["revisions", "Revisions"]);
  }
  if (actions.length === 0) {
    return null;
  }
  return (
    <div className="actions">
      {actions.map(([kind, text]) => (
        <Button
          key={kind}
          variant="outline"
          type="button"
          aria-label={`${text}${kind === "revisions" ? " of" : ""} the update published ${published}`}
          onClick={(event) => controls.open(kind, update, event.currentTarget)}
        >
          {text}
        </Button>
      ))}
    </div>
  );
}

interface WithdrawnUpdatesProps {
  open: boolean;
  setOpen: (open: boolean) => void;
  list: UpdateList;
  controls: ItemControls;
}

// AC-20: the administrator list of withdrawn updates, each with its reason and Restore.
function WithdrawnUpdates({ open, setOpen, list, controls }: WithdrawnUpdatesProps) {
  return (
    <div className="grid gap-2">
      <h4 id="project-withdrawn-heading">Withdrawn updates</h4>
      <div className="actions">
        <Button variant="outline" type="button" aria-expanded={open} onClick={() => setOpen(!open)}>
          {open ? "Hide withdrawn updates" : "Show withdrawn updates"}
        </Button>
      </div>
      {open && (
        <UpdateItems list={list} label="Withdrawn updates" controls={controls} more="Load more withdrawn updates" withdrawnOnly />
      )}
    </div>
  );
}
