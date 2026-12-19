// Packet 037: the search form in the user bar (FND-01). Enter or "Search" submits. The term
// goes to the app memory only, never into the address (DEC-29.5).
import { type FormEvent, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import { TERM_MAX } from "./searchApi";

interface SearchFormProps {
  // AC-02: a Portfolio viewer finds projects only, so the label says so.
  readsTasks: boolean;
  initial: string;
  onSearch: (term: string) => void;
}

export function searchLabel(readsTasks: boolean): string {
  return readsTasks ? "Search projects and tasks" : "Search projects";
}

export function SearchForm({ readsTasks, initial, onSearch }: SearchFormProps) {
  const [text, setText] = useState(initial);
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onSearch(text.trim());
  };
  return (
    <form role="search" className="search-form" onSubmit={submit}>
      <label>
        {searchLabel(readsTasks)}{" "}
        <Input
          type="search"
          value={text}
          maxLength={TERM_MAX}
          onChange={(event) => setText(event.target.value)}
        />
      </label>
      <Button variant="outline" type="submit">
        Search
      </Button>
    </form>
  );
}
