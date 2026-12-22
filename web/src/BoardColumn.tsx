// Packet 013: one board column with its cards (KX-01, KX-02, KX-04) and Move to (KX-08).
// Packet 017: drag within the column, the non-drag reorder actions (KX-10) and Load more (KX-04).
// Packet 019: the title opens the task, and the card lists its assignees (KX-02).
// Packet 044: the board owns the drag (boardDrag.ts), so a card can drop in another column.
// Packet 076: a team board card names its project or "Operational" (KX-02).
import type { ReactNode } from "react";

import { Button } from "@/components/ui/button";

import type { BoardColumn as Column, Placement, TaskCard } from "./boardApi";
import type { BoardDrag } from "./boardDrag";
import { WORKFLOW_LABELS, WORKFLOW_STATES, type WorkflowState } from "./labels";
import { Link } from "./Link";
import { type ReorderAction, actionPlacement } from "./placement";
import { ReorderControls } from "./ReorderControls";
import { type Navigate, type ReturnState, taskPath } from "./route";
import { personName } from "./taskApi";

const ANNOUNCED: Record<ReorderAction, string> = {
  up: "up",
  down: "down",
  top: "to the top",
  bottom: "to the bottom",
};

interface BoardColumnProps {
  column: Column;
  // Packet 024 (KX-09): a filtered empty column says that no card matches.
  filtered?: boolean;
  // Absent for a Portfolio viewer: no Move to control.
  onMove?: (card: TaskCard, status: WorkflowState) => void;
  // Absent for a Portfolio viewer and while a sort is active (KX-11): no reorder actions.
  onReorder?: (card: TaskCard, placement: Placement, where: string) => void;
  // Packet 044: the drag handlers of the whole board.
  drag: BoardDrag;
  onLoadMore: () => void;
  loadingMore: boolean;
  moving: boolean;
  // Packet 029 round 2 (finding 7): background work (a live reload, a focus load). The controls
  // stay focusable, so the focus stays, and each handler ignores the action until the work ends.
  held?: boolean;
  footer?: ReactNode;
  // Packet 019: the title link opens the task page. The history state brings the user back to
  // the board with its sort (KX-07).
  navigate: Navigate;
  returnTo: ReturnState;
}

export function BoardColumn(props: BoardColumnProps) {
  const { column, filtered, onMove, onReorder, onLoadMore, loadingMore, moving, footer } = props;
  const { navigate, returnTo, drag } = props;
  const held = props.held ?? false;
  const label = WORKFLOW_LABELS[column.status];
  const headingId = `column-${column.status}`;
  const complete = column.next_cursor === null;
  return (
    <section className="board-column" aria-labelledby={headingId} {...drag.column(column)}>
      <h3 id={headingId}>
        {label} ({column.total})
      </h3>
      {footer}
      {column.items.length < column.total && (
        <p>
          {column.items.length} of {column.total} shown
        </p>
      )}
      {column.items.length === 0 ? (
        <p>{filtered ? "No tasks match the filters." : "No tasks."}</p>
      ) : (
        <ul className="cards" role="list">
          {column.items.map((card, index) => (
            <li
              key={card.id}
              // Packet 079 (KX-07): the anchor of the usable position (boardPosition.ts)
              data-card-id={card.id}
              className={drag.dragging === card.id ? "card dragging" : "card"}
              {...drag.card(column, index)}
            >
              <p className="card-id">{card.display_id}</p>
              <p className="card-title">
                <Link to={taskPath(card.id)} navigate={navigate} state={returnTo}>
                  {card.title}
                </Link>
              </p>
              {card.project !== undefined && (
                <p className="card-project">
                  {card.project === null
                    ? "Operational"
                    : `Project: ${card.project.name} (${card.project.display_id})`}
                </p>
              )}
              <p className="card-team">Team: {card.team.name}</p>
              <p className="card-assignees">
                {card.assignees.length === 0
                  ? "Unassigned"
                  : `Assignees: ${card.assignees.map(personName).join(", ")}`}
              </p>
              {(onMove !== undefined || onReorder !== undefined) && (
                // Packet 064: shown on hover and on focus within the card on a wide screen with
                // hover, always otherwise (index.css). Opacity only, so the buttons stay in the
                // Tab order.
                <div className="card-tools">
                  {onMove !== undefined && (
                    <MoveTo card={card} onMove={onMove} moving={moving} held={held} />
                  )}
                  {onReorder !== undefined && (
                    <ReorderControls
                      card={card}
                      first={index === 0}
                      last={index === column.items.length - 1}
                      complete={complete}
                      busy={moving}
                      held={held}
                      onAction={(action) => {
                        const placement = actionPlacement(column.items, index, action);
                        if (placement !== null) {
                          onReorder(card, placement, ANNOUNCED[action]);
                        }
                      }}
                    />
                  )}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
      {!complete && (
        <Button
          variant="outline"
          size="sm"
          type="button"
          className="load-more"
          aria-label={`Load more in ${label}`}
          disabled={loadingMore}
          aria-disabled={held || undefined}
          onClick={() => {
            if (!held) {
              onLoadMore();
            }
          }}
        >
          Load more
        </Button>
      )}
    </section>
  );
}

interface MoveToProps {
  card: TaskCard;
  onMove: (card: TaskCard, status: WorkflowState) => void;
  moving: boolean;
  held: boolean;
}

// The labelled non-drag Move to control: one button for each other state (04 section 6).
function MoveTo({ card, onMove, moving, held }: MoveToProps) {
  const groupLabel = `Move ${card.display_id} to`;
  return (
    <div className="move-to" role="group" aria-label={groupLabel}>
      <span aria-hidden="true">Move to:</span>
      {WORKFLOW_STATES.filter((state) => state !== card.status).map((state) => (
        <Button
          variant="ghost"
          size="xs"
          key={state}
          type="button"
          disabled={moving}
          aria-disabled={held || undefined}
          onClick={() => {
            if (!held) {
              onMove(card, state);
            }
          }}
        >
          {WORKFLOW_LABELS[state]}
        </Button>
      ))}
    </div>
  );
}
