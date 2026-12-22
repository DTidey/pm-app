// Packet 073 round 2 (AC-29 rule 7, DEC-29.5): the screens of an ended session are inert from the
// session end until the App commits the next view. No user action reaches them, no live work of
// the old session runs, and no old-session component writes the history state or the storage that
// the purge cleared. Nothing here changes the document, so freezing renders nothing.

// The user input events that can change a screen. A window capture listener runs before the
// listeners of React on its root element, so a stopped event reaches no screen.
const BLOCKED_EVENTS = [
  "auxclick",
  "beforeinput",
  "change",
  "click",
  "contextmenu",
  "dblclick",
  "dragend",
  "dragenter",
  "dragover",
  "dragstart",
  "drop",
  "input",
  "keydown",
  "keypress",
  "keyup",
  "mousedown",
  "mouseup",
  "paste",
  "pointerdown",
  "pointerup",
  "submit",
  "touchend",
  "touchstart",
] as const;

const LISTEN: AddEventListenerOptions = { capture: true, passive: false };

let frozen = false;
const hooks = new Set<() => void>();

function block(event: Event): void {
  event.stopImmediatePropagation();
  if (event.cancelable) {
    event.preventDefault();
  }
}

export function sessionFrozen(): boolean {
  return frozen;
}

// Stops the old-session work now, in this call. Each registered hook runs once for each freeze.
export function freezeSession(): void {
  if (frozen) {
    return;
  }
  frozen = true;
  for (const type of BLOCKED_EVENTS) {
    window.addEventListener(type, block, LISTEN);
  }
  for (const hook of [...hooks]) {
    hook();
  }
}

// The App calls this after it committed the view that follows the session end.
export function thawSession(): void {
  if (!frozen) {
    return;
  }
  frozen = false;
  for (const type of BLOCKED_EVENTS) {
    window.removeEventListener(type, block, LISTEN);
  }
}

// Old-session work that must stop at a freeze, for example the live client. Returns the function
// that removes the hook.
export function onSessionFreeze(hook: () => void): () => void {
  hooks.add(hook);
  return () => {
    hooks.delete(hook);
  };
}
