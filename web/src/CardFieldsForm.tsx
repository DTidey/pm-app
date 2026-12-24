// Packet 099 (CF-06, AC-24 rule 2): the project custom fields on the cards of this project board.
// The saved order keeps the earlier choices first, then adds new choices in list order. The
// server checks each key (AC-25 rule 17) and writes `column.changed`, so open boards refetch.
import { type FormEvent, useState } from "react";

import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";

import { type Interaction, type OnSignedOut, currentSession, isCurrentSession, requestJson } from "./api";
import { FieldError } from "./FieldError";
import { fieldFailureMessage } from "./fieldMessages";
import { type FieldDefinition, setCardFields } from "./fieldsApi";

interface CardFieldsFormProps {
  projectId: string;
  fields: FieldDefinition[];
  chosen: string[];
  csrfToken: string;
  reload: (interaction: Interaction) => Promise<void>;
  onSignedOut: OnSignedOut;
}

function toggled(current: ReadonlySet<string>, key: string, on: boolean): ReadonlySet<string> {
  const next = new Set(current);
  if (on) {
    next.add(key);
  } else {
    next.delete(key);
  }
  return next;
}

// The earlier choices keep their order. New choices follow in list order.
function cardKeys(chosen: string[], fields: FieldDefinition[], checked: ReadonlySet<string>): string[] {
  const kept = chosen.filter((key) => checked.has(key));
  const added = fields.map((field) => field.key).filter((key) => checked.has(key) && !kept.includes(key));
  return [...kept, ...added];
}

function useCardSave(props: CardFieldsFormProps, checked: ReadonlySet<string>) {
  const { projectId, fields, chosen, csrfToken, reload, onSignedOut } = props;
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState<string[] | undefined>(undefined);
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pending) {
      return;
    }
    setPending(true);
    setNotice("");
    setError(undefined);
    const session = currentSession();
    const result = await setCardFields(requestJson, projectId, cardKeys(chosen, fields, checked), csrfToken);
    setPending(false);
    if (result.kind === "signed-out") {
      onSignedOut(result.reason);
      return;
    }
    if (result.kind === "ok") {
      setNotice("Card fields saved.");
    } else {
      setError([fieldFailureMessage(result, "project")]);
    }
    if (isCurrentSession(session)) {
      void reload("background");
    }
  };
  return { pending, notice, error, submit };
}

export function CardFieldsForm(props: CardFieldsFormProps) {
  const { fields, chosen } = props;
  const [checked, setChecked] = useState<ReadonlySet<string>>(() => new Set(chosen));
  const { pending, notice, error, submit } = useCardSave(props, checked);
  const toggle = (key: string, on: boolean) => setChecked((current) => toggled(current, key, on));

  if (fields.length === 0) {
    return null;
  }
  return (
    <form className="panel" aria-labelledby="card-fields-heading" onSubmit={submit} noValidate>
      <h4 id="card-fields-heading">Fields on the board cards</h4>
      <FieldError id="card-fields-error" messages={error} />
      <p role="status">{notice}</p>
      <fieldset className="field" aria-describedby={error === undefined ? undefined : "card-fields-error"}>
        <legend>Show on cards</legend>
        {fields.map((field) => (
          <div className="actions" key={field.id}>
            <Checkbox
              id={`card-field-${field.key}`}
              checked={checked.has(field.key)}
              onChange={(e) => toggle(field.key, e.target.checked)}
            />
            <Label htmlFor={`card-field-${field.key}`}>{field.label}</Label>
          </div>
        ))}
      </fieldset>
      <div className="actions">
        <Button type="submit" disabled={pending}>
          Save card fields
        </Button>
      </div>
    </form>
  );
}
