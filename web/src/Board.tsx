// Packet 013: the project board (KB-01, KX-01, KX-05) with Create task and Move to (KX-08).
// Packet 017: manual reorder (KX-10), Sort by in the page address (KX-11) and Load more (KX-04).
//
// Nothing on the board changes before the server answers. Review round 3: `useBoard` runs every
// board request in one queue, one at a time. While it is busy, Refresh, Move to, Load more, drag
// and the reorder actions are disabled, so a user never acts on cards that a pending request will
// replace. Sort by, the Done scope and window focus queue a load.
//
// Packet 024: the board filters (KX-03). The address holds the filter keys, and the text stays in
// page memory (KX-07). A filter change drops the requests of the old filter (useBoard).
//
// Packet 044: a drag to another column moves the card with a drop position (KX-04, DEC-27). It
// goes through the same queue as Move to.
//
// Packet 047: the narrow view (KX-09). Below the board breakpoint, a labelled column selector with
// counts chooses the one column that the board shows. The create form takes focus when it opens,
// and Create task gets it back when the form closes.
//
// Packet 029: the live board (RT-01, RT-02, RT-07). useLiveBoard subscribes to the board topic
// and queues the column reloads in the useBoard() queue. The indicator shows Live or Reconnecting.
//
// Packet 076: the team board (KB-02, KX-01-KX-06, KX-09, KX-11) reuses this screen with a board
// target. It has the project and origin filters, the project or Operational label on each card and
// Move to. Create task preselects the team and asks for a project or Operational (KX-06).
//
// Packet 079 (I3-03): drag, the drop position and the reorder controls on the team board, through
// the same API paths with `board: team` (KX-04, KX-10, KX-11). I3-04: Back to board restores the
// loaded pages and the scroll position on both boards (KX-07 usable position, DEC-47.17).
//
// Packet 081 (I3-05): the team board subscribes to `team-board:{team_id}` with the same live rules
// as the project board: the 300 ms column window, the reload after each `subscribed`, the purge
// on `view.refetch` and background reloads that never refresh the idle clock (RT-05, AT-65, AT-66).
//
// Packet 096 (I3-10, BK-01, BK-02, DEC-52.8): select mode on both boards. A writer selects up to
// 100 loaded cards, previews a bulk action in the Dialog and confirms it. A purge or a denial
// clears the selection and closes the Dialog (AC-29).
//
// Packet 109 (I3-17, CF-13, CF-15, KX-11): custom field filters in the filter bar and custom field
// sorts in Sort by, on both boards. The address holds the `cf.<key>` values and the sort key. The
// ranges stay in page memory with the text (DEC-29.5). A purge drops the offered fields, the
// chosen names and the open pickers. `useBoardFieldUpkeep` removes a filter or a sort that the
// board no longer offers, with a notice (AC-29 rule 3).
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";

import { Button } from "@/components/ui/button";

import { type OnSignedOut, type ApiResult, type Me, type SessionHandle, canWrite, isCurrentSession } from "./api";
import type {
  CardField,
  BoardTarget,
  BoardColumn as Column,
  DoneScope,
  DoneWindow,
  Placement,
  TaskCard,
} from "./boardApi";
import { useCardActions } from "./boardCardActions";
import { BoardColumn, type ColumnSelect } from "./BoardColumn";
import { BoardSelectMode, SelectToggle, useBoardBulk } from "./boardBulk";
import type { Selection } from "./boardSelection";
import { LOST_DRAG, useBoardDrag } from "./boardDrag";
import { BoardFilterBar, type FilterOptions } from "./BoardFilterBar";
import { hasUnreadFieldParams, hasUnreadFieldSort, rangesFromMemory, rangesMemory } from "./boardFieldFilters";
import { ADDRESS_FILTER_REMOVED, SORT_RESET } from "./boardFieldUpkeep";
import { useBoardFieldControls } from "./useBoardFieldControls";
import { ProjectFields } from "./ProjectFields";
import { useFieldAuthority } from "./useFieldAuthority";
import {
  type BoardPosition,
  PositionMemory,
  capturePosition,
  newPositionKey,
  restoreScroll,
} from "./boardPosition";
import { readColumn, saveColumn } from "./columnChoice";
import { ColumnSelector } from "./ColumnSelector";
import { type BoardFilters, isFiltered, pageQuery, parseFilters } from "./boardFilters";
import { type BoardOrder, isSorted, parseOrder } from "./boardSort";
import { DoneWindowNote } from "./DoneWindowNote";
import type { WorkflowState } from "./labels";
import { Link } from "./Link";
import { useLiveClient } from "./liveContext";
import { LiveIndicator } from "./LiveIndicator";
import { getProject } from "./projectsApi";
import {
  type Navigate,
  PROJECTS_PATH,
  type ReturnState,
  TEAM_BOARDS_PATH,
  boardReturn,
  markBoardEntry,
  projectArchivedPath,
  projectOverviewPath,
  replaceQuery,
  taskPath,
  teamArchivedPath,
  teamBoardReturn,
} from "./route";
import { SortControl } from "./SortControl";
import { type CreatedTask, TaskForm } from "./TaskForm";
import { type BoardNotes, type BoardView, useBoard } from "./useBoard";
import { useFilterOptions } from "./useFilterOptions";
import { useLiveBoard } from "./useLiveBoard";
import { useLiveProject } from "./useLiveProject";
import { useNarrowView } from "./useNarrowView";

