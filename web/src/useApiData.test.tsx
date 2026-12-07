// Packet 013, round 3: reload() resolves when the newest request has its answer, also when the
// caller's own older request never answers. A superseded answer is dropped.
import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { ApiResult, Interaction } from "./api";
import { type ReloadKind, useApiData } from "./useApiData";

afterEach(cleanup);

type Answer = ApiResult<string>;

function controlledLoader() {
  const pending: ((answer: Answer) => void)[] = [];
  const load = vi.fn((_interaction: Interaction) => new Promise<Answer>((r) => pending.push(r)));
  return { load, pending };
}

const NEVER = Symbol("still waiting");

function settledSoon(promise: Promise<ReloadKind>) {
  return Promise.race([promise, new Promise((r) => setTimeout(() => r(NEVER), 50))]);
}

test("a stalled older reload resolves when the newer one answers OK", async () => {
  const { load, pending } = controlledLoader();
  const { result } = renderHook(() => useApiData(load, () => undefined));
  await act(async () => pending[0]({ kind: "ok", data: "first" }));
  let older!: Promise<ReloadKind>;
  let newer!: Promise<ReloadKind>;
  act(() => {
    older = result.current.reload("background");
    newer = result.current.reload("background");
  });
  await act(async () => pending[2]({ kind: "ok", data: "newest" }));
  // Packet 017 review round 1: the callers get the kind of the newest answer.
  expect(await settledSoon(older)).toBe("ok");
  expect(await settledSoon(newer)).toBe("ok");
  expect(result.current.result).toEqual({ kind: "ok", data: "newest" });
  // The stalled answer arrives late and is dropped.
  await act(async () => pending[1]({ kind: "ok", data: "stale" }));
  expect(result.current.result).toEqual({ kind: "ok", data: "newest" });
});

// Adversarial: the newer request fails while the older one stays pending.
test("a stalled older reload resolves when the newer one fails, and the failure shows", async () => {
  const { load, pending } = controlledLoader();
  const { result } = renderHook(() => useApiData(load, () => undefined));
  await act(async () => pending[0]({ kind: "ok", data: "first" }));
  let older!: Promise<ReloadKind>;
  act(() => {
    older = result.current.reload("background");
    void result.current.reload("background");
  });
  await act(async () => pending[2]({ kind: "failed" }));
  expect(await settledSoon(older)).toBe("failed");
  expect(result.current.result).toEqual({ kind: "failed" });
});

test("a reload waits while the newest request has no answer", async () => {
  const { load, pending } = controlledLoader();
  const { result } = renderHook(() => useApiData(load, () => undefined));
  await act(async () => pending[0]({ kind: "ok", data: "first" }));
  let older!: Promise<ReloadKind>;
  act(() => {
    older = result.current.reload("background");
    void result.current.reload("background");
  });
  await act(async () => pending[1]({ kind: "ok", data: "stale" }));
  expect(await settledSoon(older)).toBe(NEVER);
  expect(result.current.result).toEqual({ kind: "ok", data: "first" });
});

test("an unmount releases every waiting caller and sends nothing more", async () => {
  const { load, pending } = controlledLoader();
  const { result, unmount } = renderHook(() => useApiData(load, () => undefined));
  let waiting!: Promise<ReloadKind>;
  act(() => {
    waiting = result.current.reload("background");
  });
  unmount();
  expect(await settledSoon(waiting)).toBe("unmounted");
  await result.current.reload("background");
  await waitFor(() => expect(load).toHaveBeenCalledTimes(2));
  expect(pending).toHaveLength(2);
});
