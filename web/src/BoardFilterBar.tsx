// Packet 024: the project board filter bar (KX-03, KX-01 item 3). Title or ID text, one assignment
// mode (Anyone, Me, Unassigned, Selected people) and the responsible teams. Different fields
// combine with AND, values within one field with OR. Every change applies at once, except the
// text, which applies with Apply or Enter. The server checks every value.
//
// Packet 076: a team board shows the project choices and the origin (Project or Operational work)
// in place of the teams (KX-03, DEC-44.9). A chosen project shows the note that the project filter
// excludes operational work.
//
// Packet 109 (I3-17, CF-13): the custom field filter controls come in as `children`, after the
// standard filters. The summary names their fields from `fieldNames`.
import { type FormEvent, type ReactNode, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";

import type { Person, ProjectRef } from "./boardApi";
import {
  ASSIGNMENT_LABELS,
  type AssignmentMode,
  type BoardFilters,
  type BoardKind,
  type FieldNames,
  NO_FILTERS,
  PROJECT_FILTER_NOTE,
  TEXT_MAX,
  cleanIds,
  filterSummary,
  isFiltered,
} from "./boardFilters";
import { ORIGIN_LABELS, type WorkOrigin } from "./myTasksApi";
import type { Team } from "./teamsApi";
import { personName } from "./taskApi";

export interface FilterOptions {
  people: Person[] | null;
  teams: Team[] | null;
  // Packet 076: the project choices of a team board. Null on a project board.
  projects: ProjectRef[] | null;
  failed: boolean;
}

interface BoardFilterBarProps {
  filters: BoardFilters;
  onChange: (filters: BoardFilters) => void;
  options: FilterOptions;
  open: boolean;
  onToggle: () => void;
  // Packet 076: the board kind decides the filters. A project board when absent.
  board?: BoardKind;
  // Packet 109: the custom field filter controls and the names for their summary.
  fieldNames?: FieldNames;
  children?: ReactNode;
}

const MODES = Object.keys(ASSIGNMENT_LABELS) as AssignmentMode[];

function toggled(ids: string[], id: string, on: boolean): string[] {
  return cleanIds(on ? [...ids, id] : ids.filter((item) => item !== id));
}

export function BoardFilterBar(props: BoardFilterBarProps) {
  const { filters, onChange, options, open, onToggle, board = "project", fieldNames, children } = props;
  const [text, setText] = useState(filters.text);
  // "Selected people" applies only with one person or more. Until then the select shows it.
  const [choosingPeople, setChoosingPeople] = useState(false);
  const mode = choosingPeople ? "people" : filters.assignment;
  const toggle = useRef<HTMLButtonElement>(null);
  const clear = () => {
    setText("");
    setChoosingPeople(false);
    onChange(NO_FILTERS);
    // Packet 105 (spec 063 item 3, KX-09): Clear filters removes its own button, so the focus goes
    // to the filter toggle next to it, not to the page.
    toggle.current?.focus();
  };
  const applyText = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    onChange({ ...filters, text });
  };
  const changeMode = (next: AssignmentMode) => {
    setChoosingPeople(next === "people" && filters.assignment !== "people");
    if (next !== "people") {
      onChange({ ...filters, assignment: next, people: [] });
    }
  };
  const changePerson = (id: string, on: boolean) => {
    const people = toggled(filters.assignment === "people" ? filters.people : [], id, on);
    setChoosingPeople(people.length === 0);
    onChange({ ...filters, assignment: people.length > 0 ? "people" : "anyone", people });
  };
  return (
    <div className="board-filters">
      <p className="filter-summary">
        {filterSummary(filters, options.people, options.teams, options.projects, fieldNames ?? null)}
      </p>
      {(filters.projects ?? []).length > 0 && <p className="filter-note">{PROJECT_FILTER_NOTE}</p>}
      <div className="actions">
        <Button
          ref={toggle}
          variant="outline"
          type="button"
          aria-expanded={open}
          aria-controls="board-filter-controls"
          onClick={onToggle}
        >
          {open ? "Hide filters" : "Show filters"}
        </Button>
        {isFiltered(filters) && (
          <Button variant="outline" type="button" onClick={clear}>
            Clear filters
          </Button>
        )}
      </div>
      {open && (
        <div id="board-filter-controls" className="filter-controls">
          <form className="filter-text" onSubmit={applyText}>
            <label>
              Title or ID{" "}
              <Input
                type="search"
                value={text}
                maxLength={TEXT_MAX}
                onChange={(event) => setText(event.target.value)}
              />
            </label>
            <Button type="submit">Apply</Button>
          </form>
          <label>
            Assigned to{" "}
            <NativeSelect value={mode} onChange={(event) => changeMode(event.target.value as AssignmentMode)}>
              {MODES.map((value) => (
                <option key={value} value={value}>
                  {ASSIGNMENT_LABELS[value]}
                </option>
              ))}
            </NativeSelect>
          </label>
          {mode === "people" && (
            <Choices
              legend="People"
              items={options.people?.map((person) => ({ id: person.id, name: personName(person) }))}
              chosen={filters.assignment === "people" ? filters.people : []}
              failed={options.failed}
              onChange={changePerson}
            />
          )}
          {board === "project" ? (
            <Choices
              legend="Responsible team"
              items={options.teams?.map((team) => ({
                id: team.id,
                name: team.retired ? `${team.name} (retired)` : team.name,
              }))}
              chosen={filters.teams}
              failed={options.failed}
              onChange={(id, on) => onChange({ ...filters, teams: toggled(filters.teams, id, on) })}
            />
          ) : (
            <TeamBoardChoices filters={filters} onChange={onChange} options={options} />
          )}
          {children}
          {options.failed && <p role="alert">The filter options could not be loaded.</p>}
        </div>
      )}
    </div>
  );
}

