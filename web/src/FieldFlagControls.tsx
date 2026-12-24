// Packet 099 (CF-04, CF-06): the display and disclosure flags that the defining authority sets.
// "Show on cards" is an organisation field flag only: a project chooses its card fields on the
// board. CF-05 (DEC-52.11): no field on tasks is required at creation, so that flag is absent.
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";

import type { FieldDraft } from "./fieldDraft";
import type { FieldTier } from "./fieldsApi";

interface FieldFlagControlsProps {
  prefix: string;
  tier: FieldTier;
  draft: FieldDraft;
  onChange: (patch: Partial<FieldDraft>) => void;
}

interface FlagProps {
  id: string;
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

function Flag({ id, label, checked, onChange }: FlagProps) {
  return (
    <div className="actions">
      <Checkbox id={id} checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <Label htmlFor={id}>{label}</Label>
    </div>
  );
}

export function FieldFlagControls({ prefix, tier, draft, onChange }: FieldFlagControlsProps) {
  return (
    <fieldset className="field">
      <legend>Flags</legend>
      {tier === "organisation" && (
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
