// Packet 167 (FND-01, MY-01, DEC-62.5, spec 147 section e): the "Include archived" switch of
// search and My tasks. Unchecked is Unarchived only, the default. The address holds the value
// only, never a term or a name (AC-29 rule 10).
import { useId } from "react";

import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";

export const INCLUDE_ARCHIVED_QUERY = "archive_scope=include_archived";

// True when the query of an address holds the Include archived value.
export function includesArchived(search: string): boolean {
  return new URLSearchParams(search).get("archive_scope") === "include_archived";
}

interface IncludeArchivedProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export function IncludeArchived({ checked, onChange }: IncludeArchivedProps) {
  const id = useId();
  return (
    <div className="flex items-center gap-2">
      <Checkbox id={id} checked={checked} onChange={(event) => onChange(event.target.checked)} />
      <Label htmlFor={id}>Include archived</Label>
    </div>
  );
}
