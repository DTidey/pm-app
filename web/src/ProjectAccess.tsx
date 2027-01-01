// Packet 165 (spec 147 section d, I4-11, AC-12, AC-03): the access section of the project page,
// for the owner and administrators only. The page renders it only with the manager view, which
// holds `revision` and `grants`. Viewers and other Contributors see no access control.
// - Visibility: organisation or restricted. The confirmation of a change to restricted names the
//   grants that keep access and says that every other user loses it. It shows no count.
// - Grants: the list with removal, and the search that adds a user or a team. On an organisation
//   project the section says that grants take effect when the project is restricted.
// - Owner: the transfer dialog (ProjectOwnerTransfer.tsx).
// The section shows the values of the page. A save, a `detail` change and a `view.refetch` make
// the page read the project again. An access loss purges the page, which closes the section and
// every open dialog. LIF-03: access management works in every project state, archived included.
// An address with `#project-access` (the ON-02 "Transfer owner" action) moves the focus here.
import { type RefObject, useEffect, useRef, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { NativeSelect } from "@/components/ui/native-select";

import { CandidateSearch, candidateName } from "./AccessCandidates";
import { ConfirmDialog } from "./AccessConfirm";
import { type GrantView, type GranteeKind, addGrant, removeGrant, setVisibility } from "./accessApi";
import { type WriteContext, useAccessWrite } from "./accessWrite";
import { FieldError } from "./FieldError";
import { VISIBILITY_LABELS } from "./labels";
import { OwnerTransfer } from "./ProjectOwnerTransfer";
import { type ProjectDetail, isProjectDetail } from "./projectsApi";
import { ACCESS_HASH } from "./route";

interface ProjectAccessProps extends WriteContext {
  project: ProjectDetail & { revision: number };
}

export function ProjectAccess(props: ProjectAccessProps) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (window.location.hash === ACCESS_HASH) {
      heading.current?.focus();
      heading.current?.scrollIntoView?.({ block: "start" });
      // Once per navigation: a remount after a purge must not take the focus again.
      const { pathname, search } = window.location;
      window.history.replaceState(window.history.state, "", `${pathname}${search}`);
    }
  }, []);
  return (
    <section className="panel" id={ACCESS_HASH.slice(1)} aria-labelledby="project-access-heading">
      <h3 id="project-access-heading" tabIndex={-1} ref={heading}>
        Access
      </h3>
      <VisibilityPart {...props} />
      <GrantsPart {...props} />
      <OwnerTransfer {...props} />
    </section>
  );
}

// "the team Data" or "the user Robin". An empty name never shows the ID.
export function grantText(grant: GrantView): string {
  const kind = grant.grantee_type === "team" ? "team" : "user";
  const name = grant.grantee.name.trim();
  return name === "" ? `a ${kind}` : `the ${kind} ${name}`;
}

function restrictText(project: ProjectDetail): string {
  const grants = (project.grants ?? []).map(grantText);
  const keepers = grants.length === 0 ? "" : `, and these grants: ${grants.join(", ")}`;
  return (
    `After the change, only the owner ${project.owner.name}, the administrators${keepers} keep access. ` +
    "Every other user loses access to the project and its tasks."
  );
}

function VisibilityPart({ project, ...context }: ProjectAccessProps) {
  const [open, setOpen] = useState(false);
  const button = useRef<HTMLButtonElement>(null);
  const write = useAccessWrite(context);
  const target = project.visibility === "organisation" ? "restricted" : "organisation";
  const save = async () => {
    // The answer is the manager view, so the page shows the new revision at once.
    const toView = (data: unknown) => (isProjectDetail(data, project.id) ? data : null);
    if (await write.run((csrf) => setVisibility(project.id, project.revision, target, csrf), false, toView)) {
      setOpen(false);
    }
  };
  return (
    <>
      <h4>Visibility</h4>
      <p>
        {VISIBILITY_LABELS[project.visibility]}.{" "}
        {project.visibility === "organisation"
          ? "Every user of the organisation can read the project."
          : "Only the owner, the administrators and the grants below give access."}
      </p>
      <Button variant="outline" type="button" ref={button} onClick={() => { write.clear(); setOpen(true); }}>
        {target === "restricted" ? "Restrict the project" : "Open to the organisation"}
      </Button>
      {open && (
        <ConfirmDialog
          title={`Change the visibility to ${VISIBILITY_LABELS[target]}`}
          description={target === "restricted" ? restrictText(project) : "After the change, every user of the organisation can read the project."}
          confirmLabel={`Change to ${VISIBILITY_LABELS[target]}`}
          pending={write.pending}
          errors={write.errors}
          idBase="access-visibility"
          onConfirm={() => void save()}
          onClose={() => setOpen(false)}
          returnFocus={() => button.current}
        />
      )}
    </>
  );
}