// Packet 024 (KX-07): the text term of each project board, in page memory only. The app shell
// owns it for the signed-in user, so sign-out and an account switch drop it.
export type TextMemory = Map<string, string>;

interface ScreenProps {
  me: Me;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
  textMemory?: TextMemory;
  // Packet 079 (KX-07): the session-bound position store. The app shell owns it with the text
  // memory, so sign-out, an account switch and a session end drop it.
  positionMemory?: PositionMemory;
}

interface BoardProps extends ScreenProps {
  projectId: string;
}

interface TeamBoardProps extends ScreenProps {
  teamId: string;
}

export function Board({ projectId, ...props }: BoardProps) {
  const [target] = useState<BoardTarget>(() => ({ kind: "project", id: projectId }));
  return <BoardScreen target={target} {...props} />;
}

// Packet 076: the team board at /teams/<team_id>.
export function TeamBoard({ teamId, ...props }: TeamBoardProps) {
  const [target] = useState<BoardTarget>(() => ({ kind: "team", id: teamId }));
  return <BoardScreen target={target} {...props} />;
}

// Packet 153: the project page change types that the board header shows.
// Packet 166: `archive`, so an open board learns of a project archive or restore.
const HEADER_CHANGES: ReadonlySet<string> = new Set(["detail", "archive"]);

// Packet 076: the key of a board in the text memory and in the column choice. A project board
// keeps its project ID as the key.
// Packet 081: the live topic of the board (DEC-45.14).
function liveTopic(target: BoardTarget): string {
  return target.kind === "project" ? `project-board:${target.id}` : `team-board:${target.id}`;
}

function boardKey(target: BoardTarget): string {
  return target.kind === "project" ? target.id : `team:${target.id}`;
}

// Packet 109 (DEC-29.5): the key of the custom field ranges of a board in the text memory.
function rangesKey(target: BoardTarget): string {
  return `${boardKey(target)}#ranges`;
}

// Packet 076: true when the current history entry is a return to this board.
function isReturn(target: BoardTarget): boolean {
  return target.kind === "project"
    ? boardReturn()?.projectId === target.id
    : teamBoardReturn()?.teamId === target.id;
}

// Packet 079 (KX-07): the position key of a return to this board, or undefined.
function returnKey(target: BoardTarget): string | undefined {
  const state = target.kind === "project" ? boardReturn() : teamBoardReturn();
  return isReturn(target) ? state?.position : undefined;
}

function returnState(target: BoardTarget, query: string, position: string): ReturnState {
  return target.kind === "project"
    ? { projectId: target.id, query, position }
    : { teamId: target.id, query, position };
}

// The filters of the address. The text comes back only on a return from the task page: "Back to
// board" or the browser Back button. Both arrive on an entry with this board's state.
// Packet 109: the custom field ranges come back by the same rule.
function initialFilters(target: BoardTarget, memory: TextMemory): BoardFilters {
  const key = boardKey(target);
  const filters = parseFilters(window.location.search, target.kind);
  const returned = isReturn(target);
  const text = returned ? (memory.get(key) ?? "") : "";
  if (text === "") {
    memory.delete(key);
  }
  const ranges = returned ? rangesFromMemory(memory.get(rangesKey(target))) : {};
  if (Object.keys(ranges).length === 0) {
    memory.delete(rangesKey(target));
    return { ...filters, text };
  }
  return { ...filters, text, fieldRanges: ranges };
}

// Packet 109: the text and the custom field ranges of the filters in page memory.
function rememberFilters(target: BoardTarget, memory: TextMemory, filters: BoardFilters) {
  const key = boardKey(target);
  if (filters.text.trim() === "") {
    memory.delete(key);
  } else {
    memory.set(key, filters.text);
  }
  const ranges = rangesMemory(filters);
  if (ranges === "") {
    memory.delete(rangesKey(target));
  } else {
    memory.set(rangesKey(target), ranges);
  }
}

