// Packet 017: the non-drag reorder actions of a card (KX-10, WCAG 2.5.7). Real buttons, so they
// work by keyboard (Tab, then Enter or Space) and by a simple tap.
// Packet 105 (spec 063 item 1): a running board request also keeps the buttons focusable. They
// are inactive (aria-disabled) and ignore an action, so the focused button keeps the focus.
import { Button } from "@/components/ui/button";

import type { TaskCard } from "./boardApi";
import type { ReorderAction } from "./placement";

interface ReorderControlsProps {
  card: TaskCard;
  first: boolean;
  last: boolean;
  // The last loaded card of a column with more cards can still move to the bottom.
  complete: boolean;
  busy: boolean;
  // Packet 029 round 2 (finding 7): background work keeps the buttons focusable. The action waits.
  held?: boolean;
  onAction: (action: ReorderAction) => void;
}

const ACTIONS: { action: ReorderAction; text: string; name: string }[] = [
  { action: "up", text: "Up", name: "up" },
  { action: "down", text: "Down", name: "down" },
  { action: "top", text: "Top", name: "to top" },
  { action: "bottom", text: "Bottom", name: "to bottom" },
];

export function ReorderControls(props: ReorderControlsProps) {
  const { card, first, last, complete, busy, held = false, onAction } = props;
  const inactive = busy || held;
  const cannot: Record<ReorderAction, boolean> = {
    up: first,
    down: last,
    top: first,
    bottom: last && complete,
  };
  return (
    <div className="reorder" role="group" aria-label={`Reorder ${card.display_id}`}>
      <span aria-hidden="true">Order:</span>
      {ACTIONS.map(({ action, text, name }) => (
        <Button
          variant="ghost"
          size="xs"
          key={action}
          type="button"
          aria-label={`Move ${card.display_id} ${name}`}
          aria-disabled={inactive || cannot[action] || undefined}
          onClick={() => {
            // Round 3 (finding 8): a position that the card cannot take is inactive but keeps the
            // focus, so a live reorder that makes the card first does not drop the focus.
            if (!inactive && !cannot[action]) {
              onAction(action);
            }
          }}
        >
          {text}
        </Button>
      ))}
    </div>
  );
}