function GrantsPart({ project, ...context }: ProjectAccessProps) {
  const [notice, setNotice] = useState("");
  const heading = useRef<HTMLHeadingElement>(null);
  return (
    <>
      <h4 id="access-grants-heading" tabIndex={-1} ref={heading}>
        Grants
      </h4>
      {project.visibility === "organisation" && <p>Grants take effect when the project is restricted.</p>}
      <GrantList project={project} {...context} heading={heading} onNotice={setNotice} />
      <p role="status">{notice}</p>
      <GrantAdd project={project} {...context} onNotice={setNotice} />
    </>
  );
}

interface GrantPartProps extends ProjectAccessProps {
  // The status text of the grant part. An empty text clears it.
  onNotice: (text: string) => void;
}

// The grants with a removal each. After a saved removal the row goes, so the focus returns to the
// "Grants" heading. After a cancel it returns to the Remove button of that row.
function GrantList({ project, heading, onNotice, ...context }: GrantPartProps & { heading: RefObject<HTMLHeadingElement | null> }) {
  const [removing, setRemoving] = useState<GrantView | null>(null);
  const remove = useAccessWrite(context);
  const list = useRef<HTMLUListElement>(null);
  const removed = useRef(false);
  const grants = project.grants ?? [];
  const confirmRemoval = async (grant: GrantView) => {
    onNotice("");
    if (await remove.run((csrf) => removeGrant(project.id, grant.id, csrf))) {
      removed.current = true;
      setRemoving(null);
      onNotice(`Access removed from ${grantText(grant)}.`);
    }
  };
  const returnFocus = (grant: GrantView) =>
    removed.current
      ? heading.current
      : (list.current?.querySelector<HTMLElement>(`[data-grant="${grant.id}"]`) ?? heading.current);
  return (
    <>
      {grants.length === 0 ? (
        <p>No grants.</p>
      ) : (
        <ul aria-label="Grants" role="list" ref={list}>
          {grants.map((grant) => (
            <GrantRow key={grant.id} grant={grant} onRemove={() => { remove.clear(); removed.current = false; setRemoving(grant); }} />
          ))}
        </ul>
      )}
      {removing !== null && (
        <ConfirmDialog
          title="Remove access"
          description={`Remove the grant of ${grantText(removing)}? Access through another route, for example ownership or another grant, stays.`}
          confirmLabel="Remove access"
          pending={remove.pending}
          errors={remove.errors}
          idBase="access-remove"
          onConfirm={() => void confirmRemoval(removing)}
          onClose={() => setRemoving(null)}
          returnFocus={() => returnFocus(removing)}
        />
      )}
    </>
  );
}

// The kind choice and the candidate search that add a grant.
function GrantAdd({ project, onNotice, ...context }: GrantPartProps) {
  const [kind, setKind] = useState<GranteeKind>("user");
  const add = useAccessWrite(context);
  const onPick = async (id: string, name: string) => {
    onNotice("");
    if (await add.run((csrf) => addGrant(project.id, kind, id, csrf))) {
      onNotice(`Access granted to the ${kind} ${name}.`);
    }
  };
  return (
    <>
      <div className="field">
        <label htmlFor="access-grant-kind">Grant access to</label>
        <NativeSelect id="access-grant-kind" value={kind} onChange={(event) => setKind(event.target.value as GranteeKind)}>
          <option value="user">A user</option>
          <option value="team">A team</option>
        </NativeSelect>
      </div>
      <CandidateSearch
        key={kind}
        projectId={project.id}
        kind={kind}
        idBase={`access-grant-${kind}`}
        label={kind === "user" ? "Find a user" : "Find a team"}
        pickLabel={(candidate) => `Add ${candidateName(candidate)}`}
        onPick={(candidate) => void onPick(candidate.id, candidateName(candidate))}
        disabled={add.pending}
        onSignedOut={context.onSignedOut}
      />
      <FieldError id="access-grant-error" messages={add.errors} />
    </>
  );
}

function GrantRow({ grant, onRemove }: { grant: GrantView; onRemove: () => void }) {
  const name = grant.grantee.name.trim() === "" ? `Unnamed ${grant.grantee_type}` : grant.grantee.name;
  return (
    <li className="flex flex-wrap items-center gap-2">
      <Badge variant="team">{grant.grantee_type === "team" ? "Team" : "User"}</Badge>
      <span>{name}</span>
      <Button
        variant="destructive"
        size="sm"
        type="button"
        data-grant={grant.id}
        aria-label={`Remove access of ${name}`}
        onClick={onRemove}
      >
        Remove
      </Button>
    </li>
  );
}
