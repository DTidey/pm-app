// Packet 024: the options of the board filter bar (KX-03): the teams that the actor can see and
// the eligible people of the project. They load once, when the filter controls open, through the
// board queue (`guarded`), like every board request. Each option comes from the server, so every
// option is in the actor's scope.
import { useCallback, useEffect, useRef, useState } from "react";

import { type ApiResult, currentSession, inSession } from "./api";
import { type Person, type PersonPage, getBoardPeople } from "./boardApi";
import type { FilterOptions } from "./BoardFilterBar";
import { listVisibleTeams } from "./teamsApi";

type Guarded = <T>(call: () => Promise<T>) => Promise<T | null>;

const NOT_LOADED: FilterOptions = { people: null, teams: null, failed: false };

// Every page of the eligible people. Null when the board closed. Packet 051 round 2: every page
// belongs to the session of the first page.
async function allPeople(projectId: string, guarded: Guarded): Promise<ApiResult<Person[]> | null> {
  const people: Person[] = [];
  const session = currentSession();
  let cursor: string | null = null;
  for (;;) {
    const current: string | null = cursor;
    const answer: ApiResult<PersonPage> | null = await guarded(() =>
      inSession(session, () => getBoardPeople(projectId, current, "background")),
    );
    if (answer === null || answer.kind !== "ok") {
      return answer;
    }
    people.push(...answer.data.items);
    cursor = answer.data.next_cursor;
    if (cursor === null) {
      return { kind: "ok", data: people };
    }
  }
}

// Packet 029 round 2 (finding 3, AC-29 rule 3): `reset` drops the loaded options after a board
// purge. A load that started before the reset applies nothing, and the next opening loads again.
export function useFilterOptions(
  projectId: string,
  guarded: Guarded,
  open: boolean,
  onSignedOut: () => void,
): { options: FilterOptions; reset: () => void } {
  const [options, setOptions] = useState<FilterOptions>(NOT_LOADED);
  const started = useRef(false);
  const round = useRef(0);
  // Review round 2: a 401 ends the session right after its own answer. The loader does not
  // wait for another request first, and it sends nothing more.
  const load = useCallback(async () => {
    const mine = round.current;
    const teams = await guarded(() => listVisibleTeams("background"));
    if (teams === null) {
      return; // the board closed
    }
    if (teams.kind === "signed-out") {
      onSignedOut();
      return;
    }
    const people = await allPeople(projectId, guarded);
    if (people === null) {
      return;
    }
    if (people.kind === "signed-out") {
      onSignedOut(); // allPeople stops at the first page that answers 401
      return;
    }
    if (mine !== round.current) {
      return; // a purge came during the load
    }
    setOptions({
      teams: teams.kind === "ok" ? teams.data : null,
      people: people.kind === "ok" ? people.data : null,
      failed: teams.kind !== "ok" || people.kind !== "ok",
    });
  }, [projectId, guarded, onSignedOut]);
  const [resets, setResets] = useState(0);
  useEffect(() => {
    if (open && !started.current) {
      started.current = true;
      void load();
    }
  }, [open, load, resets]);
  const reset = useCallback(() => {
    round.current += 1;
    started.current = false;
    setOptions(NOT_LOADED);
    setResets((count) => count + 1);
  }, []);
  return { options, reset };
}
