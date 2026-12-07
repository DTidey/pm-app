// Packet 013: one board column with its cards (KX-01, KX-02, KX-04) and Move to (KX-08).
// Packet 017: drag within the column, the non-drag reorder actions (KX-10) and Load more (KX-04).
// Packet 019: the title opens the task, and the card lists its assignees (KX-02).
import { type DragEvent, type ReactNode, useState } from "react";

import type { BoardColumn as Column, Placement, TaskCard } from "./boardApi";
import { WORKFLOW_LABELS, WORKFLOW_STATES, type WorkflowState } from "./labels";
import { Link } from "./Link";
import { type ReorderAction, actionPlacement, dropPlacement } from "./placement";
import { ReorderControls } from "./ReorderControls";
import { type BoardReturn, type Navigate, taskPath } from "./route";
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
  // Absent for a Portfolio viewer and while a sort is active (KX-11): no drag, no reorder.
  onReorder?: (card: TaskCard, placement: Placement, where: string) => void;
  onLoadMore: () => void;
  loadingMore: boolean;
  moving: boolean;
  footer?: ReactNode;
  // Packet 019: the title link opens the task page. The history state brings the user back to
  // the board with its sort (KX-07).
  navigate: Navigate;
  returnTo: BoardReturn;
}

export function BoardColumn(props: BoardColumnProps) {
  const { column, filtered, onMove, onReorder, onLoadMore, loadingMore, moving, footer } = props;
  const { navigate, returnTo } = props;
  const label = WORKFLOW_LABELS[column.status];
  const headingId = `column-${column.status}`;
  const drag = useDrag(column.items, onReorder, moving);
  const complete = column.next_cursor === null;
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
        <p>{filtered ? "No tasks match the filters." : "No tasks."}</p>
      ) : (
        <ul className="cards">
          {column.items.map((card, index) => (
            <li
              key={card.id}
              className={drag.dragging === card.id ? "card dragging" : "card"}
              {...drag.handlers(card, index)}
            >
              <p className="card-id">{card.display_id}</p>
              <p className="card-title">
                <Link to={taskPath(card.id)} navigate={navigate} state={returnTo}>
                  {card.title}
                </Link>
              </p>
              <p className="card-team">Team: {card.team.name}</p>
              <p className="card-assignees">
                {card.assignees.length === 0
                  ? "Unassigned"
                  : `Assignees: ${card.assignees.map(personName).join(", ")}`}
              </p>
              {onMove !== undefined && <MoveTo card={card} onMove={onMove} moving={moving} />}
              {onReorder !== undefined && (
                <ReorderControls
                  card={card}
                  first={index === 0}
                  last={index === column.items.length - 1}
                  complete={complete}
                  busy={moving}
                  onAction={(action) => {
                    const placement = actionPlacement(column.items, index, action);
                    if (placement !== null) {
                      onReorder(card, placement, ANNOUNCED[action]);
                    }
                  }}
                />
              )}
            </li>
          ))}
        </ul>
      )}
      {!complete && (
        <button
          type="button"
          className="load-more"
          aria-label={`Load more in ${label}`}
          disabled={loadingMore}
          onClick={onLoadMore}
        >
          Load more
        </button>
      )}
    </section>
  );
}

// KX-10: drag a card onto another card of the same column. A drop in another column does
// nothing, because only this column knows the dragged card.
function useDrag(
  items: TaskCard[],
  onReorder: BoardColumnProps["onReorder"],
  moving: boolean,
) {
  const [dragging, setDragging] = useState<string | null>(null);
  const handlers = (card: TaskCard, index: number) => {
    if (onReorder === undefined || moving) {
      return {};
    }
    return {
      draggable: true,
      onDragStart: (event: DragEvent<HTMLLIElement>) => {
        setDragging(card.id);
        // Firefox starts a drag only with data. The ID is a server ID, not user text.
        event.dataTransfer?.setData("text/plain", card.id);
        if (event.dataTransfer) {
          event.dataTransfer.effectAllowed = "move";
        }
      },
      onDragOver: (event: DragEvent<HTMLLIElement>) => {
        if (dragging !== null) {
          event.preventDefault(); // allows the drop
        }
      },
      onDrop: (event: DragEvent<HTMLLIElement>) => {
        event.preventDefault();
        const from = items.findIndex((item) => item.id === dragging);
        setDragging(null);
        const placement = dropPlacement(items, from, index);
        if (placement !== null) {
          onReorder(items[from], placement, "to a new place");
        }
      },
      onDragEnd: () => setDragging(null),
    };
  };
  return { dragging, handlers };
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
