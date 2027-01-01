// Packet 162 (DEC-10, spec 147 section b, Decision 10): the responsible person picker of the
// risk/issue form. It searches `responsible-candidates` by name, 20 to a page. The server answer
// holds only unsuspended users who can read the project, so a suspended person is never offered.
// A stored suspended person shows "No longer active" and stays until the user clears or replaces
// it. An answer that arrives after the picker closed or after a newer search changes nothing.
// During a save the controls are inert, not disabled: they keep the focus, and a press or a key
// changes nothing (`readOnly` and `aria-disabled`, as the other fields of the form).
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import type { OnSignedOut } from "./api";
import { type Candidate, type ResponsiblePerson, listResponsibleCandidates, personText } from "./riskIssuesApi";

interface ResponsiblePickerProps {
  projectId: string;
  idBase: string;
  chosen: ResponsiblePerson | null;
  onChange: (person: ResponsiblePerson | null) => void;
  disabled: boolean;
  onSignedOut: OnSignedOut;
}

interface Results {
  items: Candidate[];
  next: string | null;
  text: string;
}

function useCandidateSearch(projectId: string, onSignedOut: OnSignedOut) {
  const [results, setResults] = useState<Results | null>(null);
  const [message, setMessage] = useState("");
  const [searching, setSearching] = useState(false);
  const searches = useRef(0);
  const open = useRef(true);
  useEffect(() => {
    open.current = true;
    return () => {
      open.current = false;
    };
  }, []);
  const search = async (text: string, cursor: string | null, before: Candidate[]) => {
    const ticket = ++searches.current;
    setSearching(true);
    setMessage("");
    const answer = await listResponsibleCandidates(projectId, text, cursor);
    if (!open.current || ticket !== searches.current) {
      return; // closed or superseded: the answer changes nothing
    }
    setSearching(false);
    if (answer.kind === "ok") {
      setResults({ items: [...before, ...answer.data.items], next: answer.data.next_cursor, text });
    } else if (answer.kind === "signed-out") {
      onSignedOut(answer.reason);
    } else {
      setResults(null);
      setMessage(
        answer.kind === "not-found" || answer.kind === "forbidden"
          ? "You cannot choose a responsible person for this project."
          : "The search failed. Try again.",
      );
    }
  };
  return { results, message, searching, search };
}

export function ResponsiblePicker({ projectId, idBase, chosen, onChange, disabled, onSignedOut }: ResponsiblePickerProps) {
  const [text, setText] = useState("");
  const candidates = useCandidateSearch(projectId, onSignedOut);
  const { results, message, searching } = candidates;
  const inputId = `${idBase}-search`;
  const inert = disabled || undefined;
  // Each action does nothing while the form saves.
  const choose = (person: ResponsiblePerson | null) => {
    if (!disabled) {
      onChange(person);
    }
  };
  const search = (query: string, cursor: string | null, before: Candidate[]) => {
    if (!disabled) {
      void candidates.search(query, cursor, before);
    }
  };
  return (
    <fieldset className="field">
      <legend>Responsible person</legend>
      <p id={`${idBase}-chosen`}>{personText(chosen)}</p>
      {chosen !== null && (
        <div className="actions">
          <Button variant="outline" type="button" aria-disabled={inert} onClick={() => choose(null)}>
            Clear responsible person
          </Button>
        </div>
      )}
      <label htmlFor={inputId}>Find a person</label>
      <div className="actions">
        <Input
          id={inputId}
          value={text}
          readOnly={disabled}
          aria-disabled={inert}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              search(text.trim(), null, []);
            }
          }}
        />
        <Button variant="outline" type="button" aria-disabled={searching || inert} onClick={() => search(text.trim(), null, [])}>
          Search people
        </Button>
      </div>
      {searching && <p role="status">Searching.</p>}
      {message !== "" && <p role="alert">{message}</p>}
      {results !== null && results.items.length === 0 && <p>No person found.</p>}
      {results !== null && results.items.length > 0 && (
        <ul aria-label="People found" role="list">
          {results.items.map((person) => (
            <li key={person.id} className="mb-1">
              <Button
                variant="outline"
                type="button"
                aria-pressed={chosen?.id === person.id}
                aria-disabled={inert}
                onClick={() => choose({ id: person.id, name: person.name, active: true })}
              >
                {`Choose ${person.name === "" ? "Unnamed user" : person.name}`}
              </Button>
            </li>
          ))}
        </ul>
      )}
      {results !== null && results.next !== null && (
        <Button variant="outline" type="button" aria-disabled={inert} onClick={() => search(results.text, results.next, results.items)}>
          Load more people
        </Button>
      )}
    </fieldset>
  );
}
