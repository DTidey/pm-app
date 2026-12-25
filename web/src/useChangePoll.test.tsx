// Packet 117 round 2: a timed read that rejects does not stop the poll and leaves no unhandled
// rejection. The next read comes after the next delay.
import { act, cleanup, render } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { POLL_DELAYS_MS, useChangePoll } from "./useChangePoll";

afterEach(() => {
  vi.useRealTimers();
  cleanup();
});

function Poller({ refetch }: { refetch: () => Promise<void> }) {
  useChangePoll(true, refetch);
  return null;
}

// The Node process of the test run. The web tsconfig has no Node types, so a narrow type here.
interface RejectionEvents {
  on(event: "unhandledRejection", listener: (reason: unknown) => void): void;
  off(event: "unhandledRejection", listener: (reason: unknown) => void): void;
}
const node = (globalThis as unknown as { process: RejectionEvents }).process;

async function pass(ms: number) {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
}

test("adversarial: a rejected read keeps the poll going with the next delay", async () => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  const unhandled = vi.fn();
  node.on("unhandledRejection", unhandled);
  try {
    const refetch = vi
      .fn<() => Promise<void>>()
      .mockRejectedValueOnce(new Error("read failed"))
      .mockResolvedValue(undefined);
    render(<Poller refetch={refetch} />);
    await pass(POLL_DELAYS_MS[0]);
    expect(refetch).toHaveBeenCalledTimes(1);
    await pass(POLL_DELAYS_MS[1] - 1);
    expect(refetch).toHaveBeenCalledTimes(1);
    await pass(1);
    expect(refetch).toHaveBeenCalledTimes(2);
    await pass(POLL_DELAYS_MS[2]);
    expect(refetch).toHaveBeenCalledTimes(3);
    expect(unhandled).not.toHaveBeenCalled();
  } finally {
    node.off("unhandledRejection", unhandled);
  }
});
