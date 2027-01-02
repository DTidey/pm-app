// Packet 099 (CF-01, CF-06, AC-24, spec 065 section f): "Project fields" on the project board.
// The project owner and administrators manage the project custom fields on tasks and choose the
// fields on the board cards. The section is closed by default and loads nothing until it opens,
// so the board reads stay as they are. The server decides every access question (AC-24 rule 1).
//
// Packet 172 (spec 147 section f, CF-02, CF-06): a record type choice, tasks or risks/issues. The
// card choice shows for task fields only: risk/issue fields never show on cards.
import { useCallback, useRef, useState } from "react";

import { buttonVariants } from "@/components/ui/button";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";

import { type Interaction, type Me, type OnSignedOut, requestJson } from "./api";
import { CardFieldsForm } from "./CardFieldsForm";
import { FieldManager } from "./FieldManager";
import type { RecordType } from "./fieldsApi";
import { getProject } from "./projectsApi";
import { RecordTypeChoice } from "./RecordTypeChoice";
import { useApiData } from "./useApiData";

const RECORD_TYPES: readonly RecordType[] = ["task", "risk_issue"];
const HEADINGS: Partial<Record<RecordType, string>> = { task: "Project fields on tasks", risk_issue: "Project fields on risks and issues" };

interface ProjectFieldsProps {
  projectId: string;
  me: Me;
  onSignedOut: OnSignedOut;
}

export function ProjectFields({ projectId, me, onSignedOut }: ProjectFieldsProps) {
  return (
    <Collapsible className="panel">
      <CollapsibleTrigger className={buttonVariants({ variant: "outline" })}>Project fields</CollapsibleTrigger>
      <CollapsibleContent>
        {me.role === "service_administrator" ? (
          <ProjectFieldManager projectId={projectId} me={me} onSignedOut={onSignedOut} />
        ) : (
          <OwnerCheck projectId={projectId} me={me} onSignedOut={onSignedOut} />
        )}
      </CollapsibleContent>
    </Collapsible>
  );
}

// CF-01: a Contributor manages the fields of a project they own. The owner comes from the project
// read of packet 012. A 404 or a failure shows a message and no form.
function OwnerCheck({ projectId, me, onSignedOut }: ProjectFieldsProps) {
  const load = useCallback((interaction: Interaction) => getProject(projectId, interaction), [projectId]);
  const { result } = useApiData(load, onSignedOut);
  if (result === null) {
    return <p>Loading.</p>;
  }
  if (result.kind !== "ok") {
    return result.kind === "signed-out" ? null : <p role="alert">The project could not be loaded. Reload the page.</p>;
  }
  if (result.data.owner.id !== me.id) {
    return <p>Only the project owner and service administrators manage the project fields.</p>;
  }
  return <ProjectFieldManager projectId={projectId} me={me} onSignedOut={onSignedOut} />;
}

function ProjectFieldManager({ projectId, me, onSignedOut }: ProjectFieldsProps) {
  const heading = useRef<HTMLHeadingElement>(null);
  const [recordType, setRecordType] = useState<RecordType>("task");
  return (
    <section aria-labelledby="project-fields-heading">
      <h3 id="project-fields-heading" ref={heading} tabIndex={-1}>
        {HEADINGS[recordType] ?? "Project fields"}
      </h3>
      <RecordTypeChoice id="project-fields-record-type" value={recordType} choices={RECORD_TYPES} onChange={setRecordType} />
      <FieldManager
        key={recordType}
        tier="project"
        recordType={recordType}
        projectId={projectId}
        send={requestJson}
        me={me}
        onSignedOut={onSignedOut}
        heading={() => heading.current}
        level={4}
        // CF-06: the card choice holds task fields only.
        extra={(set, reload) =>
          recordType === "task" && (
            <CardFieldsForm
              key={set.cardFieldKeys.join(" ")}
              projectId={projectId}
              fields={set.active}
              chosen={set.cardFieldKeys}
              csrfToken={me.csrf_token}
              reload={reload}
              onSignedOut={onSignedOut}
            />
          )
        }
      />
    </section>
  );
}
