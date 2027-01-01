// Packet 168 (spec 147 section f, AT-54, AT-56, Decision 17 A): the fields of a risk/issue in its
// detail: organisation risk/issue fields, then the project custom fields on risks/issues. The
// value response embeds the label, the type and the option labels, so a Portfolio viewer reads
// them without a definition read. The owner and administrators set a value on a project that is
// not archived (AC-11, LIF-03). The save is a managed edit with `If-Match` (Decision 2).
import type { OnSignedOut } from "./api";
import { RecordFields } from "./RecordFields";
import { type RiskIssueView, isRiskIssueView, patchRiskIssue } from "./riskIssuesApi";

export interface RiskFieldWrite {
  csrfToken: string;
  onSaved: (record: RiskIssueView) => void;
  onStale: () => void;
  onSignedOut: OnSignedOut;
}

interface RiskIssueFieldValuesProps {
  record: RiskIssueView;
  writer: boolean;
  write: RiskFieldWrite;
}

export function RiskIssueFieldValues({ record, writer, write }: RiskIssueFieldValuesProps) {
  return (
    <RecordFields
      idPrefix={`risk-field-${record.id}`}
      level={5}
      fields={record.custom_values ?? []}
      writer={writer}
      record={{ riskIssueId: record.id }}
      write={{
        save: (values) => patchRiskIssue(record.id, record.revision, { custom_values: values }, write.csrfToken),
        onSaved: (saved) => {
          if (isRiskIssueView(saved, record.id)) {
            write.onSaved(saved);
          }
        },
        onStale: write.onStale,
        onSignedOut: write.onSignedOut,
      }}
    />
  );
}
