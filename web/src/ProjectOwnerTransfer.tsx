// Packet 165 (spec 147 section d, I4-11, AC-12, D-02, DEC-62.3): the owner part of the access
// section. The owner or an administrator searches the active Contributors and administrators,
// chooses one and confirms. The transfer adds no grant for the previous owner (Decision 3 A). On a
// restricted project the confirmation says that the previous owner loses access without another
// route. After the transfer the page reads the project again: the previous owner then sees no
// access section, or no project.
import { useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { CandidateSearch, candidateName } from "./AccessCandidates";
import { ConfirmDialog } from "./AccessConfirm";
import { type Candidate, transferOwner } from "./accessApi";
import { type WriteContext, useAccessWrite } from "./accessWrite";
import type { OnSignedOut } from "./api";
import type { ProjectDetail } from "./projectsApi";

interface OwnerTransferProps extends WriteContext {
  project: ProjectDetail & { revision: number };
}

export function transferText(project: ProjectDetail, chosen: string): string {
  const previous = project.owner.name.trim() === "" ? "The previous owner" : project.owner.name;
  const loses =
    project.visibility === "restricted"
      ? `${previous} loses access to this restricted project unless another grant or route applies.`
      : `${previous} keeps read access as an organisation reader, without the owner powers.`;
  return `${chosen} becomes the owner. ${loses} The transfer adds no grant for ${previous}.`;
}

export function OwnerTransfer({ project, ...context }: OwnerTransferProps) {
  const [open, setOpen] = useState(false);
  const [chosen, setChosen] = useState<Candidate | null>(null);
  const button = useRef<HTMLButtonElement>(null);
  const write = useAccessWrite(context);
  const close = () => {
    setOpen(false);
    setChosen(null);
  };
  const save = async () => {
    if (chosen !== null && (await write.run((csrf) => transferOwner(project.id, project.revision, chosen.id, csrf), true))) {
      close();
    }
  };
  return (
    <>
      <h4>Owner</h4>
      <p>{project.owner.name.trim() === "" ? "Unnamed user" : project.owner.name}</p>
      <Button variant="outline" type="button" ref={button} onClick={() => { write.clear(); setOpen(true); }}>
        Transfer owner
      </Button>
      {open && (
        <OwnerDialog
          project={project}
          chosen={chosen}
          pending={write.pending}
          errors={write.errors}
          onChoose={(candidate) => { write.clear(); setChosen(candidate); }}
          onConfirm={() => void save()}
          onClose={close}
          returnFocus={() => button.current}
          onSignedOut={context.onSignedOut}
        />
      )}
    </>
  );
}

interface OwnerDialogProps {
  project: ProjectDetail;
  chosen: Candidate | null;
  pending: boolean;
  errors: string[];
  onChoose: (candidate: Candidate) => void;
  onConfirm: () => void;
  onClose: () => void;
  returnFocus: () => HTMLElement | null;
  onSignedOut: OnSignedOut;
}

// The search of the new owner and the confirmation. The confirm button acts only after a choice.
function OwnerDialog({ project, chosen, pending, errors, onChoose, ...props }: OwnerDialogProps) {
  return (
    <ConfirmDialog
      title="Transfer owner"
      description={
        chosen === null
          ? "Choose an active Contributor or administrator as the new owner."
          : transferText(project, candidateName(chosen))
      }
      confirmLabel={chosen === null ? "Transfer" : `Transfer to ${candidateName(chosen)}`}
      pending={pending}
      ready={chosen !== null}
      errors={errors}
      idBase="access-owner"
      onConfirm={props.onConfirm}
      onClose={props.onClose}
      returnFocus={props.returnFocus}
    >
      <CandidateSearch
        projectId={project.id}
        kind="owner"
        idBase="access-owner"
        label="Find a Contributor or administrator"
        pickLabel={(candidate) => `Choose ${candidateName(candidate)}`}
        onPick={onChoose}
        disabled={pending}
        onSignedOut={props.onSignedOut}
      />
    </ConfirmDialog>
  );
}
