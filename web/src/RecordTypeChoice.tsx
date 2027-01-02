// Packet 172 (CF-02, spec 147 section f): the record type choice of a field manager. The admin
// screen offers tasks, projects and risks/issues. The "Project fields" section offers tasks and
// risks/issues: a project custom field never targets the project record.
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";

import { RECORD_TYPE_LABELS } from "./fieldLabels";
import type { RecordType } from "./fieldsApi";

interface RecordTypeChoiceProps {
  id: string;
  value: RecordType;
  choices: readonly RecordType[];
  onChange: (recordType: RecordType) => void;
  disabled?: boolean;
}

export function RecordTypeChoice({ id, value, choices, onChange, disabled }: RecordTypeChoiceProps) {
  return (
    <div className="field">
      <label htmlFor={id}>Record type</label>
      <NativeSelect
        id={id}
        value={value}
        disabled={disabled}
        onChange={(e) => {
          const next = choices.find((choice) => choice === e.target.value);
          if (next !== undefined) {
            onChange(next);
          }
        }}
      >
        {choices.map((choice) => (
          <NativeSelectOption key={choice} value={choice}>
            {RECORD_TYPE_LABELS[choice]}
          </NativeSelectOption>
        ))}
      </NativeSelect>
    </div>
  );
}
