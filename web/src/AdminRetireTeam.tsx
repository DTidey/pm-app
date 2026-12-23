// Packet 096 (DEC-41.1, BK-02, spec 065 section e): the team retirement checklist. It lists the
// outstanding tasks of the team (packet 087, with the packet 089 rule), moves up to 100 of them to
// another active team through the bulk preview and the Dialog, repeats, then retires the team.
// The `409 team_has_outstanding_work` rule of the server stays (C, DEC-41.1).
import { useCallback, useEffect, useLayoutEffect, useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { NativeSelect } from "@/components/ui/native-select";

import { type AdminTeam, listTeams, retireTeam } from "./adminApi";
import { adminRequest } from "./adminSession";
import type { ApiResult, Interaction, OnSignedOut } from "./api";
import { BulkDialog, enabledControl, useBulkFlow } from "./BulkDialog";
import { leftNotice, toggled, useLoadedIds } from "./boardSelection";
import { BULK_MAX } from "./bulkApi";
import { WORKFLOW_LABELS, type WorkflowState } from "./labels";
import { TableScroll } from "./TableScroll";
import type { AdminWrite } from "./useAdminWrite";

export interface OutstandingTask {
  id: string;
  display_id: string;
  title: string;
  status: WorkflowState;
  project: { id: string; display_id: string; name: string } | null;
  change_revision: number;
}

interface OutstandingPage {
  items: OutstandingTask[];
  total: number;
  next_cursor: string | null;
}

export function listOutstanding(
  teamId: string,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<OutstandingPage>> {
  const after = cursor === null ? "" : `&cursor=${encodeURIComponent(cursor)}`;
  return adminRequest<OutstandingPage>(
    `/api/v1/teams/${teamId}/outstanding-tasks?limit=${BULK_MAX}${after}`,
    { interaction },
  );
}

interface Listing {
  items: OutstandingTask[];
  total: number;
  next: string | null;
}

// The loaded pages of the list. A reload starts again at the first page.
function useOutstanding(teamId: string, onSignedOut: OnSignedOut) {
  const [listing, setListing] = useState<Listing | null>(null);
  const [failed, setFailed] = useState(false);
  const read = useCallback(
    async (cursor: string | null, interaction: Interaction) => {
      const result = await listOutstanding(teamId, cursor, interaction);
      if (result.kind === "signed-out") {
        onSignedOut(result.reason);
        return;
      }
      if (result.kind !== "ok") {
        setFailed(true);
        return;
      }
      setFailed(false);
      setListing((current) => ({
        items: cursor === null ? result.data.items : [...(current?.items ?? []), ...result.data.items],
        total: result.data.total,
        next: result.data.next_cursor,
      }));
    },
    [teamId, onSignedOut],
  );
  const reload = useCallback(() => read(null, "background"), [read]);
  useEffect(() => {
    void read(null, "background");
  }, [read]);
  return { listing, failed, reload, more: (cursor: string) => read(cursor, "user") };
}

interface RetireProps {
  team: AdminTeam;
  csrfToken: string;
  writes: AdminWrite;
  onSignedOut: OnSignedOut;
}

// The section opens on request, so the member screen sends its packet 018 requests only.
export function RetireTeam(props: RetireProps) {
  const [open, setOpen] = useState(false);
  return (
    <section className="panel" aria-labelledby="retire-team-heading">
      <h3 id="retire-team-heading">Retire team</h3>
      <p>
        A team retires when it has no outstanding task. Move each outstanding task to another
        active team, then retire the team.
      </p>
      {open ? (
        <Checklist {...props} />
      ) : (
        <Button variant="outline" type="button" onClick={() => setOpen(true)}>
          Open the retirement checklist
        </Button>
      )}
    </section>
  );
}

// The other active teams: the destinations of the bulk team change (DEC-43).
function useOtherTeams(teamId: string, onSignedOut: OnSignedOut): AdminTeam[] {
  const [teams, setTeams] = useState<AdminTeam[]>([]);
  useEffect(() => {
    let live = true;
    void listTeams("background").then((result) => {
      if (!live) {
        return;
      }
      if (result.kind === "signed-out") {
        onSignedOut(result.reason);
      } else if (result.kind === "ok") {
        setTeams(result.data.filter((other) => !other.retired && other.id !== teamId));
      }
    });
    return () => {
      live = false;
    };
  }, [teamId, onSignedOut]);
  return teams;
}

interface Checked {
  selected: ReadonlySet<string>;
  // The selected tasks of the loaded list, in list order. The count, the cap and the request
  // read this list, never the raw set.
  chosen: OutstandingTask[];
  full: boolean;
  notice: string;
  toggle: (id: string) => void;
  choose: (ids: string[]) => void;
}

// A reload that no longer lists a selected task removes it, with a notice, before the paint
// (the board select mode rule, AC3).
function usePruned(
  items: OutstandingTask[],
  selected: ReadonlySet<string>,
  setSelected: (next: ReadonlySet<string>) => void,
): string {
  const [notice, setNotice] = useState("");
  useLayoutEffect(() => {
    const listed = new Set(items.map((item) => item.id));
    const kept = [...selected].filter((id) => listed.has(id));
    if (kept.length !== selected.size) {
      setNotice(leftNotice(selected.size - kept.length));
      setSelected(new Set(kept));
    }
  }, [items, selected, setSelected]);
  return notice;
}

// The selected tasks of the checklist, at most 100 (C, BK-01).
function useChecked(items: OutstandingTask[]): Checked {
  const [selected, setSelected] = useState<ReadonlySet<string>>(() => new Set());
  const notice = usePruned(items, selected, setSelected);
  const chosen = useMemo(() => items.filter((item) => selected.has(item.id)), [items, selected]);
  const loaded = useLoadedIds(items);
  const toggle = useCallback(
    (id: string) => setSelected((current) => toggled(current, id, loaded.current)),
    [loaded],
  );
  const choose = useCallback((ids: string[]) => setSelected(new Set(ids.slice(0, BULK_MAX))), []);
  return { selected, chosen, full: chosen.length >= BULK_MAX, notice, toggle, choose };
}

function OutstandingRow({ item, checked }: { item: OutstandingTask; checked: Checked }) {
  const on = checked.selected.has(item.id);
  return (
    <tr>
      <td>
        <Checkbox
          aria-label={`Select ${item.display_id}`}
          checked={on}
          disabled={!on && checked.full}
          onChange={() => checked.toggle(item.id)}
        />
      </td>
      <td>{item.display_id}</td>
      <td>{item.title}</td>
      <td>{WORKFLOW_LABELS[item.status]}</td>
      <td>{item.project === null ? "Operational" : item.project.name}</td>
    </tr>
  );
}

function OutstandingTable({ items, checked }: { items: OutstandingTask[]; checked: Checked }) {
  return (
    <TableScroll label="Outstanding tasks table">
      <table>
        <thead>
          <tr>
            <th scope="col">Select</th>
            <th scope="col">Task</th>
            <th scope="col">Title</th>
            <th scope="col">Status</th>
            <th scope="col">Project</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <OutstandingRow key={item.id} item={item} checked={checked} />
          ))}
        </tbody>
      </table>
    </TableScroll>
  );
}

