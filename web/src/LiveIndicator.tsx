// Packet 029 (RT-02, KX-01): the connection indicator replaces the last-refresh time. It shows
// Live, or Reconnecting with the time of the last update received. It is plain text, not a live
// region, so a short reconnect does not interrupt a screen reader.

function clock(time: number): string {
  const date = new Date(time);
  return [date.getHours(), date.getMinutes(), date.getSeconds()]
    .map((part) => String(part).padStart(2, "0"))
    .join(":");
}

export function liveText(live: boolean, updatedAt: number | null): string {
  if (live) {
    return "Live";
  }
  return updatedAt === null ? "Reconnecting." : `Reconnecting. Last update at ${clock(updatedAt)}.`;
}

export function LiveIndicator({ live, updatedAt }: { live: boolean; updatedAt: number | null }) {
  return <p className="live-indicator">{liveText(live, updatedAt)}</p>;
}
