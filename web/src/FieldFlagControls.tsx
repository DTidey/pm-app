// Packet 099 (CF-04, CF-06): the display and disclosure flags that the defining authority sets.
// "Show on cards" is an organisation task field flag only: a project chooses its card fields on
// the board. CF-05 (DEC-52.11): no field on tasks is required at creation. Packet 172: an
// organisation project or risk/issue field offers "Required when created" instead.
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";

import type { FieldDraft } from "./fieldDraft";
import { offersCards, offersRequired } from "./fieldLabels";
import type { FieldTier, RecordType } from "./fieldsApi";

interface FieldFlagControlsProps {
  prefix: string;
  tier: FieldTier;
  recordType: RecordType;
  draft: FieldDraft;
  onChange: (patch: Partial<FieldDraft>) => void;
}

interface FlagProps {
  id: string;
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

// Packet 172 (WCAG 2.2 target size): each row is at least 24 px high, so the 16 px checkboxes of
// three stacked flags keep 24 px between their centres.
function Flag({ id, label, checked, onChange }: FlagProps) {
  return (
    <div className="actions min-h-6">
      <Checkbox id={id} checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <Label htmlFor={id}>{label}</Label>
    </div>
  );
}

export function FieldFlagControls({ prefix, tier, recordType, draft, onChange }: FieldFlagControlsProps) {
  return (
    <fieldset className="field">
      <legend>Flags</legend>
      {offersRequired(tier, recordType) && (
        <Flag
          id={`${prefix}-required`}
          label="Required when created"
          checked={draft.requiredOnCreate}
          onChange={(requiredOnCreate) => onChange({ requiredOnCreate })}
        />
      )}
      {offersCards(tier, recordType) && (
        <Flag
          id={`${prefix}-cards`}
          label="Show on cards"
          checked={draft.showOnCards}
          onChange={(showOnCards) => onChange({ showOnCards })}
        />
      )}
      <Flag
        id={`${prefix}-contributors`}
        label="Contributors only"
        checked={draft.contributorsOnly}
        onChange={(contributorsOnly) => onChange({ contributorsOnly })}
      />
      <Flag
        id={`${prefix}-summary`}
        label="Show in summary"
        checked={draft.showInSummary}
        onChange={(showInSummary) => onChange({ showInSummary })}
      />
    </fieldset>
  );
}
