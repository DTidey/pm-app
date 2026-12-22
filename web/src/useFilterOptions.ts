// Packet 024: the options of the board filter bar (KX-03): the teams that the actor can see and
// the eligible people of the project. They load once, when the filter controls open, through the
// board queue (`guarded`), like every board request. Each option comes from the server, so every
// option is in the actor's scope.
//
// Packet 076: a team board offers the people of its people route and the projects of its project
// route (KX-03). It offers no team.
import { useCallback, useEffect, useRef, useState } from "react";

import { type OnSignedOut, type ApiResult, currentSession, inSession } from "./api";
import {
  type BoardTarget,
  type Person,
  type PersonPage,
  type ProjectRef,
  getBoardPeople,
  getTeamBoardProjects,
} from "./boardApi";
import type { FilterOptions } from "./BoardFilterBar";
import { type Team, listVisibleTeams } from "./teamsApi";

type Guarded = <T>(call: () => Promise<T>) => Promise<T | null>;

const NOT_LOADED: FilterOptions = { people: null, teams: null, projects: null, failed: false };

// Every page of the eligible people. Null when the board closed. Packet 051 round 2: every page
// belongs to the session of the first page.
async function allPeople(target: BoardTarget, guarded: Guarded): Promise<ApiResult<Person[]> | null> {
  const people: Person[] = [];
  const session = currentSession();
  let cursor: string | null = null;
  for (;;) {
    const current: string | null = cursor;
    const answer: ApiResult<PersonPage> | null = await guarded(() =>
      inSession(session, () => getBoardPeople(target, current, "background")),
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

// Packet 076: the second list of the board. Teams on a project board, projects on a team board.
interface Choices {
  teams: Team[] | null;
  projects: ProjectRef[] | null;
}

async function loadChoices(target: BoardTarget): Promise<ApiResult<Choices>> {
  if (target.kind === "project") {
    const teams = await listVisibleTeams("background");
    return teams.kind === "ok" ? { kind: "ok", data: { teams: teams.data, projects: null } } : teams;
  }
  const projects = await getTeamBoardProjects(target.id, "background");
  return projects.kind === "ok" ? { kind: "ok", data: { teams: null, projects: projects.data } } : projects;
}

// Packet 029 round 2 (finding 3, AC-29 rule 3): `reset` drops the loaded options after a board
// purge. A load that started before the reset applies nothing, and the next opening loads again.
// Packet 076 round 2: `refresh` loads the options again and keeps the shown ones until the answer.
// A team board calls it after each of its own loads, so a revoked project leaves the choices.
// `onDenied`: a team board people or project read answers 404, so the board is gone (AT-41).
export function useFilterOptions(
  target: BoardTarget,
  guarded: Guarded,
  open: boolean,
  onSignedOut: OnSignedOut,
  onDenied?: () => void,
): { options: FilterOptions; reset: () => void; refresh: () => void } {
  const [options, setOptions] = useState<FilterOptions>(NOT_LOADED);
  const started = useRef(false);
  const round = useRef(0);
  // Review round 2: a 401 ends the session right after its own answer. The loader does not
  // wait for another request first, and it sends nothing more.
  const load = useCallback(async () => {
    const mine = round.current;
    const teams = await guarded(() => loadChoices(target));
    if (teams === null) {
      return; // the board closed
    }
    if (teams.kind === "signed-out") {
      onSignedOut(teams.reason);
      return;
    }
    if (teams.kind === "not-found" && onDenied !== undefined) {
      onDenied();
      return;
    }
    const people = await allPeople(target, guarded);
    if (people === null) {
      return;
    }
    if (people.kind === "signed-out") {
      onSignedOut(people.reason); // allPeople stops at the first page that answers 401
      return;
    }
    if (people.kind === "not-found" && onDenied !== undefined) {
      onDenied();
      return;
    }
    if (mine !== round.current) {
      return; // a purge came during the load
    }
    setOptions({
      ...(teams.kind === "ok" ? teams.data : { teams: null, projects: null }),
      people: people.kind === "ok" ? people.data : null,
      failed: teams.kind !== "ok" || people.kind !== "ok",
    });
  }, [target, guarded, onSignedOut, onDenied]);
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
  const refresh = useCallback(() => {
    if (started.current) {
      round.current += 1;
      void load();
    }
  }, [load]);
  return { options, reset, refresh };
}
