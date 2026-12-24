// Packet 099: the options of a select field, each with a label and a palette colour (CSP-01).
// Options can be added, renamed, recoloured and reordered. A saved option has no Remove control:
// removal needs a mapping (CF-10, I3-19). The form never cuts a label to fit the limit.
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";

import { type OptionDraft, optionKey } from "./fieldDraft";
import { COLOUR_LABELS } from "./fieldLabels";
import { OPTION_COLOURS, type OptionColour } from "./fieldsApi";
import { FieldError } from "./FieldError";

interface FieldOptionsProps {
  prefix: string;
  options: OptionDraft[];
  onChange: (options: OptionDraft[]) => void;
  errors: string[] | undefined;
}

function moved(options: OptionDraft[], from: number, to: number): OptionDraft[] {
  const next = [...options];
  const [item] = next.splice(from, 1);
  next.splice(to, 0, item);
  return next;
}

export function OptionChip({ label, colour }: { label: string; colour: OptionColour }) {
  return <Badge variant={`option-${colour}`}>{label}</Badge>;
}

export function FieldOptions({ prefix, options, onChange, errors }: FieldOptionsProps) {
  const errorId = `${prefix}-options-error`;
  const change = (index: number, patch: Partial<OptionDraft>) =>
    onChange(options.map((option, at) => (at === index ? { ...option, ...patch } : option)));
  const add = () => onChange([...options, { key: optionKey(), label: "", colour: "grey" }]);
  return (
    <fieldset className="field" aria-describedby={errors !== undefined && errors.length > 0 ? errorId : undefined}>
      <legend>Options</legend>
      <FieldError id={errorId} messages={errors} />
      <ol className="field-options" role="list">
        {options.map((option, index) => (
          <OptionRow
            key={option.key}
            prefix={prefix}
            option={option}
            index={index}
            last={index === options.length - 1}
            onChange={(patch) => change(index, patch)}
            onMove={(to) => onChange(moved(options, index, to))}
            onRemove={() => onChange(options.filter((_, at) => at !== index))}
          />
        ))}
      </ol>
      <div className="actions">
        <Button variant="outline" size="sm" type="button" onClick={add}>
          Add option
        </Button>
      </div>
    </fieldset>
  );
}

interface OptionRowProps {
  prefix: string;
  option: OptionDraft;
  index: number;
  last: boolean;
  onChange: (patch: Partial<OptionDraft>) => void;
  onMove: (to: number) => void;
  onRemove: () => void;
}

function OptionRow({ prefix, option, index, last, onChange, onMove, onRemove }: OptionRowProps) {
  const n = index + 1;
  const id = `${prefix}-option-${option.key}`;
  return (
    <li className="actions">
      <Input
        id={`${id}-label`}
        aria-label={`Option ${n} label`}
        value={option.label}
        onChange={(e) => onChange({ label: e.target.value })}
      />
      <NativeSelect
        aria-label={`Option ${n} colour`}
        value={option.colour}
        onChange={(e) => onChange({ colour: e.target.value as OptionColour })}
      >
        {OPTION_COLOURS.map((colour) => (
          <NativeSelectOption key={colour} value={colour}>
            {COLOUR_LABELS[colour]}
          </NativeSelectOption>
        ))}
      </NativeSelect>
      <span aria-hidden="true">
        <OptionChip label={option.label === "" ? COLOUR_LABELS[option.colour] : option.label} colour={option.colour} />
      </span>
      <Button variant="outline" size="sm" type="button" aria-label={`Move option ${n} up`} disabled={index === 0} onClick={() => onMove(index - 1)}>
        Up
      </Button>
      <Button variant="outline" size="sm" type="button" aria-label={`Move option ${n} down`} disabled={last} onClick={() => onMove(index + 1)}>
        Down
      </Button>
      {option.id === undefined && (
        <Button variant="outline" size="sm" type="button" aria-label={`Remove new option ${n}`} onClick={onRemove}>
          Remove
        </Button>
      )}
    </li>
  );
}
