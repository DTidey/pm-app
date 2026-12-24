// Packet 013: one board column with its cards (KX-01, KX-02, KX-04) and Move to (KX-08).
// Packet 017: drag within the column, the non-drag reorder actions (KX-10) and Load more (KX-04).
// Packet 019: the title opens the task, and the card lists its assignees (KX-02).
// Packet 044: the board owns the drag (boardDrag.ts), so a card can drop in another column.
// Packet 076: a team board card names its project or "Operational" (KX-02).
// Packet 091: each card is a memoised BoardCard with the stable handlers of the board.
import type { ReactNode } from "react";

import { Button } from "@/components/ui/button";

import type { BoardColumn as Column, CardField, Placement, TaskCard } from "./boardApi";
import { BoardCard } from "./BoardCard";
import type { CardActions } from "./boardCardActions";
import type { BoardDrag } from "./boardDrag";
import { WORKFLOW_LABELS, type WorkflowState } from "./labels";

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
  // Packet 091: the card handlers of the board (boardCardActions.ts). The title link opens the
  // task page with the return state of the board (packet 019, KX-07).
  actions: CardActions;
  // Packet 096 (BK-01): the select mode of the board, or absent.
  select?: ColumnSelect;
  // Packet 100 (CF-06): the fields on the cards, one stable list for the board.
  cardFields?: CardField[];
  // Packet 105 (KX-07): the card of the write that waits for its answer, or null.
  pendingId?: string | null;
}

const NO_CARD_FIELDS: CardField[] = [];

export interface ColumnSelect {
  ids: ReadonlySet<string>;
  full: boolean;
}

// The memoised cards of one column (packet 091), with their select mode flags (packet 096).
function CardList(props: BoardColumnProps & { held: boolean; complete: boolean }) {
  const { column, onMove, onReorder, moving, held, complete, actions, drag, select } = props;
  return (
    <ul className="cards" role="list">
      {column.items.map((card, index) => {
        const selected = select?.ids.has(card.id) ?? false;
        return (
          <BoardCard
            key={card.id}
            card={card}
            first={index === 0}
            last={index === column.items.length - 1}
            complete={complete}
            canMove={onMove !== undefined}
            canReorder={onReorder !== undefined}
            moving={moving}
            held={held}
            pending={card.id === props.pendingId}
            draggable={drag.card(column, index).draggable === true}
            dragging={drag.dragging === card.id}
            actions={actions}
            selecting={select !== undefined}
            selected={selected}
            selectDisabled={(select?.full ?? false) && !selected}
            cardFields={props.cardFields ?? NO_CARD_FIELDS}
          />
        );
      })}
    </ul>
  );
}

export function BoardColumn(props: BoardColumnProps) {
  const { column, filtered, onLoadMore, loadingMore, footer, drag } = props;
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
        <CardList {...props} held={held} complete={complete} />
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
