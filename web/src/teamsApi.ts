// Packet 013: the teams that a new task can name (packet 009 route).
import { type ApiResult, type Interaction, requestJson } from "./api";

export interface Team {
  id: string;
  name: string;
  retired: boolean;
}

interface TeamPage {
  items: Team[];
}

// The API refuses a retired team as the responsible team of a new task (packet 012), so the
// select never offers one. Administrators see retired teams in the list.
export async function listUsableTeams(interaction: Interaction): Promise<ApiResult<Team[]>> {
  const result = await requestJson<TeamPage>("/api/v1/teams?limit=200", { interaction });
  if (result.kind !== "ok") {
    return result;
  }
  return { kind: "ok", data: result.data.items.filter((team) => !team.retired) };
}