function BoardScreen(props: ScreenProps & { target: BoardTarget }) {
  const { target, me, navigate, onSignedOut, textMemory } = props;
  const key = boardKey(target);
  // Packet 079 (KX-07): the position of this board visit. A return reuses its key and reads the
  // stored position. A reload has an empty store, so the board opens at the top.
  const [positions] = useState<PositionMemory>(() => props.positionMemory ?? new PositionMemory());
  const [visit] = useState(() => {
    const returned = returnKey(target);
    const position = returned === undefined ? null : positions.read(returned);
    return { key: returned ?? newPositionKey(), position };
  });
  const [restored, setRestored] = useState(0);
  const [done, setDone] = useState<DoneScope>("recent");
  // KX-11: the sort comes from the page address, so a reload keeps it.
  const [order, setOrder] = useState<BoardOrder>(() => parseOrder(window.location.search));
  const [memory] = useState<TextMemory>(() => textMemory ?? new Map());
  const [filters, setFilters] = useState<BoardFilters>(() => initialFilters(target, memory));
  // The controls open at once when the address names people, teams or projects, so the summary
  // has names.
  const [filtersOpen, setFiltersOpen] = useState(
    () =>
      filters.assignment === "people" ||
      filters.teams.length > 0 ||
      (filters.projects ?? []).length > 0,
  );
  const [notice, setNotice] = useState("");
  const [alert, setAlert] = useState("");
  // Packet 044 round 2 (KX-08): a moved card that the reloaded board does not show.
  const [hidden, setHidden] = useState<TaskCard | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  // Packet 076 round 4: each team board Refresh also reloads the lists of an open create form. A
  // window focus reloads them through the form's own reads (useApiData).
  const [formRefresh, setFormRefresh] = useState(0);
  // Round 3 (finding 8): a live purge closes the form without the focus restoration of Cancel.
  const purging = useRef(false);
  const { createButton, refreshButton } = useCreateFocus(formOpen, purging);
  // KX-09: the column of the narrow view. It survives a reload and every board load.
  // Round 2 (AT-108): only the account of the confirmed session reads and writes it.
  const [column, setColumn] = useState<WorkflowState>(() => readColumn(key, me.id));
  const narrow = useNarrowView();
  const chooseColumn = (status: WorkflowState) => {
    saveColumn(key, me.id, status);
    setColumn(status);
  };
  const report = (nextNotice: string, nextAlert: string) => {
    setNotice(nextNotice);
    setAlert(nextAlert);
    setHidden(null);
  };
  const chosen = { order, done, filters };
  // Round 3 (AC-29): a denied board read clears the saved notice, its task ID and the link.
  const notes: BoardNotes = {
    saved: setHidden,
    // Round 4 (finding 4, AC-29): a denied board read (403 or 404) also closes the create form,
    // with no focus move, and drops the filter options, as a live purge does. The denial message
    // stays. `filterOptions` exists when a read answers.
    denied: () => {
      setNotice("");
      setHidden(null);
      purging.current = formOpen;
      setFormOpen(false);
      filterOptions.reset();
      bulk.clear(); // packet 096 (AC-29): no selected task and no preview stay after a denial
      fields.purge();
    },
  };
  const [restore] = useState(() =>
    visit.position === null
      ? undefined
      : { counts: visit.position.counts, onRestored: () => setRestored((count) => count + 1) },
  );
  const board = useBoard(target, me.csrf_token, chosen, onSignedOut, report, notes, restore);
  const keepCardFocus = useCardFocus(board.busy);
  useScrollRestore(restored, visit.position);
  // Round 2 (finding 3): the options load only for a board that the user can read: an ok answer,
  // or an unknown filter reference. After a purge, they load again only when such an answer is back.
  const readable = board.result?.kind === "ok" || board.result?.kind === "invalid-reference";
  const optionsWanted = filtersOpen && readable;
  // Packet 076 round 2: a team board people or project read that answers 404 is a board denial.
  const filterOptions = useFilterOptions(
    target,
    board.guarded,
    optionsWanted,
    onSignedOut,
    target.kind === "team" ? board.denyNow : undefined,
  );
  const options = filterOptions.options;
  const { result, busy, working } = board;
  const shown = result?.kind === "ok" ? result.data : null;
  const bulk = useBoardBulk({
    csrfToken: me.csrf_token,
    onSignedOut,
    columns: shown?.board.columns ?? null,
    run: board.guarded,
    onChanged: (changed) => {
      report(changed, "");
      void board.refresh("background");
      refreshOptions();
    },
  });
  const client = useLiveClient();
  // Packet 029 round 2 (finding 3, AC-29 rule 3): the purge also closes the create form, with the
  // project notes that it read, and drops the loaded filter options.
  const liveActions = {
    ...board,
    // Packet 091 round 2: the purge renders at once, so the removed cards never wait behind the
    // held render (AC-29). Only a live frame calls it, never a React effect.
    purge: () =>
      flushSync(() => {
        purging.current = formOpen;
        setFormOpen(false);
        filterOptions.reset();
        bulk.clear();
        fields.purge();
        board.purge();
      }),
    // Packet 109: a card field change (`column.changed {fields}`) reads the offered fields again.
    fieldsChanged: () => fields.refresh(),
  };
  const live = useLiveBoard(client, liveTopic(target), liveActions, shown !== null);
  // Packet 153 (spec 147 section h): the project board header also subscribes to the project
  // page topic, so an open board learns of a name or lifecycle change. Its own column frames carry
  // the counts. It holds no project page data, so a closure only reloads the board, whose own
  // subscription and read decide the access. A team board has no project topic.
  useLiveProject(
    target.kind === "project" ? client : null,
    target.id,
    { changes: HEADER_CHANGES, reload: () => void board.refresh("background") },
    shown,
  );
  const dragState = useLostDragNotice(result, board.dragState, setNotice);
  const writer = canWrite(me.role);
  const fieldAuthority = useFieldAuthority(target, me);
  const changeOrder = (next: BoardOrder) => {
    replaceQuery(pageQuery(next, filters));
    report("", "");
    setOrder(next);
  };
  const changeFilters = (next: BoardFilters) => {
    replaceQuery(pageQuery(order, next));
    rememberFilters(target, memory, next);
    report("", "");
    setFilters(next);
  };
  // Packet 109 (AC-29 rule 3, ARCHITECTURE.md 5.3): the offered fields, the field controls, and a
  // filter or sort that the board no longer offers leaving with a notice.
  const fields = useBoardFieldControls({
    target, result, readable, onSignedOut, filters, order, onChange: changeFilters,
    apply: (nextFilters, nextOrder, message) => {
      replaceQuery(pageQuery(nextOrder, nextFilters));
      rememberFilters(target, memory, nextFilters);
      report(message, "");
      setFilters(nextFilters);
      setOrder(nextOrder);
    },
  });
  useUnreadAddress(order, filters, report);
  // KX-07: the task page gets the sort and the filter keys. This board entry gets them too, so
  // the browser Back button is a return.
  const returnTo = returnState(target, pageQuery(order, filters), visit.key);
  // Packet 076 round 2: the project choices of a team board come from its readable cards. Each
  // board refresh of the user (Refresh, a create, a move, an unknown filter reference) loads them
  // again, and a chosen value that the new choices do not hold leaves the filter.
  const team = target.kind === "team";
  const refreshOptions = () => {
    if (team) {
      filterOptions.refresh();
    }
  };
  useTeamFilterUpkeep(
    team,
    filters,
    options,
    result,
    changeFilters,
    filterOptions.refresh,
    board.guarded,
    onSignedOut,
  );
  const openTask: Navigate = (path, state) => {
    // Packet 079 (KX-07): the position of the visit when the user leaves for the task page.
    positions.save(visit.key, capturePosition(shown?.board.columns ?? []));
    markBoardEntry(returnTo);
    navigate(path, state);
  };

  const onCreated = (task: CreatedTask, session: SessionHandle | null) => {
    setFormOpen(false);
    report(`Task ${task.display_id} created.`, "");
    // Packet 051 round 3: the follow-up read only in the session of the write.
    if (isCurrentSession(session)) {
      void board.refresh("background");
    }
    // Packet 076: a create can add a project to the team board choices. The project board keeps
    // its options.
    refreshOptions();
  };

  return (
    <section aria-labelledby="board-heading">
      <p>
        {target.kind === "project" ? (
          <>
            <Link to={PROJECTS_PATH} navigate={navigate}>
              All projects
            </Link>
            {/* Packet 152 (spec 147 section a): the board header links to the project page. */}
            {" "}
            <Link to={projectOverviewPath(target.id)} navigate={navigate}>
              Project overview
            </Link>
            {/* Packet 167 (DEC-62.6): the archived task list of the project. */}
            {" "}
            <Link to={projectArchivedPath(target.id)} navigate={navigate}>
              Archived tasks
            </Link>
          </>
        ) : (
          <>
            <Link to={TEAM_BOARDS_PATH} navigate={navigate}>
              All team boards
            </Link>
            {/* Packet 167 (DEC-62.6): the archived task list of the team. */}
            {" "}
            <Link to={teamArchivedPath(target.id)} navigate={navigate}>
              Archived tasks
            </Link>
          </>
        )}
      </p>
      {result === null && (
        <>
          <h2 id="board-heading" tabIndex={-1}>Board</h2>
          <p>Loading.</p>
        </>
      )}
      {result !== null && <BoardHeader result={result} kind={target.kind} navigate={navigate} />}
      {client !== null && shown !== null && (
        <LiveIndicator live={live} updatedAt={board.updatedAt} />
      )}
      {result !== null && result.kind !== "signed-out" && (
        <div className="actions">
          {writer && result.kind === "ok" && !formOpen && (
            <Button type="button" ref={createButton} onClick={() => setFormOpen(true)}>
              Create task
            </Button>
          )}
          <Button
            variant="outline"
            type="button"
            ref={refreshButton}
            disabled={busy}
            aria-disabled={working || undefined}
            onClick={() => {
              if (working) {
                return; // round 2 (finding 7): background work keeps the focus, the action waits
              }
              report("", "");
              void board.refresh("user");
              refreshOptions();
              fields.refresh();
              if (target.kind === "team") {
                setFormRefresh((count) => count + 1);
              }
            }}
          >
            Refresh
          </Button>
          {writer && result.kind === "ok" && <SelectToggle bulk={bulk} />}
          {result.kind === "ok" && <SortControl order={order} onChange={changeOrder} fields={fields.offered} />}
        </div>
      )}
      {result !== null && result.kind !== "signed-out" && (
        <BoardFilterBar
          board={target.kind}
          filters={filters}
          onChange={changeFilters}
          options={options}
          open={filtersOpen}
          onToggle={() => setFiltersOpen((open) => !open)}
          fieldNames={fields.fieldNames}
        >
          {fields.controls}
        </BoardFilterBar>
      )}
      <p role="status">{notice}</p>
      {hidden !== null && (
        <p className="saved-link">
          <Link to={taskPath(hidden.id)} navigate={openTask} state={returnTo}>
            Open {hidden.display_id}
          </Link>
        </p>
      )}
      {alert !== "" && <p role="alert">{alert}</p>}
      {/* The form stays mounted while a refresh fails, so a pending create keeps its text. */}
      {writer && formOpen && (
        <TaskForm
          {...(target.kind === "project" ? { projectId: target.id } : { teamId: target.id, refresh: formRefresh, onBoardDenied: board.deny })}
          csrfToken={me.csrf_token}
          run={board.guarded}
          onCreated={onCreated}
          onCancel={() => setFormOpen(false)}
          onSignedOut={onSignedOut}
        />
      )}
      {writer && (
        <BoardSelectMode bulk={bulk} target={target} shown={shown !== null} run={board.guarded} onSignedOut={onSignedOut} />
      )}
      {/* Packet 099 (CF-01, CF-06): the project fields, for the owner and administrators only. */}
      {fieldAuthority && result?.kind === "ok" && (
        <ProjectFields projectId={target.id} me={me} onSignedOut={onSignedOut} />
      )}
      {shown !== null && (
        <BoardColumns
          shown={shown}
          select={writer && bulk.selection.active ? bulk.selection : undefined}
          narrow={narrow ? { chosen: column, onChoose: chooseColumn } : null}
          busy={busy}
          working={working}
          pendingId={board.pending}
          onCancel={(reason) => report(reason, "")}
          onDragState={dragState}
          onMove={
            writer
              ? (card, status, drop) => {
                  keepCardFocus(card.id);
                  void board.move(card, status, drop);
                  refreshOptions();
                }
              : undefined
          }
          // Packet 079 (I3-03): drag and the reorder controls on both boards.
          onReorder={
            // KX-11: only on cards loaded in manual order, and not while a sort is chosen
            writer && !isSorted(order) && !isSorted(shown.order)
              ? (card, placement, where) => {
                  keepCardFocus(card.id);
                  void board.reorder(card, placement, where);
                }
              : undefined
          }
          onLoadMore={(status) => void board.loadMore(status)}
          onDoneScope={setDone}
          navigate={openTask}
          returnTo={returnTo}
        />
      )}
    </section>
  );
}

