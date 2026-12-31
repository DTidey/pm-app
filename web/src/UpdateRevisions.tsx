// Packet 160 (PUB-01, AC-20): the revisions of one update, for administrators only. Every revision
// shows its kind, time, actor, reason and body, oldest first, 50 to a page, with Load more. The
// server checks the role at each request. A denied read shows no revision.
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

import type { ApiResult, OnSignedOut } from "./api";
import { serverTime } from "./TaskActivity";
import { type RevisionKind, type RevisionPage, type RevisionView, type UpdateView, listRevisions } from "./updatesApi";

const KIND_LABELS: Record<RevisionKind, string> = {
  published: "Published",
  corrected: "Corrected",
  withdrawn: "Withdrawn",
  restored: "Restored",
};

interface Shown {
  items: RevisionView[];
  cursor: string | null;
}

interface UpdateRevisionsProps {
  update: UpdateView;
  onClose: () => void;
  onSignedOut: OnSignedOut;
  finalFocus: () => HTMLElement | null;
}

export function UpdateRevisions({ update, onClose, onSignedOut, finalFocus }: UpdateRevisionsProps) {
  const revisions = useRevisions(update.id, onSignedOut);
  const { shown, problem } = revisions;
  return (
    <Dialog open onOpenChange={(next) => !next && onClose()}>
      <DialogContent showCloseButton={false} finalFocus={() => finalFocus() ?? true}>
        <DialogHeader>
          <DialogTitle>Update revisions</DialogTitle>
          <DialogDescription>
            {`The update published ${serverTime(update.progress_published_at)} by ${update.author.name}. Oldest first.`}
          </DialogDescription>
        </DialogHeader>
        {problem !== "" && <p role="alert">{problem}</p>}
        {shown === null && problem === "" && <p>Loading.</p>}
        {shown !== null && (
          <ol aria-label="Revisions" role="list">
            {shown.items.map((revision) => (
              <li key={revision.id} className="mb-3">
                <RevisionEntry revision={revision} />
              </li>
            ))}
          </ol>
        )}
        <DialogFooter>
          {shown !== null && shown.cursor !== null && (
            <Button variant="outline" type="button" onClick={() => void revisions.more()}>
              Load more revisions
            </Button>
          )}
          <Button type="button" onClick={onClose}>
            Close
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function RevisionEntry({ revision }: { revision: RevisionView }) {
  return (
    <>
      <p>
        <span className="font-semibold">{KIND_LABELS[revision.kind]}</span>{" "}
        <time dateTime={revision.occurred_at}>{serverTime(revision.occurred_at)}</time> by {revision.actor.name}
      </p>
      {revision.reason !== null && <p className="whitespace-pre-wrap break-words">{`Reason: ${revision.reason}`}</p>}
      <p className="whitespace-pre-wrap break-words">{revision.body}</p>
    </>
  );
}

interface RevisionSetters {
  setShown: (shown: Shown | null) => void;
  setProblem: (problem: string) => void;
  onSignedOut: OnSignedOut;
}

function answerRevisions(result: ApiResult<RevisionPage>, before: Shown | null, set: RevisionSetters) {
  if (result.kind === "ok") {
    const items = before === null ? result.data.items : [...before.items, ...result.data.items];
    set.setShown({ items, cursor: result.data.next_cursor });
    set.setProblem("");
  } else if (result.kind === "signed-out") {
    set.onSignedOut(result.reason);
  } else if (result.kind === "forbidden" || result.kind === "not-found") {
    set.setShown(null);
    set.setProblem("You cannot read the revisions of this update.");
  } else {
    set.setProblem("The revisions did not load. Close and try again.");
  }
}

function useRevisions(updateId: string, onSignedOut: OnSignedOut) {
  const [shown, setShown] = useState<Shown | null>(null);
  const [problem, setProblem] = useState("");
  const latest = useRef(0);
  const busy = useRef(false);
  const onSignedOutRef = useRef(onSignedOut);
  useEffect(() => {
    onSignedOutRef.current = onSignedOut;
  });
  const setters: RevisionSetters = { setShown, setProblem, onSignedOut: (reason) => onSignedOutRef.current(reason) };
  const settersRef = useRef(setters);
  useEffect(() => {
    settersRef.current = setters;
  });

  useEffect(() => {
    const request = ++latest.current;
    void listRevisions(updateId, null, "user").then((result) => {
      if (request === latest.current) {
        answerRevisions(result, null, settersRef.current);
      }
    });
    return () => {
      latest.current += 1;
    };
  }, [updateId]);

  const more = async () => {
    if (shown === null || shown.cursor === null || busy.current) {
      return;
    }
    const request = ++latest.current;
    busy.current = true;
    const result = await listRevisions(updateId, shown.cursor, "user");
    busy.current = false;
    if (request === latest.current) {
      answerRevisions(result, shown, setters);
    }
  };

  return { shown, problem, more };
}