interface MoveProps {
  others: AdminTeam[];
  destination: string;
  onDestination: (id: string) => void;
  disabled: boolean;
  onPreview: () => void;
}

// The destination team (another active team, DEC-43) and Preview move.
function MoveForm({ others, destination, onDestination, disabled, onPreview }: MoveProps) {
  return (
    <>
      <div className="field">
        <label htmlFor="retire-destination">Move to team</label>
        <NativeSelect
          id="retire-destination"
          value={destination}
          onChange={(event) => onDestination(event.target.value)}
        >
          <option value="">Choose a team</option>
          {others.map((other) => (
            <option key={other.id} value={other.id}>
              {other.name}
            </option>
          ))}
        </NativeSelect>
      </div>
      {others.length === 0 && <p>No other active team exists. Create a team first.</p>}
      <div className="actions">
        <Button id="retire-preview" type="button" disabled={disabled || destination === ""} onClick={onPreview}>
          Preview move
        </Button>
      </div>
    </>
  );
}

function ListingStatus({ listing, failed, selected }: { listing: Listing | null; failed: boolean; selected: number }) {
  if (failed) {
    return <p role="alert">The outstanding tasks could not be loaded. Reload the page.</p>;
  }
  if (listing === null) {
    return <p>Loading.</p>;
  }
  const noun = listing.total === 1 ? "task" : "tasks";
  return (
    <p role="status">
      {listing.total === 0 ? "No outstanding tasks." : `${listing.total} outstanding ${noun}. ${selected} selected.`}
    </p>
  );
}

// "Select the first n shown" and Load more of the outstanding list.
function ListActions(props: {
  items: OutstandingTask[];
  next: string | null;
  checked: Checked;
  onMore: (cursor: string) => Promise<void>;
}) {
  const { items, next, checked, onMore } = props;
  return (
    <div className="actions">
      <Button variant="outline" size="sm" type="button" onClick={() => checked.choose(items.map((item) => item.id))}>
        Select the first {Math.min(items.length, BULK_MAX)} shown
      </Button>
      {next !== null && (
        <Button variant="outline" size="sm" type="button" onClick={() => void onMore(next)}>
          Load more
        </Button>
      )}
    </div>
  );
}

function Checklist({ team, csrfToken, writes, onSignedOut }: RetireProps) {
  const { listing, failed, reload, more } = useOutstanding(team.id, onSignedOut);
  const others = useOtherTeams(team.id, onSignedOut);
  const items = useMemo(() => listing?.items ?? [], [listing]);
  const checked = useChecked(items);
  const [destination, setDestination] = useState("");
  const [notice, setNotice] = useState("");
  const flow = useBulkFlow({
    csrfToken,
    onSignedOut,
    request: adminRequest,
    onDone: (done) => {
      checked.choose([]);
      setNotice(`${done.changed_count} of ${done.count} tasks moved.`);
      void reload();
    },
  });
  const chosen = checked.chosen;
  const preview = () => {
    setNotice("");
    const body = { action: "change_team" as const, team_id: destination, task_ids: chosen.map((item) => item.id) };
    void flow.preview(body, chosen.map((item) => item.display_id));
  };
  const retire = async () => {
    setNotice("");
    await writes.run(() => retireTeam(team.id, csrfToken), (retired) => `Team ${retired.name} is retired.`);
    void reload();
  };
  return (
    <>
      <ListingStatus listing={listing} failed={failed} selected={chosen.length} />
      {checked.notice !== "" && <p role="status">{checked.notice}</p>}
      {notice !== "" && <p role="status">{notice}</p>}
      {items.length > 0 && (
        <>
          <OutstandingTable items={items} checked={checked} />
          <ListActions items={items} next={listing?.next ?? null} checked={checked} onMore={more} />
          <MoveForm others={others} destination={destination} onDestination={setDestination} disabled={chosen.length === 0 || flow.pending} onPreview={preview} />
          {flow.message !== "" && <p role="alert">{flow.message}</p>}
        </>
      )}
      <div className="actions">
        <Button
          id="retire-team"
          variant="destructive"
          type="button"
          disabled={writes.pending}
          onClick={() => void retire()}
        >
          Retire team
        </Button>
      </div>
      <BulkDialog flow={flow} returnFocus={() => enabledControl("retire-preview", "retire-team")} />
    </>
  );
}