// Packet 109: an address with a `cf.` name or value that the board does not read loses it at once,
// with a notice, so the address and the board agree. Round 2: a `cf.` sort that the board does not
// read gives the manual order with the sort notice.
function useUnreadAddress(
  order: BoardOrder,
  filters: BoardFilters,
  report: (notice: string, alert: string) => void,
) {
  const first = useRef({ order, filters, report });
  useEffect(() => {
    const search = window.location.search;
    const notices = [
      ...(hasUnreadFieldParams(search) ? [ADDRESS_FILTER_REMOVED] : []),
      ...(hasUnreadFieldSort(search) ? [SORT_RESET] : []),
    ];
    if (notices.length > 0) {
      replaceQuery(pageQuery(first.current.order, first.current.filters));
      first.current.report(notices.join(" "), "");
    }
  }, []);
}

// Packet 079 (KX-07): after the first load of a return applied the loaded counts, the page
// scrolls the anchor card back to its place, or to the stored offset.
function useScrollRestore(restored: number, position: BoardPosition | null) {
  useLayoutEffect(() => {
    if (restored === 1 && position !== null) {
      restoreScroll(position);
    }
  }, [restored, position]);
}

// Packet 076 round 2: the team board keeps its filters inside its current choices. An unknown
// filter reference loads the choices again. A chosen project or person that the loaded choices do
// not hold leaves the filter, so no removed name stays in the filter or its summary.
function useTeamFilterUpkeep(
  team: boolean,
  filters: BoardFilters,
  options: FilterOptions,
  result: ApiResult<BoardView> | null,
  change: (next: BoardFilters) => void,
  refresh: () => void,
  guarded: <T>(call: () => Promise<T>) => Promise<T | null>,
  onSignedOut: OnSignedOut,
) {
  // Round 6: the refusal answer itself, not a flag. Two refusals in a row are two answers, so each
  // one reloads the choices and checks the unlisted projects again.
  const refusal = team && result?.kind === "invalid-reference" ? result : null;
  const unknownReference = refusal !== null;
  useEffect(() => {
    if (refusal !== null) {
      refresh();
    }
  }, [refusal, refresh]);
  // Round 3: the IDs that an earlier choices answer offered. A value leaves the filter only when
  // a later answer dropped a value that it offered, or when the server refused it.
  // Round 4: a refusal (`invalid_reference`) does not say which value it refuses. So on a refusal:
  // - a person who is no people choice leaves. The API refuses every person outside the choices.
  // - a project that no answer listed is checked with the project read. A `403` or `404` is a
  //   refusal of that project and removes it. A readable project with no task here stays.
  const offered = useRef(new Set<string>());
  // Round 5: "failed" marks a project read that failed for another reason. It keeps the filter and
  // waits for the next refusal, so a failing read never repeats by itself. Round 6: Refresh and a
  // window focus reload the board, and a refusal in that answer checks again.
  const verdicts = useRef(new Map<string, Verdict>());
  const [checks, setChecks] = useState(0);
  // Round 3: a window focus reloads the cards (useBoard), so it reloads the choices too.
  useEffect(() => {
    if (!team) {
      return undefined;
    }
    window.addEventListener("focus", refresh);
    return () => window.removeEventListener("focus", refresh);
  }, [team, refresh]);
  const latest = useRef({ change, guarded, onSignedOut });
  latest.current = { change, guarded, onSignedOut };
  useEffect(() => {
    if (refusal === null) {
      return;
    }
    // Each refusal checks again, as access can change in between. A read in flight stays and
    // decides for this refusal, so no project is read twice at once.
    for (const [id, verdict] of verdicts.current) {
      if (verdict !== "pending") {
        verdicts.current.delete(id);
      }
    }
  }, [refusal]);
  useEffect(() => {
    if (!team) {
      return;
    }
    const verdict = (id: string) => verdicts.current.get(id);
    const next = keptFilters(filters, options, offered.current, unknownReference, verdict);
    for (const item of [...(options.projects ?? []), ...(options.people ?? [])]) {
      offered.current.add(item.id);
    }
    if (next !== null) {
      latest.current.change(next);
    }
    if (!unknownReference || options.projects === null) {
      return;
    }
    const listed = new Set(options.projects.map((project) => project.id));
    const unchecked = (filters.projects ?? []).filter(
      (id) => !listed.has(id) && !offered.current.has(id) && verdict(id) === undefined,
    );
    for (const id of unchecked) {
      verdicts.current.set(id, "pending");
      void latest.current.guarded(() => getProject(id, "background")).then((answer) => {
        if (answer === null) {
          verdicts.current.delete(id); // the board closed or its access changed
          return;
        }
        if (answer.kind === "signed-out") {
          latest.current.onSignedOut(answer.reason);
          return;
        }
        if (answer.kind === "ok") {
          verdicts.current.set(id, "readable");
        } else if (answer.kind === "not-found" || answer.kind === "forbidden") {
          verdicts.current.set(id, "gone");
        } else {
          verdicts.current.set(id, "failed"); // says nothing about the project: the filter stays
        }
        setChecks((count) => count + 1);
      });
    }
  }, [team, filters, options, unknownReference, refusal, checks]);
}

