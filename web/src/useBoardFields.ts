// Packet 109 (I3-17, KX-11, CF-13, AC-24 rule 7): the custom fields that a board offers in its
// filters and Sort by. They come from `GET /api/v1/fields` (packet 084): a project board names its
// project and gets the organisation fields and that project's fields. A team board names no project
// and keeps the organisation fields only, so it never offers a project field.
//
// The read starts when the board can be read (an ok answer or a refused filter). It is a
// background read outside the board queue, like the owner read of packet 099, so it never holds a
// board request. AC-29 rule 3: `reset` drops the loaded fields after a purge, and an answer to a
// read that started before the reset applies nothing. `refresh` reads again after a card field
// change (`column.changed {fields}`, packet 102) and keeps the shown fields until the answer.
import { useCallback, useEffect, useRef, useState } from "react";

import { type OnSignedOut, type SessionEnd, currentSession, inSession, requestJson } from "./api";
import type { BoardTarget } from "./boardApi";
import { boardFields } from "./boardFieldFilters";
import type { FieldDefinition } from "./fieldsApi";

export interface BoardFieldChoices {
  // Null until the first answer and after a purge
  fields: FieldDefinition[] | null;
  failed: boolean;
}

const NOT_LOADED: BoardFieldChoices = { fields: null, failed: false };

function fieldsPath(target: BoardTarget): string {
  const project = target.kind === "project" ? `&project_id=${encodeURIComponent(target.id)}` : "";
  return `/api/v1/fields?record_type=task${project}&state=active`;
}

// The field list of the board, in the session of the read. Null after a sign-out answer, which the
// caller reports. Round 3: split out of the hook with no change of behaviour.
async function readFields(
  target: BoardTarget,
): Promise<{ choices: BoardFieldChoices } | { signedOut: SessionEnd }> {
  const session = currentSession();
  const answer = await inSession(session, () =>
    requestJson<{ items: FieldDefinition[] }>(fieldsPath(target), { interaction: "background" }),
  );
  if (answer.kind === "signed-out") {
    return { signedOut: answer.reason };
  }
  const items = answer.kind === "ok" ? answer.data.items : undefined;
  return {
    choices: Array.isArray(items)
      ? { fields: boardFields(items, target.kind), failed: false }
      : { fields: null, failed: true },
  };
}

// True while the component is mounted.
function useMounted(): { current: boolean } {
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  return mounted;
}

export function useBoardFields(
  target: BoardTarget,
  wanted: boolean,
  onSignedOut: OnSignedOut,
): { choices: BoardFieldChoices; reset: () => void; refresh: () => void } {
  const [choices, setChoices] = useState<BoardFieldChoices>(NOT_LOADED);
  const round = useRef(0);
  const started = useRef(false);
  const latest = useRef(onSignedOut);
  latest.current = onSignedOut;
  const mounted = useMounted();
  const load = useCallback(async () => {
    const mine = round.current;
    const answer = await readFields(target);
    if (!mounted.current || mine !== round.current) {
      return; // a purge or a newer read came during the read
    }
    if ("signedOut" in answer) {
      latest.current(answer.signedOut);
      return;
    }
    // Round 4: a failed refresh keeps the fields that are on screen and only marks the failure.
    const { fields } = answer.choices;
    setChoices((shown) => (fields === null ? { fields: shown.fields, failed: true } : answer.choices));
  }, [target, mounted]);
  const [resets, setResets] = useState(0);
  useEffect(() => {
    if (wanted && !started.current) {
      started.current = true;
      void load();
    }
  }, [wanted, load, resets]);
  const reset = useCallback(() => {
    round.current += 1;
    started.current = false;
    setChoices(NOT_LOADED);
    setResets((count) => count + 1);
  }, []);
  const refresh = useCallback(() => {
    if (started.current) {
      round.current += 1;
      void load();
    }
  }, [load]);
  return { choices, reset, refresh };
}
