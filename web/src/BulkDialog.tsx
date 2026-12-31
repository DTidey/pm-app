// Packet 096 (BK-01, BK-02, DEC-52.7, DEC-52.12): the bulk preview in a Dialog with Cancel and
// Confirm. The boards and the team retirement checklist share it. Confirm sends the revisions of
// the preview. A refusal names the positions of the request through the display IDs that the user
// selected, except `not_found`: such a task can be hidden now, so it is only counted (AC-27 rule 4
// principle). Packet 161: the archive of Done tasks (BK-01). A Done task that is already archived
// is a no-op item (DEC-58.3). A task that is not Done stops the batch (`invalid`).
import { useCallback, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

import type { ApiResult, BulkProblemItem, BulkReason, OnSignedOut } from "./api";
import {
  type BulkAction,
  type BulkBody,
  type BulkResult,
  type Requester,
  previewBulk,
  runBulk,
} from "./bulkApi";
import { personName } from "./taskApi";

// Runs one request. The boards drop the answer of an older access generation (null).
export type Runner = <T>(call: () => Promise<ApiResult<T>>) => Promise<ApiResult<T> | null>;

const direct: Runner = (call) => call();

const REASON_TEXT: Record<Exclude<BulkReason, "not_found">, string> = {
  denied: "You cannot change",
  invalid: "The chosen person or team cannot take",
  stale: "Changed after the preview:",
};

// BK-01: the `invalid` class of an archive is a task that is not Done.
const ARCHIVE_INVALID = "Not Done, so it cannot be archived:";

// The message of a bulk refusal. `displayIds[n]` is the display ID of `task_ids[n]`.
export function refusalMessage(
  items: BulkProblemItem[],
  displayIds: string[],
  action?: BulkAction["action"],
): string {
  const parts: string[] = [];
  for (const reason of ["stale", "denied", "invalid"] as const) {
    const named = items
      .filter((item) => item.reason === reason)
      .map((item) => displayIds[item.position] ?? `item ${item.position + 1}`);
    if (named.length > 0) {
      const text = reason === "invalid" && action === "archive" ? ARCHIVE_INVALID : REASON_TEXT[reason];
      parts.push(`${text} ${named.join(", ")}.`);
    }
  }
  const missing = items.filter((item) => item.reason === "not_found").length;
  if (missing > 0) {
    parts.push(`${missing} selected ${missing === 1 ? "task is" : "tasks are"} not available.`);
  }
  return `${parts.join(" ")} Nothing changed.`;
}

type Failure = Exclude<ApiResult<BulkResult>, { kind: "ok" }>;

function failureText(result: Failure, ids: string[], action?: BulkAction["action"]): string {
  switch (result.kind) {
    case "bulk-refused":
      return result.problem === "bulk_stale"
        ? `${refusalMessage(result.items, ids, action)} Cancel, then preview again.`
        : refusalMessage(result.items, ids, action);
    case "invalid-reference":
      return "The team or the person is not available. Nothing changed.";
    case "forbidden":
      return "You cannot change these tasks. Nothing changed.";
    case "invalid":
      return "The selection is not valid. Select at most 100 tasks.";
    default:
      return "The request failed. Nothing changed. Try again.";
  }
}

// Only a refusal of the batch (`bulk_rejected`, `bulk_stale`) blocks Confirm: the same write
// gets the same answer. After any other failure, for example a network error, Confirm stays.
function blocksConfirm(result: Failure): boolean {
  return result.kind === "bulk-refused";
}

interface Open {
  body: BulkBody;
  displayIds: string[];
  preview: BulkResult;
}

export interface BulkFlow {
  open: Open | null;
  pending: boolean;
  // The failure of the write, shown in the dialog.
  alert: string;
  // A refusal of the write: Confirm stays disabled until the user cancels.
  blocked: boolean;
  // A message outside the dialog: a refused preview.
  message: string;
  preview: (body: BulkBody, displayIds: string[]) => Promise<void>;
  confirm: () => Promise<void>;
  cancel: () => void;
  reset: () => void;
}

interface FlowOptions {
  csrfToken: string;
  onSignedOut: OnSignedOut;
  onDone: (result: BulkResult) => void;
  run?: Runner;
  request?: Requester;
}

// One request at a time. A purge or a cancel (`drop`) discards the answer of a running request.
function useCaller(latest: { current: FlowOptions }) {
  const [pending, setPending] = useState(false);
  const generation = useRef(0);
  const call = useCallback(
    async (request: () => Promise<ApiResult<BulkResult>>) => {
      const mine = ++generation.current;
      setPending(true);
      const result = await (latest.current.run ?? direct)(request);
      if (mine !== generation.current) {
        return null;
      }
      setPending(false);
      if (result?.kind === "signed-out") {
        latest.current.onSignedOut(result.reason);
        return null;
      }
      return result;
    },
    [latest],
  );
  const drop = useCallback(() => {
    generation.current += 1;
    setPending(false);
  }, []);
  return { pending, call, drop };
}

type Call = ReturnType<typeof useCaller>["call"];

interface DialogState {
  open: Open | null;
  setOpen: (open: Open | null) => void;
  setAlert: (alert: string) => void;
  setBlocked: (blocked: boolean) => void;
}

function useConfirm(call: Call, latest: { current: FlowOptions }, dialog: DialogState) {
  const shown = useRef(dialog.open);
  shown.current = dialog.open;
  const { setOpen, setAlert, setBlocked } = dialog;
  return useCallback(async () => {
    const current = shown.current;
    if (current === null) {
      return;
    }
    const { csrfToken, request } = latest.current;
    setAlert("");
    const result = await call(() => runBulk(current.body, current.preview, csrfToken, request));
    if (result === null) {
      return;
    }
    if (result.kind === "ok") {
      setOpen(null);
      latest.current.onDone(result.data);
    } else {
      setAlert(failureText(result, current.displayIds, current.body.action));
      setBlocked(blocksConfirm(result));
    }
  }, [call, latest, setOpen, setAlert, setBlocked]);
}

export function useBulkFlow(options: FlowOptions): BulkFlow {
  const [open, setOpen] = useState<Open | null>(null);
  const [alert, setAlert] = useState("");
  const [blocked, setBlocked] = useState(false);
  const [message, setMessage] = useState("");
  const latest = useRef(options);
  latest.current = options;
  const { pending, call, drop } = useCaller(latest);
  const preview = useCallback(
    async (body: BulkBody, displayIds: string[]) => {
      setMessage("");
      const { csrfToken, request } = latest.current;
      const result = await call(() => previewBulk(body, csrfToken, request));
      if (result?.kind === "ok") {
        setAlert("");
        setBlocked(false);
        setOpen({ body, displayIds, preview: result.data });
      } else if (result !== null) {
        setMessage(failureText(result, displayIds, body.action));
      }
    },
    [call],
  );
  const confirm = useConfirm(call, latest, { open, setOpen, setAlert, setBlocked });
  const cancel = useCallback(() => {
    drop();
    setOpen(null);
    setAlert("");
    setBlocked(false);
  }, [drop]);
  const reset = useCallback(() => {
    cancel();
    setMessage("");
  }, [cancel]);
  return { open, pending, alert, blocked, message, preview, confirm, cancel, reset };
}

// The result line of one task in the preview.
function itemText(preview: BulkResult, item: BulkResult["items"][number]): string {
  if (preview.action === "archive") {
    return item.changed ? `${item.display_id}: becomes archived` : `${item.display_id}: already archived, no change`;
  }
  if (!item.changed) {
    return `${item.display_id}: no change`;
  }
  if (preview.action === "change_team") {
    return `${item.display_id}: team becomes ${item.team.name}`;
  }
  const names = item.assignees.map(personName);
  return `${item.display_id}: assignees become ${names.length === 0 ? "none" : names.join(", ")}`;
}

const TITLES: Record<BulkResult["action"], string> = {
  replace_assignee: "Replace assignee",
  change_team: "Change team",
  archive: "Archive Done tasks",
};

// The first enabled control of the IDs, for the focus after the Dialog closes.
export function enabledControl(...ids: string[]): HTMLElement | null {
  for (const id of ids) {
    const control = document.getElementById(id);
    if (control instanceof HTMLButtonElement && !control.disabled) {
      return control;
    }
  }
  return null;
}

interface DialogProps {
  flow: BulkFlow;
  // The control that gets the focus when the Dialog closes: the Preview button while it is
  // enabled, otherwise a control near it. The Preview button is disabled while a request runs,
  // so the browser can move the focus to the page body before the Dialog opens.
  returnFocus: () => HTMLElement | null;
}

// Mounted only while a preview is open, so a closed Dialog adds no work to the live board renders
// (packet 091). The Base UI Dialog moves the focus into the popup when it opens.
export function BulkDialog({ flow, returnFocus }: DialogProps) {
  const open = flow.open;
  if (open === null) {
    return null;
  }
  return (
    <Dialog
      open
      onOpenChange={(next) => {
        if (!next) {
          flow.cancel();
        }
      }}
    >
      <DialogContent showCloseButton={false} finalFocus={() => returnFocus() ?? true}>
        <DialogHeader>
          <DialogTitle>{TITLES[open.preview.action]}</DialogTitle>
          <DialogDescription>
            {open.preview.count} selected. {open.preview.changed_count} will change.
          </DialogDescription>
        </DialogHeader>
        <ul className="bulk-preview" role="list" aria-label="Preview">
          {open.preview.items.map((item) => (
            <li key={item.task_id}>{itemText(open.preview, item)}</li>
          ))}
        </ul>
        {flow.alert !== "" && <p role="alert">{flow.alert}</p>}
        <DialogFooter>
          <Button variant="outline" type="button" onClick={flow.cancel}>
            Cancel
          </Button>
          <Button
            type="button"
            disabled={flow.pending || flow.blocked}
            onClick={() => void flow.confirm()}
          >
            Confirm
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
