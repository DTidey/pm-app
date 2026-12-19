// Packet 064: the top bar of the application shell. It holds the page heading with the logo mark
// and the wordmark, and the signed-in user bar (navigation, search, inbox, user, Sign out). On a
// narrow viewport (NARROW_QUERY, KX-09) a Menu button (a Base UI Collapsible trigger, the
// disclosure pattern) opens and closes the user bar. The user bar stays mounted while closed
// (keepMounted), so a draft search term stays. Base UI hides the closed panel with `hidden`.
import { MenuIcon } from "lucide-react";
import {
  type FormEvent,
  type KeyboardEvent,
  type ReactNode,
  useLayoutEffect,
  useRef,
  useState,
} from "react";

import { buttonVariants } from "@/components/ui/button";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";

import { BrandMark } from "./BrandMark";
import { PRODUCT_NAME, WORDMARK } from "./brand";
import { Link } from "./Link";
import { type Navigate, PROJECTS_PATH } from "./route";
import { useNarrowView } from "./useNarrowView";

interface TopBarProps {
  // Signed in: the wordmark links to the project list. Signed out: no link and no user bar.
  navigate: Navigate | null;
  // Each navigation adds 1 (useRoute). A change closes the narrow menu.
  visit: number;
  // The resumed tab hides the user bar until /me answers (DEC-29.5). The wordmark is no link then.
  hidden?: boolean;
  // Round 3 (NT-03): on a narrow screen, the inbox link with its count, shown beside the Menu
  // button and outside the Menu. App passes it only on a narrow screen.
  inbox?: ReactNode;
  // Round 7: the wrapper of the main links in the user bar. Its first link takes the focus when
  // the layout widens with the focus on the Menu button.
  mainLinks?: { current: HTMLElement | null };
  children?: ReactNode;
}

const MENU_ID = "app-menu";

// The look of the narrow inbox link: as a link of the main navigation.
const INBOX_LINK =
  "[&_a]:rounded-control [&_a]:px-2 [&_a]:py-1.5 [&_a]:font-medium [&_a]:text-foreground [&_a]:no-underline";

// The focus invariant of the narrow Menu (spec 064, AC6): no change of route, layout or Menu state
// hides the element that has the focus. If the Menu closes while it holds the focus, the focus
// goes to the Menu button. A screen that moves the focus itself on arrival, as on main, keeps that
// focus (for example the Search results heading after a search or after Back to the search
// screen with a remembered term). The cases:
// - a new visit (a link, Back or Forward) closes the open Menu. Focus in the Menu moves to the
//   Menu button (round 2, 3 and 5).
// - a non-empty search submitted from the open Menu closes it and leaves the focus to the Search
//   screen, also when the route does not change (round 4 and 5). A blank search closes it and
//   focuses the Menu button (round 6).
// - a change to the wide layout with the focus on the Menu button focuses the first link of the
//   main navigation (round 6).
// - Escape on the Menu button or in the panel closes it and focuses the button. Escape anywhere
//   else in the top bar does nothing (round 5).
// - a change to the narrow layout with the focus in the user bar opens the Menu (round 5).
export function TopBar(props: TopBarProps) {
  const { navigate, visit, hidden = false, inbox, mainLinks, children } = props;
  const narrow = useNarrowView();
  const [open, setOpen] = useState(false);
  const [seenVisit, setSeenVisit] = useState(visit);
  const [seenNarrow, setSeenNarrow] = useState(narrow);
  const trigger = useRef<HTMLButtonElement>(null);
  // Round 5: set by a non-empty search submission from the Menu, for the visit it starts.
  const searchSubmitted = useRef(false);
  // Round 2: a navigation that closes the open narrow menu hides the focused link. Round 3: this
  // render sees the new visit before the commit unmounts the old screen, so the focus is still
  // where the user left it. Only focus inside the open menu moves to the Menu button.
  const [refocus, setRefocus] = useState(false);
  if (seenVisit !== visit) {
    setSeenVisit(visit);
    // Round 6: only ever sets the mark. A blank search may have set it in the same event.
    if (narrow && open && !searchSubmitted.current && focusInMenu()) {
      setRefocus(true);
    }
    setOpen(false);
  }
  // Round 5: the user bar is open on a wide screen. A change to the narrow layout with the focus
  // in it opens the Menu, so the focused control stays visible.
  // Round 6: the Menu button exists on the narrow layout only. A change to the wide layout with
  // the focus on it moves the focus to the first link of the main navigation, now visible.
  const [focusNav, setFocusNav] = useState(false);
  if (seenNarrow !== narrow) {
    setSeenNarrow(narrow);
    if (narrow && focusInMenu()) {
      setOpen(true);
    }
    if (!narrow && trigger.current !== null && document.activeElement === trigger.current) {
      setFocusNav(true);
    }
  }
  useLayoutEffect(() => {
    if (!focusNav) {
      return;
    }
    setFocusNav(false);
    mainLinks?.current?.querySelector<HTMLElement>("a")?.focus();
  }, [focusNav, mainLinks]);
  useRefocusMenuButton(refocus, () => setRefocus(false), trigger);
  // Round 5: a non-empty search from the open Menu closes it. The Search screen focuses its
  // heading, so the Menu button must not take the focus. The mark lasts for the render of this
  // event only. An empty search is no search submission for this rule.
  const markSearch = (event: FormEvent<HTMLDivElement>) => {
    const form = event.target as HTMLFormElement;
    const term = form.querySelector("input")?.value.trim() ?? "";
    if (!narrow || !open || form.getAttribute("role") !== "search") {
      return;
    }
    // Round 6: a blank search shows the prompt and focuses nothing. It closes the Menu and
    // focuses the Menu button on every route, also on the search screen, where no visit starts.
    if (term === "") {
      setRefocus(true);
      setOpen(false);
      return;
    }
    searchSubmitted.current = true;
    setTimeout(() => {
      searchSubmitted.current = false;
    }, 0);
    setOpen(false);
  };
  // Round 7: Safari does not focus a native button on click. When the Menu button closes the
  // panel with the focus inside it, the button takes the focus explicitly.
  const changeOpen = (next: boolean) => {
    if (!next && focusInMenu()) {
      trigger.current?.focus();
    }
    setOpen(next);
  };
  const closeOnEscape = (event: KeyboardEvent<HTMLElement>) => {
    if (narrow && open && event.key === "Escape") {
      event.preventDefault();
      setOpen(false);
      trigger.current?.focus();
    }
  };
  const userBar = children !== undefined && navigate !== null;
  const bar = useTopBarClearance();
  return (
    // Round 3 (WCAG 2.4.11): sticky on a wide screen only, so a tall open Menu on a narrow screen
    // scrolls away with the page and never covers it.
    <div ref={bar} className="z-10 border-b border-border bg-card wide:sticky wide:top-0">
      <Collapsible
        open={!narrow || open}
        onOpenChange={changeOpen}
        className="mx-auto flex max-w-[90rem] flex-wrap items-center gap-x-5 gap-y-2 px-5 py-2 narrow:px-3"
      >
        <h1 className="text-base font-bold tracking-[0.01em]">
          {/* Packet 064, round 2 (DEC-29.5): no link while a resumed tab waits for /me. */}
          <Brand navigate={hidden ? null : navigate} />
        </h1>
        {userBar && narrow && (
          <div hidden={hidden} className="ml-auto flex items-center gap-3">
            {inbox !== undefined && <div className={INBOX_LINK}>{inbox}</div>}
            {!hidden && (
              <CollapsibleTrigger
                ref={trigger}
                // Round 5: Escape works on the Menu button and in the panel only.
                onKeyDown={closeOnEscape}
                className={buttonVariants({ variant: "outline", size: "sm" })}
              >
                <MenuIcon aria-hidden="true" />
                Menu
              </CollapsibleTrigger>
            )}
          </div>
        )}
        {userBar && (
          <CollapsibleContent
            keepMounted
            id={MENU_ID}
            onKeyDown={closeOnEscape}
            onSubmitCapture={markSearch}
            className="min-w-0 flex-1 narrow:basis-full"
          >
            <div
              hidden={hidden}
              className="user-bar flex flex-wrap items-center gap-x-4 gap-y-2 narrow:flex-col narrow:items-stretch narrow:border-t narrow:border-border narrow:py-3"
            >
              {children}
            </div>
          </CollapsibleContent>
        )}
      </Collapsible>
    </div>
  );
}

