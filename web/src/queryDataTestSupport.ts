// Packet 137 (AT-107.17): a direct read of the stored query data of a rendered tab. The app keeps
// its query data in the hook states of `useBoard`, `useFilterOptions` and `useTaskPage` (log 122).
// It has no other query cache. The test reads the hook states of every component under a tab
// element from the current React fiber tree and returns every string that they hold.
//
// The read uses React internals: the `__reactContainer$` key of the render container, the fiber
// fields `child`, `sibling`, `stateNode` and `memoizedState`, and the hook list (`next`). The
// control of the test (every R value found before the loss) fails if a React update changes them.

type Fiber = {
  child: Fiber | null;
  sibling: Fiber | null;
  stateNode: unknown;
  type: unknown;
  memoizedState: unknown;
};

type Hook = { memoizedState: unknown; next: Hook | null };

function rootFiber(container: HTMLElement): Fiber {
  const key = Object.keys(container).find((name) => name.startsWith("__reactContainer$"));
  if (key === undefined) {
    throw new Error("The container holds no React root.");
  }
  // The fiber of the container key can be the alternate. The FiberRoot names the current tree.
  const first = (container as unknown as Record<string, Fiber>)[key];
  return (first.stateNode as { current: Fiber }).current;
}

function* fibersUnder(fiber: Fiber | null): Generator<Fiber> {
  for (let node = fiber; node !== null; node = node.sibling) {
    yield node;
    yield* fibersUnder(node.child);
  }
}

function hostFiber(container: HTMLElement, element: Element): Fiber {
  for (const fiber of fibersUnder(rootFiber(container))) {
    if (fiber.stateNode === element) {
      return fiber;
    }
  }
  throw new Error("The element is not in the current React tree.");
}

// A fiber is an internal object, not data. A DOM node is the view, which the test reads apart.
function skipped(value: object): boolean {
  return value instanceof Node || ("stateNode" in value && "return" in value);
}

function collect(value: unknown, strings: string[], seen: Set<object>): void {
  if (typeof value === "string") {
    strings.push(value);
    return;
  }
  if (typeof value !== "object" || value === null || seen.has(value) || skipped(value)) {
    return;
  }
  seen.add(value);
  if (value instanceof Map) {
    value.forEach((item, key) => {
      collect(key, strings, seen);
      collect(item, strings, seen);
    });
    return;
  }
  const items = value instanceof Set || Array.isArray(value) ? [...value] : Object.entries(value).flat();
  items.forEach((item) => collect(item, strings, seen));
}

// Every string in the hook states (function components) and the states (other fibers) under the
// element. Only `memoizedState` of each hook counts: it is the state that the last render used.
// Functions are skipped, because a closure is not readable. The `shown` closure of `useBoard`
// holds the same answer as its `result` state, because `apply` sets both.
export function storedStrings(container: HTMLElement, element: Element): string[] {
  const strings: string[] = [];
  const seen = new Set<object>();
  for (const fiber of fibersUnder(hostFiber(container, element).child)) {
    const state = fiber.memoizedState;
    if (typeof fiber.type === "string" || typeof state !== "object" || state === null) {
      continue;
    }
    // A function component (also inside memo or forwardRef) keeps a list of hooks.
    if ("next" in state && "memoizedState" in state) {
      for (let hook: Hook | null = state as Hook; hook !== null; hook = hook.next) {
        collect(hook.memoizedState, strings, seen);
      }
    } else {
      collect(state, strings, seen);
    }
  }
  return strings;
}
