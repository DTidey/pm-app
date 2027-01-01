// Packet 165 (spec 147 section d, I4-11): the candidate search of the access section. The owner or
// an administrator searches by name, 20 to a page, and picks a user or a team for a new grant, or a
// new owner. The list shows the names of the server answer only: enabled users, teams that are not
// retired, or enabled Contributors and administrators for an owner. An answer that comes after the
// search closed or after a newer search changes nothing.
import { type KeyboardEvent, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import { type Candidate, type CandidatePage, type GranteeKind, searchCandidates } from "./accessApi";
import type { ApiResult, OnSignedOut } from "./api";

interface CandidateSearchProps {
  projectId: string;
  kind: GranteeKind | "owner";
  // The ID prefix of the controls, unique on the page
  idBase: string;
  label: string;
  // The accessible name of the button of one candidate, for example "Add Robin"
  pickLabel: (candidate: Candidate) => string;
  onPick: (candidate: Candidate) => void;
  disabled: boolean;
  onSignedOut: OnSignedOut;
}

interface Results {
  items: Candidate[];
  next: string | null;
  text: string;
}

export function candidateName(candidate: Candidate): string {
  return candidate.name.trim() === "" ? "Unnamed user" : candidate.name;
}

function problemOf(result: ApiResult<CandidatePage>): string {
  if (result.kind === "forbidden" || result.kind === "not-found") {
    return "You cannot manage the access of this project.";
  }
  return result.kind === "invalid" ? "Enter at most 200 characters." : "The search failed. Try again.";
}

export function CandidateSearch(props: CandidateSearchProps) {
  const { idBase, label, disabled } = props;
  const search = useSearch(props);
  const onKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "Enter") {
      event.preventDefault();
      void search.run(null);
    }
  };
  return (
    <div className="field">
      <label htmlFor={`${idBase}-text`}>{label}</label>
      <div className="flex flex-wrap gap-2">
        <Input
          id={`${idBase}-text`}
          className="max-w-xs"
          value={search.text}
          disabled={disabled}
          onChange={(event) => search.setText(event.target.value)}
          onKeyDown={onKeyDown}
        />
        <Button variant="outline" type="button" disabled={disabled} onClick={() => void search.run(null)}>
          Search
        </Button>
      </div>
      <p role="status">{search.busy ? "Searching." : search.message}</p>
      {search.results !== null && search.results.items.length > 0 && (
        <CandidateResults {...props} items={search.results.items} />
      )}
      {search.results?.next != null && (
        <Button variant="outline" type="button" disabled={disabled} onClick={() => void search.run(search.results)}>
          More results
        </Button>
      )}
    </div>
  );
}

// The shown candidates, each with its pick button.
function CandidateResults({ label, kind, pickLabel, onPick, disabled, items }: CandidateSearchProps & { items: Candidate[] }) {
  return (
    <ul aria-label={`${label} results`} role="list">
      {items.map((candidate) => (
        <li key={candidate.id} className="flex flex-wrap items-center gap-2">
          <span>{candidateName(candidate)}</span>
          <Button
            variant="outline"
            size="sm"
            type="button"
            disabled={disabled}
            aria-label={pickLabel(candidate)}
            onClick={() => onPick(candidate)}
          >
            {kind === "owner" ? "Choose" : "Add"}
          </Button>
        </li>
      ))}
    </ul>
  );
}

// The text, the shown results and the newest search. `more` continues the shown results.
function useSearch({ projectId, kind, onSignedOut }: CandidateSearchProps) {
  const [text, setText] = useState("");
  const [results, setResults] = useState<Results | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const latest = useRef(0);
  useEffect(() => {
    return () => {
      latest.current += 1; // the search closed: no answer changes anything
    };
  }, []);
  const run = async (more: Results | null) => {
    const request = ++latest.current;
    const searched = more === null ? text : more.text;
    setBusy(true);
    const result = await searchCandidates(projectId, kind, searched, more?.next ?? null, "user");
    if (request !== latest.current) {
      return;
    }
    setBusy(false);
    if (result.kind === "signed-out") {
      onSignedOut(result.reason);
      return;
    }
    if (result.kind !== "ok") {
      setMessage(problemOf(result));
      return;
    }
    const items = more === null ? result.data.items : [...more.items, ...result.data.items];
    setResults({ items, next: result.data.next_cursor, text: searched });
    setMessage(items.length === 0 ? "No match." : `${items.length} shown.`);
  };
  return { text, setText, results, message, busy, run };
}