type Verdict = "readable" | "gone" | "pending" | "failed";

// The filters without the projects and people that leave by the rule above, or null when nothing
// leaves. A list that has not answered removes nothing.
function keptFilters(
  filters: BoardFilters,
  options: FilterOptions,
  offered: ReadonlySet<string>,
  refused: boolean,
  verdict: (id: string) => Verdict | undefined,
): BoardFilters | null {
  const listedIn = (id: string, listed: { id: string }[]) => listed.some((item) => item.id === id);
  const projectLeaves = (id: string) =>
    options.projects !== null &&
    !listedIn(id, options.projects) &&
    (offered.has(id) || verdict(id) === "gone");
  const personLeaves = (id: string) =>
    options.people !== null && !listedIn(id, options.people) && (offered.has(id) || refused);
  const projects = (filters.projects ?? []).filter((id) => !projectLeaves(id));
  const people = filters.people.filter((id) => !personLeaves(id));
  if (projects.length === (filters.projects ?? []).length && people.length === filters.people.length) {
    return null;
  }
  const assignment = filters.assignment === "people" && people.length === 0 ? "anyone" : filters.assignment;
  return { ...filters, projects, people, assignment };
}

// The answers that remove the columns and keep their own notice rule: a denial clears the notice
// (round 3 of packet 044), and a sign-out shows no board.
const DENIED: ReadonlySet<ApiResult<BoardView>["kind"]> = new Set([
  "forbidden",
  "not-found",
  "signed-out",
]);

