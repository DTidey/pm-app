// Packet 160 (DEC-62.11, section 12.1): one labelled text box of the written updates screen, with a
// character counter. The box has no `maxLength`, so a long paste is never cut. The form refuses a
// blank or long text before it sends.
import { Textarea } from "@/components/ui/textarea";

import { FieldError } from "./FieldError";
import { textLength } from "./projectsApi";

const number = new Intl.NumberFormat("en-GB");

// The local refusal of one text, or undefined. `noun` names the text, for example "update".
export function textErrors(text: string, max: number, blank: string, noun: string): string[] | undefined {
  if (text.trim() === "") {
    return [blank];
  }
  const over = textLength(text) - max;
  if (over > 0) {
    return [`The ${noun} is too long. Remove ${number.format(over)} ${over === 1 ? "character" : "characters"}.`];
  }
  return undefined;
}

interface UpdateTextFieldProps {
  id: string;
  label: string;
  value: string;
  max: number;
  errors: string[] | undefined;
  readOnly: boolean;
  onChange: (value: string) => void;
}

export function UpdateTextField({ id, label, value, max, errors, readOnly, onChange }: UpdateTextFieldProps) {
  const count = textLength(value);
  const over = count > max;
  const errorId = `${id}-error`;
  const countId = `${id}-count`;
  const hasErrors = errors !== undefined && errors.length > 0;
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <Textarea
        id={id}
        value={value}
        readOnly={readOnly}
        onChange={(event) => onChange(event.target.value)}
        aria-invalid={hasErrors || over || undefined}
        aria-describedby={hasErrors ? `${countId} ${errorId}` : countId}
      />
      <p id={countId} className={over ? "field-error" : "text-sm text-muted-foreground"}>
        {number.format(count)} of {number.format(max)} characters
      </p>
      <FieldError id={errorId} messages={errors} />
    </div>
  );
}
