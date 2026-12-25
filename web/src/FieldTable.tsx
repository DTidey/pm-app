// Packet 099: the fields of one tier and state, with label, key, type, state and flags. Each row
// names its actions, so a screen reader user hears which field a button changes.
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

import type { FieldActionKind } from "./FieldActionDialog";
import { changeActive, changeStatus, flagNames, typeSummary } from "./fieldLabels";
import type { FieldDefinition } from "./fieldsApi";
import { TableScroll } from "./TableScroll";

export interface FieldTableProps {
  label: string;
  fields: FieldDefinition[];
  cardKeys: ReadonlySet<string> | null;
  busy: boolean;
  canPromote: boolean;
  onEdit: (field: FieldDefinition) => void;
  onAction: (kind: FieldActionKind, field: FieldDefinition, trigger: HTMLElement) => void;
}

export function FieldTable(props: FieldTableProps) {
  const { label, fields, cardKeys } = props;
  return (
    <TableScroll label={`${label} table`}>
      <table aria-label={label}>
        <thead>
          <tr>
            <th scope="col">Label</th>
            <th scope="col">Key</th>
            <th scope="col">Type</th>
            <th scope="col">State</th>
            <th scope="col">Flags</th>
            <th scope="col">Actions</th>
          </tr>
        </thead>
        <tbody>
          {fields.map((field) => {
            const onCards = cardKeys === null ? field.show_on_cards : cardKeys.has(field.key);
            const flags = flagNames(field, onCards);
            return (
              <tr key={field.id}>
                <th scope="row">{field.label}</th>
                <td>
                  <code>{field.key}</code>
                </td>
                <td>{typeSummary(field)}</td>
                <td>
                  <Badge>{field.state === "active" ? "Active" : "Retired"}</Badge>
                  <ChangeStatus field={field} />
                </td>
                <td>{flags.length === 0 ? "None" : flags.join(", ")}</td>
                <td>
                  <RowActions {...props} field={field} />
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </TableScroll>
  );
}

// Packet 110: "Waiting for the worker", "Applying the change" or the failure with its reason.
// A live region, so a screen reader user hears the state change after a refetch.
function ChangeStatus({ field }: { field: FieldDefinition }) {
  const text = changeStatus(field.change);
  if (text === null) {
    return null;
  }
  return (
    <p className={field.change?.state === "failed" ? "field-error" : "field-change"} role="status">
      {text}
    </p>
  );
}

function RowActions(props: FieldTableProps & { field: FieldDefinition }) {
  const { field } = props;
  // Packet 110: the server refuses other changes while a change is active.
  const busy = props.busy || changeActive(field);
  const { canPromote, onEdit, onAction } = props;
  const act = (kind: FieldActionKind) => (event: { currentTarget: HTMLElement }) =>
    onAction(kind, field, event.currentTarget);
  if (field.state === "retired") {
    return (
      <Button variant="outline" size="sm" type="button" aria-label={`Restore ${field.label}`} disabled={busy} onClick={act("restore")}>
        Restore
      </Button>
    );
  }
  return (
    <div className="actions">
      <Button variant="outline" size="sm" type="button" aria-label={`Edit ${field.label}`} disabled={busy} onClick={() => onEdit(field)}>
        Edit
      </Button>
      <Button variant="outline" size="sm" type="button" aria-label={`Retire ${field.label}`} disabled={busy} onClick={act("retire")}>
        Retire
      </Button>
      {canPromote && (
        <Button variant="outline" size="sm" type="button" aria-label={`Promote ${field.label}`} disabled={busy} onClick={act("promote")}>
          Promote
        </Button>
      )}
    </div>
  );
}
