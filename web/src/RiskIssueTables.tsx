// Packet 162 (spec 147 section b, AT-98.20, AC-20): the tables of the risks and issues register.
// - The register: one row for each non-withdrawn risk/issue with its `RI-` ID, kind, title,
//   status, responsible person and update time, and a button that opens its detail.
// - The administrator list of withdrawn records, each with the withdrawal time, the actor, the
//   reason, Restore and Revisions. The `include_withdrawn` pages hold every record, so the list
//   shows only the withdrawn ones.
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

import { type DetailControls, STATUS_BADGES } from "./RiskIssueDetail";
import { KIND_LABELS, RISK_STATUS_LABELS, type RiskIssueView, personText } from "./riskIssuesApi";
import { TableScroll } from "./TableScroll";
import { serverTime } from "./TaskActivity";
import type { PagedList } from "./usePagedList";

interface ListStateProps {
  list: PagedList<RiskIssueView>;
  empty: string;
  count: number;
  // The message of a page with no row when a further page exists.
  emptyPage?: string;
}

function ListState({ list, empty, count, emptyPage }: ListStateProps) {
  const { shown, problem } = list;
  return (
    <>
      {problem !== "" && <p role="alert">{problem}</p>}
      {shown === null && problem === "" && <p>Loading.</p>}
      {shown !== null && count === 0 && shown.cursor === null && <p>{empty}</p>}
      {shown !== null && count === 0 && shown.cursor !== null && emptyPage !== undefined && <p>{emptyPage}</p>}
    </>
  );
}

function MoreButton({ list, text }: { list: PagedList<RiskIssueView>; text: string }) {
  if (list.shown === null || list.shown.cursor === null) {
    return null;
  }
  return (
    <Button variant="outline" type="button" aria-disabled={list.loadingMore || undefined} onClick={() => void list.more()}>
      {text}
    </Button>
  );
}

function RegisterRow({ record, onOpen }: { record: RiskIssueView; onOpen: (record: RiskIssueView) => void }) {
  return (
    <tr>
      <th scope="row">{record.display_id}</th>
      <td>{KIND_LABELS[record.kind] ?? record.kind}</td>
      <td className="break-words">
        {record.title}
        {record.edited_at !== null && (
          <>
            {" "}
            <Badge>Edited</Badge>
          </>
        )}
      </td>
      <td>
        <Badge variant={STATUS_BADGES[record.status]}>{RISK_STATUS_LABELS[record.status] ?? record.status}</Badge>
      </td>
      <td>{personText(record.responsible_person)}</td>
      <td>
        <time dateTime={record.updated_at}>{serverTime(record.updated_at)}</time>
      </td>
      <td>
        <Button variant="outline" type="button" aria-label={`Open ${record.display_id}`} onClick={() => onOpen(record)}>
          Open
        </Button>
      </td>
    </tr>
  );
}

export function RegisterTable({ list, onOpen }: { list: PagedList<RiskIssueView>; onOpen: (record: RiskIssueView) => void }) {
  const items = list.shown?.items ?? [];
  return (
    <>
      <ListState list={list} empty="No risk or issue matches the filters." count={items.length} />
      {items.length > 0 && (
        <TableScroll label="Risks and issues table">
          <table aria-label="Risks and issues register">
            <thead>
              <tr>
                <th scope="col">ID</th>
                <th scope="col">Kind</th>
                <th scope="col">Title</th>
                <th scope="col">Status</th>
                <th scope="col">Responsible person</th>
                <th scope="col">Updated</th>
                <th scope="col">Details</th>
              </tr>
            </thead>
            <tbody>
              {items.map((record) => (
                <RegisterRow key={record.id} record={record} onOpen={onOpen} />
              ))}
            </tbody>
          </table>
        </TableScroll>
      )}
      <MoreButton list={list} text="Load more risks and issues" />
    </>
  );
}

function WithdrawnRow({ record, controls }: { record: RiskIssueView; controls: DetailControls }) {
  const { withdrawal } = record;
  return (
    <tr>
      <th scope="row">{record.display_id}</th>
      <td>{KIND_LABELS[record.kind] ?? record.kind}</td>
      <td className="break-words">{record.title}</td>
      <td>
        {withdrawal !== null && (
          <>
            <time dateTime={withdrawal.withdrawn_at}>{serverTime(withdrawal.withdrawn_at)}</time>
            {` by ${withdrawal.withdrawn_by.name}`}
          </>
        )}
      </td>
      <td className="whitespace-pre-wrap break-words">{withdrawal?.reason ?? ""}</td>
      <td>
        <div className="actions">
          <Button variant="outline" type="button" aria-label={`Restore ${record.display_id}`} onClick={(event) => controls.open("restore", record, event.currentTarget)}>
            Restore
          </Button>
          <Button variant="outline" type="button" aria-label={`Revisions ${record.display_id}`} onClick={(event) => controls.open("revisions", record, event.currentTarget)}>
            Revisions
          </Button>
        </div>
      </td>
    </tr>
  );
}

interface WithdrawnProps {
  open: boolean;
  setOpen: (open: boolean) => void;
  list: PagedList<RiskIssueView>;
  controls: DetailControls;
}

// AC-20: the administrator list of withdrawn risks and issues.
export function WithdrawnRegister({ open, setOpen, list, controls }: WithdrawnProps) {
  const items = (list.shown?.items ?? []).filter((record) => record.withdrawn);
  return (
    <div className="grid gap-2">
      <h4>Withdrawn risks and issues</h4>
      <div className="actions">
        <Button variant="outline" type="button" aria-expanded={open} onClick={() => setOpen(!open)}>
          {open ? "Hide withdrawn risks and issues" : "Show withdrawn risks and issues"}
        </Button>
      </div>
      {open && (
        <>
          <ListState
            list={list}
            empty="No withdrawn risk or issue."
            emptyPage="No withdrawn risk or issue on this page."
            count={items.length}
          />
          {items.length > 0 && (
            <TableScroll label="Withdrawn risks and issues table">
              <table aria-label="Withdrawn risks and issues">
                <thead>
                  <tr>
                    <th scope="col">ID</th>
                    <th scope="col">Kind</th>
                    <th scope="col">Title</th>
                    <th scope="col">Withdrawn</th>
                    <th scope="col">Reason</th>
                    <th scope="col">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((record) => (
                    <WithdrawnRow key={record.id} record={record} controls={controls} />
                  ))}
                </tbody>
              </table>
            </TableScroll>
          )}
          <MoreButton list={list} text="Load more withdrawn risks and issues" />
        </>
      )}
    </div>
  );
}
