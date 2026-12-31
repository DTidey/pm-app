// Packet 157 (D-06, spec 147 section e): the labels of an effectively archived task: "Archived",
// "Project archived" or both. Each label is text, so the meaning never depends on a colour.
import { Badge } from "@/components/ui/badge";

import { ARCHIVE_LABELS, type ArchiveLabel } from "./labels";

export function ArchiveLabels({ labels }: { labels: ArchiveLabel[] | undefined }) {
  if (labels === undefined || labels.length === 0) {
    return null;
  }
  return (
    <span className="ml-1 inline-flex flex-wrap gap-1">
      {labels.map((label) => (
        <Badge key={label} variant="option-grey">
          {ARCHIVE_LABELS[label]}
        </Badge>
      ))}
    </span>
  );
}
