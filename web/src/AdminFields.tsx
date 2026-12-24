// Packet 099 (01 section 6.1, CF-01, DEC-15, AC-23): the organisation task fields. Administrators
// only, as the other admin screens: App renders it under the packet 018 rule, and every request
// goes through adminRequest(), so a 401 or 403 closes the admin screens at once.
import { useRef } from "react";

import { adminRequest } from "./adminSession";
import { AdminNav } from "./AdminNav";
import type { Me, OnSignedOut } from "./api";
import { FieldManager } from "./FieldManager";
import type { Navigate } from "./route";

interface AdminFieldsProps {
  me: Me;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
  onSessionChanged: () => void;
}

export function AdminFields({ me, navigate, onSignedOut }: AdminFieldsProps) {
  const heading = useRef<HTMLHeadingElement>(null);
  return (
    <section aria-labelledby="admin-fields-heading">
      <h2 id="admin-fields-heading" ref={heading} tabIndex={-1}>
        Fields
      </h2>
      <AdminNav navigate={navigate} />
      <p>Organisation fields on tasks. They show on the tasks of every project.</p>
      <FieldManager
        tier="organisation"
        projectId={null}
        send={adminRequest}
        me={me}
        onSignedOut={onSignedOut}
        heading={() => heading.current}
      />
    </section>
  );
}