// Packet 047 round 3 (AC10): a failed read removes the columns during a drag. The drag hook then
// ends the drag in its unmount cleanup and cannot say why. The board stays, so it shows the
// lost-drag notice. The failure alert stays, and the deferred load runs once (useBoard).
function useLostDragNotice(
  result: ApiResult<BoardView> | null,
  dragState: (active: boolean) => void,
  setNotice: (notice: string) => void,
): (active: boolean) => void {
  const active = useRef(false);
  const gone = useRef(false);
  gone.current = result !== null && result.kind !== "ok" && !DENIED.has(result.kind);
  return (next: boolean) => {
    if (!next && active.current && gone.current) {
      setNotice(LOST_DRAG);
    }
    active.current = next;
    dragState(next);
  };
}

// The create form opens in place of Create task. Focus goes to its title field, and back to
// Create task when the form closes (KX-09). Round 2: after a failed load, Create task is gone, so
// focus goes to Refresh. While a load runs, Refresh is disabled, so focus goes to the board
// heading. Focus never falls to the page body.
function useCreateFocus(formOpen: boolean, purging: { current: boolean }) {
  const createButton = useRef<HTMLButtonElement>(null);
  const refreshButton = useRef<HTMLButtonElement>(null);
  const wasOpen = useRef(false);
  // Round 3: the Create task button that got focus at the close. A failed reload can remove it.
  const held = useRef<HTMLButtonElement | null>(null);
  useEffect(() => {
    held.current = null;
    if (purging.current && !formOpen) {
      // Round 3 (finding 8): no focus move for a live purge (AC10).
      purging.current = false;
      wasOpen.current = false;
      return;
    }
    if (formOpen) {
      document.getElementById("task-title")?.focus();
    } else if (wasOpen.current && focusInFormOrBody()) {
      held.current = createButton.current;
      focusAfterForm([createButton.current, refreshButton.current]);
    }
    wasOpen.current = formOpen;
  }, [formOpen, purging]);
  // Round 3: when that button goes away with the focus, focus goes on to Refresh or the heading.
  // Focus that the user moved elsewhere stays.
  useEffect(() => {
    const button = held.current;
    if (button === null || button.isConnected) {
      return;
    }
    held.current = null;
    const active = document.activeElement;
    if (active === null || active === document.body || active === button) {
      focusAfterForm([refreshButton.current]);
    }
  });
  return { createButton, refreshButton };
}

