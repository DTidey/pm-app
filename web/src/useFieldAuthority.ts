// Packet 099 round 2 (CF-01, AC-24 rule 1): true when the user defines the project custom fields
// of the board's project: a service administrator, or the project owner. The owner comes from the
// existing project read of packet 012, once for each project board, for Contributors only. The
// read is a display hint: the server decides every field request, and a failed read shows no
// control. The board's own read reports a session end.
import { useContext, useEffect, useState } from "react";

import type { Me } from "./api";
import type { BoardTarget } from "./boardApi";
import { getProject } from "./projectsApi";
import { MountInteraction } from "./useApiData";

export function useFieldAuthority(target: BoardTarget, me: Me): boolean {
  const project = target.kind === "project";
  const admin = me.role === "service_administrator";
  const read = project && me.role === "contributor";
  const mountInteraction = useContext(MountInteraction);
  const [owner, setOwner] = useState<{ projectId: string; ownerId: string } | null>(null);

  useEffect(() => {
    if (!read) {
      return undefined;
    }
    let live = true;
    void getProject(target.id, mountInteraction()).then((result) => {
      const ownerId = result.kind === "ok" ? result.data.owner?.id : undefined;
      if (live && typeof ownerId === "string") {
        setOwner({ projectId: target.id, ownerId });
      }
    });
    return () => {
      live = false;
    };
  }, [read, target.id, mountInteraction]);

  if (!project) {
    return false;
  }
  return admin || (owner?.projectId === target.id && owner.ownerId === me.id);
}
