// Packet 017, review round 3: the one rule of the board. Every board request runs in this queue,
// one at a time, in the order it was started. A unit starts at once when the queue is idle, and
// after the unit before it otherwise. `busy` is true while a unit runs or waits.
import { useCallback, useRef, useState } from "react";

export type Run = <T>(work: () => Promise<T>) => Promise<T>;

export function useSerialQueue(): { busy: boolean; run: Run } {
  const tail = useRef<Promise<unknown>>(Promise.resolve());
  const count = useRef(0);
  const [pending, setPending] = useState(0);

  const run = useCallback(<T,>(work: () => Promise<T>): Promise<T> => {
    const idle = count.current === 0;
    count.current += 1;
    setPending(count.current);
    // The Promise constructor calls `work` at once and turns a throw into a rejection.
    const result = idle ? new Promise<T>((resolve) => resolve(work())) : tail.current.then(work);
    // A failed unit does not stop the queue.
    const settled = result.then(
      () => undefined,
      () => undefined,
    );
    tail.current = settled;
    void settled.then(() => {
      count.current -= 1;
      setPending(count.current);
    });
    return result;
  }, []);

  return { busy: pending > 0, run };
}
