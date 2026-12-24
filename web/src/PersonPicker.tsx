// Packet 100 (CF-16, CF-08, AC-26, AT-122): the person picker of a person field. The user searches
// by name, page by page (20 for each page, packets 094 and 102), and adds people. The chosen
// people show with their current names, and a stored inactive person shows as inactive. The
// picker offers only the people of the server answer, which holds enabled users only, so an
// inactive person is never offered for a new selection. A single field holds one person, so a
// new choice replaces the old one. A multiple field holds at most 20.
//
// Every search goes through `send`, the page rule of the caller. An answer that arrives after a
// purge of the field values (`stale`) or after the picker closed changes nothing.
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import type { ApiResult } from "./api";
import { type FieldShape, PEOPLE_MAX, cardinality, personLabel } from "./customFields";
import { type PeoplePage, type PersonCandidate, type PickerRecord, searchPeople } from "./peopleApi";
import type { FieldPerson } from "./taskApi";

export type Send = <T>(call: () => Promise<ApiResult<T>>) => Promise<ApiResult<T> | null>;

interface PersonPickerProps {
  field: FieldShape & { field_id: string };
  // The ID prefix of the controls, unique on the page
  idBase: string;
  record: PickerRecord;
  chosen: FieldPerson[];
  onChange: (chosen: FieldPerson[]) => void;
  disabled: boolean;
  send: Send;
  // True when a purge happened after the search started (purge generation)
  stale?: () => boolean;
}

interface Results {
  items: PersonCandidate[];
  next: string | null;
  text: string;
}

function candidateLabel(person: PersonCandidate): string {
  const name = person.name === "" ? "Unnamed user" : person.name;
  return person.teams.length === 0 ? name : `${name} (${person.teams.join(", ")})`;
}

export function PersonPicker(props: PersonPickerProps) {
  const { field, idBase, record, chosen, onChange, disabled, send, stale } = props;
  const [text, setText] = useState("");
  const [results, setResults] = useState<Results | null>(null);
  const [message, setMessage] = useState("");
  const [searching, setSearching] = useState(false);
  const open = useRef(true);
  const searches = useRef(0);
  useEffect(() => {
    open.current = true;
    return () => {
      open.current = false;
    };
  }, []);
  const single = cardinality(field) === "single";
  const full = !single && chosen.length >= PEOPLE_MAX;

  const search = async (cursor: string | null, query: string) => {
    const ticket = ++searches.current;
    setSearching(true);
    setMessage("");
    const answer = await send(() => searchPeople(field.field_id, record, query, cursor, "user"));
    if (!open.current || ticket !== searches.current) {
      return; // closed or superseded: the answer changes nothing
    }
    setSearching(false);
    if (stale?.() ?? false) {
      return; // purged after the search started: the answer offers nobody
    }
    if (answer === null || answer.kind === "signed-out") {
      return;
    }
    if (answer.kind !== "ok") {
      setMessage(answer.kind === "not-found" ? "You cannot choose people for this field." : "The search failed. Try again.");
      return;
    }
    const page: PeoplePage = answer.data;
    const before = cursor === null ? [] : (results?.items ?? []);
    setResults({ items: [...before, ...page.items], next: page.next_cursor, text: query });
    if (page.items.length === 0 && cursor === null) {
      setMessage("No people match.");
    }
  };

  const choose = (person: PersonCandidate) => {
    const added: FieldPerson = { id: person.id, name: person.name, active: true };
    onChange(single ? [added] : [...chosen, added]);
  };
  const offered = (results?.items ?? []).filter((person) => !chosen.some((item) => item.id === person.id));
  const searchId = `${idBase}-search`;
  return (
    <div className="person-picker">
      <ul className="chosen-people" role="list" aria-label={`Chosen people for ${field.label}`}>
        {chosen.length === 0 && <li>No person chosen.</li>}
        {chosen.map((person) => (
          <li key={person.id}>
            {personLabel(person)}{" "}
            <Button
              variant="ghost"
              size="xs"
              type="button"
              disabled={disabled}
              aria-label={`Remove ${personLabel(person)}`}
              onClick={() => onChange(chosen.filter((item) => item.id !== person.id))}
            >
              Remove
            </Button>
          </li>
        ))}
      </ul>
      {full && <p>{`${PEOPLE_MAX} people are chosen. Remove a person to add another.`}</p>}
      <label htmlFor={searchId}>{`Search people for ${field.label}`}</label>
      <div className="actions">
        <Input
          id={searchId}
          value={text}
          disabled={disabled}
          onChange={(event) => setText(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              void search(null, text);
            }
          }}
        />
        <Button variant="outline" type="button" disabled={disabled || searching} onClick={() => void search(null, text)}>
          Search
        </Button>
      </div>
      <p role="status">{searching ? "Searching." : message}</p>
      {offered.length > 0 && (
        <ul className="people-results" role="list" aria-label={`People for ${field.label}`}>
          {offered.map((person) => (
            <li key={person.id}>
              <Button
                variant="outline"
                size="xs"
                type="button"
                disabled={disabled || full}
                onClick={() => choose(person)}
              >
                {`Choose ${candidateLabel(person)}`}
              </Button>
            </li>
          ))}
        </ul>
      )}
      {results !== null && results.next !== null && (
        <Button
          variant="outline"
          size="sm"
          type="button"
          disabled={disabled || searching}
          onClick={() => void search(results.next, results.text)}
        >
          More people
        </Button>
      )}
    </div>
  );
}
