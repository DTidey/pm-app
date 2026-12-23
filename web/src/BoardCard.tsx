// Packet 091: one board card, memoised. A live column reload renders again only the cards whose
// data or flags changed, not every card of the board (packet 091 log). The handlers come from one
// stable `CardActions` object (boardCardActions.ts), so they never make a card render again.
// Packet 013 to 079 built the card in BoardColumn.tsx. Its content and controls are unchanged.
import { type DragEvent, memo } from "react";

import { Button } from "@/components/ui/button";

import type { TaskCard } from "./boardApi";
import type { CardActions } from "./boardCardActions";
import { WORKFLOW_LABELS, WORKFLOW_STATES, type WorkflowState } from "./labels";
import { Link } from "./Link";
import { ReorderControls } from "./ReorderControls";
import { taskPath } from "./route";
import { personName } from "./taskApi";

interface BoardCardProps {
  card: TaskCard;
  first: boolean;
  last: boolean;
  // The column has no further page (KX-04).
  complete: boolean;
  // Absent controls: a Portfolio viewer has no Move to, and a sort has no reorder (KX-11).
  canMove: boolean;
  canReorder: boolean;
  moving: boolean;
  held: boolean;
  draggable: boolean;
  dragging: boolean;
  actions: CardActions;
}

export const BoardCard = memo(function BoardCard(props: BoardCardProps) {
  const { card, first, last, complete, canMove, canReorder, moving, held, actions } = props;
  return (
    <li
      // Packet 079 (KX-07): the anchor of the usable position (boardPosition.ts)
      data-card-id={card.id}
      className={props.dragging ? "card dragging" : "card"}
      draggable={props.draggable || undefined}
      onDragStart={(event: DragEvent<HTMLLIElement>) => actions.dragStart(card.id, event)}
      onDragOver={(event: DragEvent<HTMLLIElement>) => actions.dragOver(card.id, event)}
      onDrop={(event: DragEvent<HTMLLIElement>) => actions.drop(card.id, event)}
      onDragEnd={() => actions.dragEnd(card.id)}
    >
      <p className="card-id">{card.display_id}</p>
      <p className="card-title">
        <Link to={taskPath(card.id)} navigate={actions.openTask}>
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
      {(canMove || canReorder) && (
        // Packet 064: shown on hover and on focus within the card on a wide screen with
        // hover, always otherwise (index.css). Opacity only, so the buttons stay in the
        // Tab order.
        <div className="card-tools">
          {canMove && <MoveTo card={card} onMove={actions.move} moving={moving} held={held} />}
          {canReorder && (
            <ReorderControls
              card={card}
              first={first}
              last={last}
              complete={complete}
              busy={moving}
              held={held}
              onAction={(action) => actions.reorder(card.id, action)}
            />
          )}
        </div>
      )}
    </li>
  );
});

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
