// Packet 013: one board column with its cards (KX-01, KX-02, KX-04) and Move to (KX-08).
import type { ReactNode } from "react";

import type { BoardColumn as Column, TaskCard } from "./boardApi";
import { WORKFLOW_LABELS, WORKFLOW_STATES, type WorkflowState } from "./labels";

interface BoardColumnProps {
  column: Column;
  // Absent for a Portfolio viewer: no Move to control.
  onMove?: (card: TaskCard, status: WorkflowState) => void;
  moving: boolean;
  footer?: ReactNode;
}

export function BoardColumn({ column, onMove, moving, footer }: BoardColumnProps) {
  const label = WORKFLOW_LABELS[column.status];
  const headingId = `column-${column.status}`;
  return (
    <section className="board-column" aria-labelledby={headingId}>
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
        <p>No tasks.</p>
      ) : (
        <ul className="cards">
          {column.items.map((card) => (
            <li key={card.id} className="card">
              <p className="card-id">{card.display_id}</p>
              <p className="card-title">{card.title}</p>
              <p className="card-team">Team: {card.team.name}</p>
              {onMove !== undefined && <MoveTo card={card} onMove={onMove} moving={moving} />}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

interface MoveToProps {
  card: TaskCard;
  onMove: (card: TaskCard, status: WorkflowState) => void;
  moving: boolean;
}

// The labelled non-drag Move to control: one button for each other state (04 section 6).
function MoveTo({ card, onMove, moving }: MoveToProps) {
  const groupLabel = `Move ${card.display_id} to`;
  return (
    <div className="move-to" role="group" aria-label={groupLabel}>
      <span aria-hidden="true">Move to:</span>
      {WORKFLOW_STATES.filter((state) => state !== card.status).map((state) => (
        <button key={state} type="button" disabled={moving} onClick={() => onMove(card, state)}>
          {WORKFLOW_LABELS[state]}
        </button>
      ))}
    </div>
  );
}
