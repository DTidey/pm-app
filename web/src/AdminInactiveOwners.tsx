// Packet 096 (ON-02, DEC-52.9): the read-only list of projects owned by suspended or
// role-ineligible people (AC-04). Owner transfer stays in Increment 4 (AT-19). The list loads on
// request, so the users screen sends its packet 018 requests only.
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";

import { adminRequest } from "./adminSession";
import type { ApiResult, OnSignedOut } from "./api";
import { LIFECYCLE_LABELS, type LifecycleStatus } from "./labels";
import { TableScroll } from "./TableScroll";

export interface InactiveOwnerProject {
  id: string;
  display_id: string;
  name: string;
  lifecycle_status: LifecycleStatus;
  archived: boolean;
  owner: { id: string; name: string };
  owner_state: "suspended" | "not_contributor";
}

interface Page {
  items: InactiveOwnerProject[];
  total: number;
  next_cursor: string | null;
}

const PATH = "/api/v1/admin/inactive-owner-projects";

// Every page, in one session (packet 051 round 2: adminRequest refuses after a session change).
export async function listInactiveOwners(): Promise<ApiResult<InactiveOwnerProject[]>> {
  const items: InactiveOwnerProject[] = [];
  let cursor: string | null = null;
  do {
    const after: string = cursor === null ? "" : `&cursor=${encodeURIComponent(cursor)}`;
    const page: ApiResult<Page> = await adminRequest<Page>(`${PATH}?limit=200${after}`, {
      interaction: "user",
    });
    if (page.kind !== "ok") {
      return page;
    }
    items.push(...page.data.items);
    cursor = page.data.next_cursor;
  } while (cursor !== null);
  return { kind: "ok", data: items };
}

const OWNER_STATES: Record<InactiveOwnerProject["owner_state"], string> = {
  suspended: "Suspended",
  not_contributor: "Not a Contributor",
};

export function InactiveOwners({ onSignedOut }: { onSignedOut: OnSignedOut }) {
  const [open, setOpen] = useState(false);
  return (
    <section className="panel" aria-labelledby="inactive-owners-heading">
      <h3 id="inactive-owners-heading">Projects with an inactive owner</h3>
      <p>
        The owner of these projects is suspended or is not a Contributor. The owner cannot use
        owner powers. Owner transfer comes in a later release.
      </p>
      {open ? (
        <OwnerList onSignedOut={onSignedOut} />
      ) : (
        <Button variant="outline" type="button" onClick={() => setOpen(true)}>
          Show the projects
        </Button>
      )}
    </section>
  );
}

function OwnerList({ onSignedOut }: { onSignedOut: OnSignedOut }) {
  const [result, setResult] = useState<ApiResult<InactiveOwnerProject[]> | null>(null);
  useEffect(() => {
    let live = true;
    void listInactiveOwners().then((answer) => {
      if (!live) {
        return;
      }
      if (answer.kind === "signed-out") {
        onSignedOut(answer.reason);
        return;
      }
      setResult(answer);
    });
    return () => {
      live = false;
    };
  }, [onSignedOut]);
  if (result === null) {
    return <p>Loading.</p>;
  }
  if (result.kind !== "ok") {
    return <p role="alert">The projects could not be loaded. Reload the page.</p>;
  }
  if (result.data.length === 0) {
    return <p role="status">No project has an inactive owner.</p>;
  }
  return <OwnerTable items={result.data} />;
}

function OwnerTable({ items }: { items: InactiveOwnerProject[] }) {
  return (
    <TableScroll label="Projects with an inactive owner table">
      <table>
        <thead>
          <tr>
            <th scope="col">Project</th>
            <th scope="col">Status</th>
            <th scope="col">Owner</th>
            <th scope="col">Owner state</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.id}>
              <td>
                {item.name} ({item.display_id})
              </td>
              <td>
                {LIFECYCLE_LABELS[item.lifecycle_status]}
                {item.archived ? ", archived" : ""}
              </td>
              <td>{item.owner.name || "Unnamed user"}</td>
              <td>{OWNER_STATES[item.owner_state]}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </TableScroll>
  );
}
