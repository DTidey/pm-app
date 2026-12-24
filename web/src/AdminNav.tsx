// Packet 018: the links between the administration screens.
import { Link } from "./Link";
import { ADMIN_FIELDS_PATH, ADMIN_TEAMS_PATH, ADMIN_USERS_PATH, type Navigate, PROJECTS_PATH } from "./route";

export function AdminNav({ navigate }: { navigate: Navigate }) {
  return (
    <nav aria-label="Administration" className="actions">
      <Link to={ADMIN_USERS_PATH} navigate={navigate}>
        Users
      </Link>
      <Link to={ADMIN_TEAMS_PATH} navigate={navigate}>
        Teams
      </Link>
      <Link to={ADMIN_FIELDS_PATH} navigate={navigate}>
        Fields
      </Link>
      <Link to={PROJECTS_PATH} navigate={navigate}>
        All projects
      </Link>
    </nav>
  );
}