// Round 4: the form has gone, so focus that was in it is now on the body. Focus that the user
// moved to another control during the save stays there.
function focusInFormOrBody(): boolean {
  const active = document.activeElement;
  return active === null || active === document.body;
}

// The first enabled button, or the board heading. Never the page body.
function focusAfterForm(buttons: (HTMLButtonElement | null)[]) {
  const target = buttons.find((button) => button !== null && !button.disabled);
  (target ?? document.getElementById("board-heading"))?.focus();
}

// Packet 105 (spec 063 items 1 and 3, KX-09): the focus after a Move to or a reorder by a card
// button. The button stays focusable during the write. A reorder moves the card in the column,
// and the browser drops the focus of a moved element, so the same button gets it back. A Move to
// removes the button with the card from its column. The focus then goes to the title link of the
// card in its new column. When the board does not show the card, the focus goes to the column
// selector of the narrow view, else to the board heading. Focus that the user moved stays.
// Packet 119: React can run the effect of the commit before the key press after the press, with
// the idle `busy` of that render. A keep acts only after a render that saw its write.
function useCardFocus(busy: boolean): (cardId: string) => void {
  const kept = useRef<{ element: HTMLElement; cardId: string; started: boolean } | null>(null);
  useEffect(() => {
    const keep = kept.current;
    if (keep === null) {
      return;
    }
    keep.started ||= busy;
    if (!keep.started) {
      return;
    }
    const active = document.activeElement;
    if (active !== null && active !== document.body) {
      if (!busy) {
        kept.current = null;
      }
      return;
    }
    const link = document.querySelector<HTMLElement>(`[data-card-id="${keep.cardId}"] .card-title a`);
    const target = keep.element.isConnected ? keep.element : link;
    if (target !== null) {
      target.focus();
    } else if (!busy) {
      (document.getElementById("board-column-choice") ?? document.getElementById("board-heading"))?.focus();
    }
    if (!busy) {
      kept.current = null;
    }
  });
  return useCallback((cardId: string) => {
    const active = document.activeElement;
    kept.current =
      active instanceof HTMLElement && active.closest(".card-tools") !== null
        ? { element: active, cardId, started: false }
        : null;
  }, []);
}

interface NarrowView {
  chosen: WorkflowState;
  onChoose: (status: WorkflowState) => void;
}

interface BoardColumnsProps {
  shown: BoardView;
  // KX-09: on a narrow viewport, the column selector and the one chosen column.
  narrow: NarrowView | null;
  busy: boolean;
  // Packet 029 round 2 (finding 7): background work. No drag starts, and the controls stay
  // focusable but ignore the action.
  working: boolean;
  onCancel: (reason: string) => void;
  onDragState: (active: boolean) => void;
  onMove?: (card: TaskCard, status: WorkflowState, drop?: Placement) => void;
  onReorder?: (card: TaskCard, placement: Placement, where: string) => void;
  onLoadMore: (status: WorkflowState) => void;
  onDoneScope: (scope: DoneScope) => void;
  navigate: Navigate;
  returnTo: ReturnState;
  // Packet 096: the selection of select mode, or absent.
  select?: Selection;
  // Packet 105 (KX-07): the card of the write that waits for its answer, or null.
  pendingId: string | null;
}