// Round 3 (WCAG 2.4.11 Focus Not Obscured): the height of the sticky top bar, as the CSS variable
// --top-bar-height on <html>. index.css uses it as scroll-padding-top on a wide screen, so the
// browser scrolls a focused control clear of the bar. It follows the bar when it wraps. The
// variable is set through the CSSOM, which the CSP allows (no style attribute in the markup).
function useTopBarClearance() {
  const bar = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const element = bar.current;
    if (element === null || typeof ResizeObserver === "undefined") {
      return undefined;
    }
    const root = document.documentElement;
    const update = () => root.style.setProperty("--top-bar-height", `${element.offsetHeight}px`);
    update();
    const observer = new ResizeObserver(update);
    observer.observe(element);
    return () => {
      observer.disconnect();
      root.style.removeProperty("--top-bar-height");
    };
  }, []);
  return bar;
}

function focusInMenu(): boolean {
  const active = document.activeElement;
  return active !== null && document.getElementById(MENU_ID)?.contains(active) === true;
}

// Round 2: after a navigation from inside the open narrow menu closed it, the focus goes to the
// Menu button. Round 3: no body fallback. A navigation that starts on the page keeps main's focus.
function useRefocusMenuButton(
  refocus: boolean,
  done: () => void,
  trigger: { current: HTMLButtonElement | null },
) {
  useLayoutEffect(() => {
    if (!refocus) {
      return;
    }
    done();
    trigger.current?.focus();
  }, [refocus, done, trigger]);
}

// The visible wordmark comes from CSS generated content, so the heading text stays PRODUCT_NAME
// for assistive technology and for the page text.
function Brand({ navigate }: { navigate: Navigate | null }) {
  const inner = (
    <>
      <BrandMark className="size-7 flex-none" />
      <span className="sr-only">{PRODUCT_NAME}</span>
      <span
        aria-hidden="true"
        data-before={WORDMARK.before}
        data-after={WORDMARK.after}
        className="before:content-[attr(data-before)] after:content-[attr(data-after)]"
      >
        <span data-dot={WORDMARK.dot} className="text-primary before:content-[attr(data-dot)]" />
      </span>
    </>
  );
  const look = "inline-flex items-center gap-2.5 text-foreground no-underline";
  if (navigate === null) {
    return <span className={look}>{inner}</span>;
  }
  return (
    <Link to={PROJECTS_PATH} navigate={navigate} className={look}>
      {inner}
    </Link>
  );
}
