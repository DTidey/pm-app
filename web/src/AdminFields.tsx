// Packet 099 (01 section 6.1, CF-01, DEC-15, AC-23): the organisation task fields. Administrators
// only, as the other admin screens: App renders it under the packet 018 rule, and every request
// goes through adminRequest(), so a 401 or 403 closes the admin screens at once.
// Packet 172 (spec 147 section f, CF-01, CF-02): a record type choice. Each choice shows the
// organisation fields of tasks, projects or risks/issues.
import { useRef, useState } from "react";

import { adminRequest } from "./adminSession";
import { AdminNav } from "./AdminNav";
import type { Me, OnSignedOut } from "./api";
import { FieldManager } from "./FieldManager";
import type { RecordType } from "./fieldsApi";
import { RecordTypeChoice } from "./RecordTypeChoice";
import type { Navigate } from "./route";

const RECORD_TYPES: readonly RecordType[] = ["task", "project", "risk_issue"];

const INTRO: Record<RecordType, string> = {
  task: "Organisation fields on tasks. They show on the tasks of every project.",
  project: "Organisation fields on projects. They show on every project.",
  risk_issue: "Organisation fields on risks and issues. They show on the risks and issues of every project.",
};

interface AdminFieldsProps {
  me: Me;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
  onSessionChanged: () => void;
}

export function AdminFields({ me, navigate, onSignedOut }: AdminFieldsProps) {
  const heading = useRef<HTMLHeadingElement>(null);
  const [recordType, setRecordType] = useState<RecordType>("task");
  return (
    <section aria-labelledby="admin-fields-heading">
      <h2 id="admin-fields-heading" ref={heading} tabIndex={-1}>
        Fields
      </h2>
      <AdminNav navigate={navigate} />
      <RecordTypeChoice id="admin-fields-record-type" value={recordType} choices={RECORD_TYPES} onChange={setRecordType} />
      <p>{INTRO[recordType]}</p>
      {/* The key gives each record type its own list, form and Dialog state. */}
      <FieldManager
        key={recordType}
        tier="organisation"
        recordType={recordType}
        projectId={null}
        send={adminRequest}
        me={me}
        onSignedOut={onSignedOut}
        heading={() => heading.current}
      />
    </section>
  );
}
