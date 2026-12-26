// Packet 033, round 2 (finding 1): the paint checks of browser B, as pure functions. The
// watcher of at130.spec.ts reads the document of B into a view and calls `satisfied()`. The
// function is copied into the page as text, so it uses no import and no outer name.
// tests/test_e2e_measure.py runs it in Node with fixed views.
//
// view: { todo: string[], inProgress: string[], heading: string | null }
//   todo, inProgress: the task IDs of the cards that B shows, in column order
//   heading: the text of the task heading of B, "<title> (<display ID>)"
// target: { id: string, title?: string }
//
// Each check is true only for the change of this step:
// - "moved": A moved the target from To Do to the top of In Progress. The card shows in In
//   Progress and no longer in To Do. A card that only leaves To Do does not count.
// - "top": A reordered the target to the top of To Do. It is the first card of To Do.
// - "title": A saved this exact title. A title that only starts with it does not count.
// - "left" (packet 126): A moved the target out of To Do, and B showed it there when the step
//   armed the check. To Do still shows other cards, so an empty column during a load does not count.
// The workload never writes the reserved cards and never reorders the measured board (spec 033).
export function satisfied(check, view, target) {
  if (check === "moved") {
    return view.inProgress.includes(target.id) && !view.todo.includes(target.id);
  }
  if (check === "top") {
    return view.todo.length > 0 && view.todo[0] === target.id;
  }
  if (check === "left") {
    return view.todo.length > 0 && !view.todo.includes(target.id);
  }
  if (check === "title") {
    if (view.heading === null || typeof target.title !== "string") return false;
    return view.heading.replace(/ \([A-Z]+-[0-9]+\)$/, "") === target.title;
  }
  return false;
}