// KX-01: the four columns in the order of the server answer (To Do, In Progress, Blocked, Done).
// KX-09: a narrow viewport shows the selector and only the chosen column, never four squeezed.
function BoardColumns(props: BoardColumnsProps) {
  const { shown, busy, working, onMove, onReorder, onLoadMore, onDoneScope, navigate, returnTo } =
    props;
  const columns: Column[] = shown.board.columns;
  const { onCancel, onDragState, narrow } = props;
  const visible =
    narrow === null ? columns : columns.filter((column) => column.status === narrow.chosen);
  // Round 2: a layout change or a load that removes the dragged card ends the drag.
  const view = { visible, layout: narrow === null ? "wide" : `narrow:${narrow.chosen}` };
  const drag = useBoardDrag(columns, { onMove, onReorder, onCancel, onDragState }, working, view);
  // Packet 091: one stable handler object, so a live reload renders only the changed cards.
  const select = props.select;
  const onSelect = select?.toggle;
  const actions = useCardActions({ columns, drag, onMove, onReorder, navigate, returnTo, onSelect });
  const columnSelect: ColumnSelect | undefined =
    select === undefined ? undefined : { ids: select.ids, full: select.full };
  const filtered = isFiltered(shown.filters);
  const doneWindow: DoneWindow = shown.board.done_window;
  const cardFields = useStableCardFields(shown.board.card_fields);
  return (
    <>
      {narrow !== null && (
        <ColumnSelector columns={columns} chosen={narrow.chosen} onChoose={narrow.onChoose} />
      )}
      <div className={narrow === null ? "board" : "board board-narrow"}>
        {visible.map((column) => (
          <BoardColumn
            key={column.status}
            column={column}
            filtered={filtered}
            moving={busy}
            held={working && !busy}
            onMove={onMove}
            onReorder={onReorder}
            drag={drag}
            loadingMore={busy}
            onLoadMore={() => onLoadMore(column.status)}
            actions={actions}
            select={columnSelect}
            cardFields={cardFields}
            pendingId={props.pendingId}
            footer={
              column.status === "done" && (
                <DoneWindowNote window={doneWindow} onChange={onDoneScope} />
              )
            }
          />
        ))}
      </div>
    </>
  );
}

// Packet 100 (packet 091 paint speed): the card fields keep one list object while their content
// stays the same, so the memoised cards do not render again for a new board answer.
const NO_CARD_FIELDS: CardField[] = [];

function useStableCardFields(fields: CardField[] | undefined): CardField[] {
  const next = fields ?? NO_CARD_FIELDS;
  const [kept, setKept] = useState(next);
  if (kept !== next && JSON.stringify(kept) !== JSON.stringify(next)) {
    setKept(next);
    return next;
  }
  return kept;
}

// KX-01: the page title and the scope label. KX-09: a failed load and denied access give
// different messages.
interface BoardHeaderProps {
  result: ApiResult<BoardView>;
  kind: BoardTarget["kind"];
  navigate: Navigate;
}

function BoardHeader({ result, kind, navigate }: BoardHeaderProps) {
  if (result.kind === "signed-out") {
    return null;
  }
  if (result.kind === "ok") {
    const board = result.data.board;
    return (
      <>
        <h2 id="board-heading" tabIndex={-1}>
          {"project" in board
            ? `${board.project.name} (${board.project.display_id})`
            : `${board.team.name} team board`}
        </h2>
        <p>Work you can access</p>
        {"project" in board && board.project.archived === true && (
          <ArchivedBoardNotice projectId={board.project.id} navigate={navigate} />
        )}
      </>
    );
  }
  const messages: Partial<Record<ApiResult<BoardView>["kind"], string>> = {
    forbidden: "You do not have access to this board.",
    // Packet 076 (AC-02, AT-41): a missing team, a nonmember and a Portfolio viewer get the same
    // answer from the team board API, so they get the same message.
    "not-found": kind === "project" ? "This project was not found." : "This team board was not found.",
    // Packet 024: a team or a person in the filter is not available (any more).
    "invalid-reference": "A filter is not available. Clear filters to see the board.",
  };
  const message = messages[result.kind] ?? "The board could not be loaded. Try Refresh.";
  return (
    <>
      <h2 id="board-heading" tabIndex={-1}>Board</h2>
      <p role="alert">{message}</p>
    </>
  );
}

// Packet 167 (D-06, spec 147 section e): an active board uses Unarchived only, so the board of an
// archived project has empty columns. The notice says why and links to the project page.
function ArchivedBoardNotice({ projectId, navigate }: { projectId: string; navigate: Navigate }) {
  return (
    <p className="font-semibold">
      Project archived. Its tasks are not on the board.{" "}
      <Link to={projectOverviewPath(projectId)} navigate={navigate}>
        Open the project page
      </Link>
    </p>
  );
}
