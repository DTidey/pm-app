// Packet 091: one board card, memoised. A live column reload renders again only the cards whose
// data or flags changed, not every card of the board (packet 091 log). The handlers come from one
// stable `CardActions` object (boardCardActions.ts), so they never make a card render again.
// Packet 013 to 079 built the card in BoardColumn.tsx. Its content and controls are unchanged.
// Packet 100 (CF-06, KX-02): the card also shows the filled values of the fields that the board
// shows on cards (`card_fields`, packet 102), as plain text. `cardFields` is one stable list for
// the whole board, so a live reload still renders only the changed cards (packet 091).
import { type DragEvent, memo } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";

import type { CardField, TaskCard } from "./boardApi";
import type { CardActions } from "./boardCardActions";
import { displayValue } from "./customFields";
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
  // Packet 105 (KX-07, UX-01): a Move to, a drop or a reorder of this card waits for its answer.
  pending: boolean;
  draggable: boolean;
  dragging: boolean;
  actions: CardActions;
  // Packet 096 (BK-01): select mode. `selectDisabled`: 100 cards are selected, not this one.
  selecting: boolean;
  selected: boolean;
  selectDisabled: boolean;
  // Packet 100: the fields that the board shows on cards, in their order.
  cardFields: CardField[];
}

export const BoardCard = memo(function BoardCard(props: BoardCardProps) {
  const { card, first, last, complete, canMove, canReorder, moving, held, actions } = props;
  return (
    <li
      // Packet 079 (KX-07): the anchor of the usable position (boardPosition.ts)
      data-card-id={card.id}
      className={["card", props.dragging && "dragging", props.pending && "pending"].filter(Boolean).join(" ")}
      aria-busy={props.pending || undefined}
      draggable={props.draggable || undefined}
      onDragStart={(event: DragEvent<HTMLLIElement>) => actions.dragStart(card.id, event)}
      onDragOver={(event: DragEvent<HTMLLIElement>) => actions.dragOver(card.id, event)}
      onDrop={(event: DragEvent<HTMLLIElement>) => actions.drop(card.id, event)}
      onDragEnd={() => actions.dragEnd(card.id)}
    >
      {props.selecting && <CardSelect {...props} />}
      <p className="card-id">{card.display_id}</p>
      {props.pending && (
        // Packet 105: the visible pending state. It is not a saved confirmation (UX-01 C).
        <Badge variant="pending" className="card-pending">
          Saving.
        </Badge>
      )}
      <p className="card-title">
        <Link to={taskPath(card.id)} navigate={actions.openTask}>
          {card.title}
        </Link>
      </p>
      <CardFacts card={card} />
      <CardFieldValues card={card} fields={props.cardFields} />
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

// Packet 096 (BK-01): the labelled native checkbox of select mode.
function CardSelect({ card, selected, selectDisabled, actions }: BoardCardProps) {
  return (
    <Checkbox
      className="card-select"
      aria-label={`Select ${card.display_id}`}
      checked={selected}
      disabled={selectDisabled}
      onChange={() => actions.select(card.id)}
    />
  );
}

// The project or "Operational" (KX-02), the team, the assignees and the handover flag.
function CardFacts({ card }: { card: TaskCard }) {
  return (
    <>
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
      {card.needs_active_assignee && (
        // Packet 096 (ON-03, DEC-52.9): no stored assignee is currently eligible.
        <p className="card-flag">Needs an active assignee</p>
      )}
    </>
  );
}

// Packet 100 (CF-06): each card field with a value, by key. A value of a key that the board does
// not show is absent. An empty value shows nothing, so the card stays compact.
function CardFieldValues({ card, fields }: { card: TaskCard; fields: CardField[] }) {
  const values = new Map((card.card_values ?? []).map((item) => [item.key, item]));
  const shown = fields.flatMap((field) => {
    const item = values.get(field.key);
    const text = item === undefined ? null : displayValue(field, item.value, item.people);
    return text === null ? [] : [{ field, text }];
  });
  if (shown.length === 0) {
    return null;
  }
  return (
    <dl className="card-fields">
      {shown.map(({ field, text }) => (
        <div key={field.key}>
          <dt>{field.label}</dt>
          <dd>{text}</dd>
        </div>
      ))}
    </dl>
  );
}

interface MoveToProps {
  card: TaskCard;
  onMove: (card: TaskCard, status: WorkflowState) => void;
  moving: boolean;
  held: boolean;
}

// The labelled non-drag Move to control: one button for each other state (04 section 6).
// Packet 105 (spec 063 item 1): a running board request makes the buttons inactive, not disabled,
// so the focused button keeps the focus (as packet 029 does for background work).
function MoveTo({ card, onMove, moving, held }: MoveToProps) {
  const groupLabel = `Move ${card.display_id} to`;
  const inactive = moving || held;
  return (
    <div className="move-to" role="group" aria-label={groupLabel}>
      <span aria-hidden="true">Move to:</span>
      {WORKFLOW_STATES.filter((state) => state !== card.status).map((state) => (
        <Button
          variant="ghost"
          size="xs"
          key={state}
          type="button"
          aria-disabled={inactive || undefined}
          onClick={() => {
            if (!inactive) {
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