interface TeamBoardChoicesProps {
  filters: BoardFilters;
  onChange: (filters: BoardFilters) => void;
  options: FilterOptions;
}

// Packet 076 (KX-03): the origin and the projects of a team board. Without an origin, both
// origins show. The project choices are readable unarchived projects only (D-06).
function TeamBoardChoices({ filters, onChange, options }: TeamBoardChoicesProps) {
  const projects = filters.projects ?? [];
  const changeOrigin = (value: string) => {
    const origin = value === "project" || value === "operational" ? value : undefined;
    onChange({ ...filters, origin });
  };
  return (
    <>
      <label>
        Origin{" "}
        <NativeSelect value={filters.origin ?? ""} onChange={(event) => changeOrigin(event.target.value)}>
          <option value="">Project and operational work</option>
          {(Object.keys(ORIGIN_LABELS) as WorkOrigin[]).map((value) => (
            <option key={value} value={value}>
              {ORIGIN_LABELS[value]}
            </option>
          ))}
        </NativeSelect>
      </label>
      <Choices
        legend="Project"
        items={options.projects?.map((project) => ({
          id: project.id,
          name: `${project.name} (${project.display_id})`,
        }))}
        chosen={projects}
        failed={options.failed}
        onChange={(id, on) => onChange({ ...filters, projects: toggled(projects, id, on) })}
      />
    </>
  );
}

interface ChoicesProps {
  legend: string;
  items: { id: string; name: string }[] | undefined;
  chosen: string[];
  failed: boolean;
  onChange: (id: string, on: boolean) => void;
}

// A group of checkboxes. OR within the group.
function Choices({ legend, items, chosen, failed, onChange }: ChoicesProps) {
  return (
    <fieldset className="filter-choices">
      <legend>{legend}</legend>
      {items === undefined && !failed && <p>Loading.</p>}
      {items?.length === 0 && <p>None.</p>}
      {items?.map((item) => (
        <label key={item.id}>
          <input
            type="checkbox"
            checked={chosen.includes(item.id)}
            onChange={(event) => onChange(item.id, event.target.checked)}
          />{" "}
          {item.name}
        </label>
      ))}
    </fieldset>
  );
}
