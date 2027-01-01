import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";

import {
  type OnSignedOut,
  type Interaction,
  type Me,
  type SessionEnd,
  ROLE_LABELS,
  type Role,
  SIGN_IN_PATH,
  canWrite,
  clearBrowserState,
  fetchMe,
  currentSessionEnded,
  purgeEnd,
  purgeRunning,
  registerSessionEnd,
  setSessionToken,
  signOut,
} from "./api";
import { Button, buttonVariants } from "@/components/ui/button";

import { AdminFields } from "./AdminFields";
import { AdminTeamMembers } from "./AdminTeamMembers";
import { AdminTeams } from "./AdminTeams";
import { AdminUsers } from "./AdminUsers";
import { type AdminCheck, adminAvailable, registerAdminGate } from "./adminSession";
import { TopBar } from "./AppShell";
import { ArchivedTasks } from "./ArchivedTasks";
import { Board, TeamBoard, type TextMemory } from "./Board";
import { PositionMemory } from "./boardPosition";
import { dropForeignColumns } from "./columnChoice";
import { Inbox } from "./Inbox";
import { InboxLink, UnreadCountReader } from "./InboxLink";
import { Link } from "./Link";
import { LiveContext, type LiveSignals, useLiveSession } from "./liveContext";
import { MyTasks } from "./MyTasks";
import { ProjectList } from "./ProjectList";
import { ProjectOverview } from "./ProjectOverview";
import { Search } from "./Search";
import { SearchForm } from "./SearchForm";
import { freezeSession, sessionFrozen, thawSession } from "./sessionFreeze";
import { type SessionSignal, openSessionSignal } from "./sessionSignal";
import {
  ADMIN_USERS_PATH,
  INBOX_PATH,
  MY_TASKS_PATH,
  type Navigate,
  PROJECTS_PATH,
  type Route,
  SEARCH_PATH,
  TEAM_BOARDS_PATH,
  dropForeignEntry,
  isAdminRoute,
  setHistoryAccount,
  useRoute,
} from "./route";
import { TaskDetail } from "./TaskDetail";
import { NoTeamBoards, TeamBoardList, TeamBoardNotFound } from "./TeamBoardList";
import { MountInteraction } from "./useApiData";
import { useNarrowView } from "./useNarrowView";
import { NotificationFeed } from "./useNotificationFeed";

// Packet 037 (FND-01, DEC-29.5): the last search term in page memory, never in the address or the
// history state. It belongs to one user in one role. `run` counts the searches, so each one mounts
// a new page.
// Packet 064: the main navigation links of the top bar.
const NAV_LINKS =
  "flex flex-wrap items-center gap-1 [&_a]:rounded-control [&_a]:px-2.5 [&_a]:py-1.5 [&_a]:font-medium " +
  "[&_a]:text-muted-foreground [&_a]:no-underline [&_a:hover]:bg-muted [&_a:hover]:text-foreground";

interface SearchMemory {
  userId: string;
  role: Role;
  term: string | null;
  run: number;
}

type SessionState =
  | { status: "loading" }
  | { status: "signed-out" }
  | { status: "signed-in"; me: Me; epoch: number };

export interface AppProps {
  navigate?: (url: string) => void;
}

function replaceLocation(url: string): void {
  window.location.replace(url);
}

export function App({ navigate = replaceLocation }: AppProps) {
  const [session, setSession] = useState<SessionState>({ status: "loading" });
  const [signOutFailed, setSignOutFailed] = useState(false);
  const [route, navigateRoute, visit] = useRoute();
  // Round 3: each /me read gets a number. An answer applies only when it is newer than the last
  // applied answer, so an older answer never replaces a newer one. A sign-out marks every read
  // that was sent before it as applied, so only a read sent after it can sign the user in.
  const sentReads = useRef(0);
  const appliedRead = useRef(0);
  // Round 4 (DEC-29.5): the ID of the last confirmed user, to detect an account switch.
  const lastUser = useRef<string | null>(null);
  // Round 5: every session change (an applied answer or a sign-out) adds 1. A switch that waits
  // for the browser-state clearing renders only when no other change came in between.
  const generation = useRef(0);
  // Round 5 (SES-01 item 3): the interaction of the read that set the session. A screen that
  // mounts in that commit loads with it. The effect below resets it after each commit.
  const mountInteraction = useRef<Interaction>("user");
  const readMountInteraction = useCallback(() => mountInteraction.current, []);
  // Round 5 (DEC-29.5, AC-29): a resumed tab hides the signed-in content until /me answers. The
  // tree stays mounted, so the same user gets the open draft back.
  const [resuming, setResuming] = useState(false);
  // Packet 064, round 3: the inbox link sits outside the Menu on a narrow screen.
  const narrow = useNarrowView();
  // Packet 064, round 6: the unread count of the inbox link, from UnreadCountReader. Round 9
  // (AC-29, DEC-29.5): the count generation adds 1 for every change of the user, the role or the
  // session that /me confirms. The reader is keyed by it, so each generation sends a fresh count
  // request. The stored count keeps its generation, so a count of an earlier one never shows.
  const [countGeneration, setCountGeneration] = useState(0);
  const [unread, setUnread] = useState<{ generation: number; count: number | null } | null>(null);
  // Round 9: the CSRF token of the last applied /me answer. It changes with each new session.
  const lastToken = useRef<string | null>(null);
  // Round 7: the main links of the user bar, the focus target after a change to the wide layout.
  const mainLinks = useRef<HTMLDivElement>(null);
  useInboxFocusAcrossLayouts(narrow);
  // Round 7 (DEC-29.5): the session epoch adds 1 when the user changes or the session ends. A
  // screen and a sign-out keep the epoch of their session. A late 401 or a late sign-out
  // failure of an older session then changes nothing on the screen of the current session.
  const sessionEpoch = useRef(0);
  // Packet 018, round 4 (AC13): the admin screens fail closed. A possible loss of admin access
  // sets "checking" at once. Only a /me answer applied after the loss sets "ok" again.
  const [adminCheck, setAdminCheck] = useState<AdminCheck>("ok");
  // The re-check of the effect below: it drops every older /me read, then reads /me again.
  // One /me client only.
  const recheckAccess = useRef<(() => void) | null>(null);
  // Packet 051 (DEC-48): after a `401 session_changed`, the sign-out path reads /me again. A
  // failed read shows the sign-in link.
  const rereadSession = useRef<(() => void) | null>(null);
  // Round 2: true from a `session_changed` recovery until a /me answer applies. Every /me read
  // in that time fails closed (the sign-in link), also a resume, focus, restore or access
  // re-check that replaces the recovery read. Round 3: set at once when any session end starts,
  // before the purge, so a replacement read during the purge fails closed too.
  const decisionPending = useRef(false);
  // Round 5: the same rule as `adminAvailable()`, but synchronous, for the request gate. It
  // closes in the same call that reports a loss, so no admin request starts after the loss.
  const adminOpen = useRef(false);
  // Round 5: true while a re-check is pending. Round 6: every loss still starts a fresh /me.
  const checking = useRef(false);
  // Round 5: every loss starts a new access generation. The screen key holds it, so a loss always
  // unmounts the admin screen with its pending writes and drafts, also when the re-check answers
  // in the same render.
  const [accessGeneration, setAccessGeneration] = useState(0);
  const [searchMemory, setSearchMemory] = useState<SearchMemory | null>(null);
  const searchRuns = useRef(0);
  // Packet 031 (NT-03): each change adds 1, and the unread count indicator reads the count again.
  const [inboxRefresh, setInboxRefresh] = useState(0);
  const refreshInbox = useCallback(() => setInboxRefresh((current) => current + 1), []);
  // Round 4 (SES-01, AC-29, PM-50 A): a 403 on a mark. Until a /me answer applies, the inbox shows
  // its denial, the link shows no count, and no inbox read goes out.
  const [inboxDenied, setInboxDenied] = useState(false);
  // Round 2 (packet 037): the role of the last applied /me answer. A role change drops the search.
  const lastRole = useRef<Role | null>(null);
  // Packet 029: the session signals of the live client, set by the effect below.
  const liveSignals = useRef<LiveSignals | null>(null);
  // Packet 029 (PM-108 A, round 7): the content-free session-end signal to the other tabs.
  const sessionSignal = useRef<SessionSignal | null>(null);

  useEffect(() => {
    mountInteraction.current = "user";
  });

  // Packet 073 round 2 (AC-29 rule 7, DEC-29.5): a session end freezes the screens of the old
  // session at once, with no render (sessionFreeze.ts). The freeze ends when the App commits a
  // session view other than the one it froze, so the old screens are gone or replaced by then.
  const committedSession = useRef(session);
  const frozenAt = useRef<SessionState | null>(null);
  // Round 2: true when the purge of a first 401 ended during the current freeze. The freeze
  // blocks every write of the old screens, so the chosen end needs no second purge.
  const purgedWhileFrozen = useRef(false);
  useLayoutEffect(() => {
    committedSession.current = session;
    if (frozenAt.current !== null && frozenAt.current !== session) {
      frozenAt.current = null;
      purgedWhileFrozen.current = false;
      thawSession();
    }
  });
  useEffect(() => () => thawSession(), []);
  const quiesce = useCallback(() => {
    frozenAt.current ??= committedSession.current;
    freezeSession();
  }, []);

  // Packet 013: the session is gone. The page shows the sign-in link. Packet 051: after
  // `session_changed` (`changed`), /me decides instead.
  // Packet 029 round 7 (DEC-48): a 4001 live close and a session signal of another tab take this
  // same path with `changed` true, so /me decides. Only a tab that learned of the end itself posts
  // the signal (`post`), so signals never chain between tabs.
  const endSession = useCallback((changed: boolean, post = true) => {
    quiesce();
    if (post) {
      sessionSignal.current?.post();
    }
    // Packet 051: the cookie can belong to another session now. No request carries the old token.
    setSessionToken(null);
    // Round 3: from now until a /me answer applies, every /me read fails closed.
    decisionPending.current = true;
    adminOpen.current = false;
    checking.current = false;
    sessionEpoch.current += 1;
    const change = ++generation.current;
    appliedRead.current = sentReads.current;
    setHistoryAccount(null);
    // Packet 034 rounds 3 and 4 (PM-29 A, PM-33 A, AC-29 rule 7): the same purge as the /me
    // path, also when the 401 of a screen answers before /me. The next view shows only after the
    // whole purge, and only when no newer change came.
    // Packet 073 (AC-29 rule 7, DEC-29.5): no state change before the purge ends, also the
    // asynchronous Cache Storage delete, so the tab renders nothing before it. A newer change
    // renders its own view.
    const purged = () => {
      if (generation.current !== change) {
        return;
      }
      // The hide commits now, so every screen of the old session unmounts before /me answers.
      flushSync(() => {
        setResuming(false);
        setSearchMemory(null);
        setSession({ status: "loading" });
      });
      // Packet 051 (DEC-48): /me decides. Another user runs the account-change purge below.
      if (changed && rereadSession.current !== null) {
        rereadSession.current();
      } else {
        decisionPending.current = false;
        setSession({ status: "signed-out" });
      }
    };
    // Round 2: after a first 401, the purge already ended. The hide commits in this call, so the
    // screen that kept the 401 answer unmounts before it renders that answer.
    if (purgedWhileFrozen.current) {
      purged();
      return;
    }
    void clearBrowserState(window.location.pathname).then(
      purged,
      // A failed Cache Storage step: the content hides, and nothing opens, as before packet 073.
      () => {
        if (generation.current === change) {
          setSession({ status: "loading" });
        }
      },
    );
  }, [quiesce]);

  // Packet 073 round 2 (packet 051, DEC-48): the first 401 of the current session. The old work
  // stops and the purge starts now, with no render. The session token stays, so each later 401
  // of this session still records its reason. The answer that a screen keeps chooses the
  // recovery later, through `onSignedOut()`. Every /me read in between fails closed.
  const beginSessionEnd = useCallback(() => {
    quiesce();
    decisionPending.current = true;
    adminOpen.current = false;
    checking.current = false;
    generation.current += 1;
    appliedRead.current = sentReads.current;
    // A failed purge here changes nothing: the chosen end path purges again and handles it.
    const frozen = frozenAt.current;
    clearBrowserState(window.location.pathname).then(
      () => {
        if (frozenAt.current === frozen && sessionFrozen()) {
          purgedWhileFrozen.current = true;
        }
      },
      () => undefined,
    );
  }, [quiesce]);

  // Packet 013: an API answer 401 of a screen or an admin request. Round 3 (packet 051): it ends
  // the session only when a request of the current session got the 401. A 401 of an older
  // session (for example the old token of the same user) changes nothing.
  // Packet 073 round 4 (packet 051 round 4, DEC-48): `reason` is the 401 type of the answer that
  // the screen kept, so only a kept answer chooses the recovery.
  const onSignedOut = useCallback(
    (reason: SessionEnd) => {
      if (currentSessionEnded()) {
        endSession(reason === "session_changed");
      }
    },
    [endSession],
  );
  // Packet 073: a 401 of the current session starts the end before the screen gets the answer.
  // Round 4: when no screen kept an answer and none is in flight, the newest request chooses.
  useEffect(
    () => registerSessionEnd({ started: beginSessionEnd, settled: onSignedOut }),
    [beginSessionEnd, onSignedOut],
  );

  useEffect(() => {
    let active = true;
    // Round 8 (finding 2, AC2): the promise ends after the answer applied or failed, so the live
    // client starts its next retry only then.
    const read = (interaction: Interaction, failClosed = interaction === "user"): Promise<void> => {
      const id = ++sentReads.current;
      // Packet 047 round 4: `confirmed` is false for a failed check, which proves no account.
      const apply = async (me: Me | null, confirmed = true) => {
        if (!active || id <= appliedRead.current) {
          return;
        }
        appliedRead.current = id;
        const change = ++generation.current;
        // DEC-29.5, AC-29: on an account switch (another user, or no user), hide everything,
        // clear the browser state, and only then render. The same user changes nothing.
        const previous = lastUser.current;
        if (previous !== null && me?.id !== previous) {
          // Packet 073 round 2: the old screens freeze now, with no render.
          quiesce();
          // Packet 051: no request of the old screens carries a token during the purge.
          setSessionToken(null);
          adminOpen.current = false;
          // Packet 073 (AC-29 rule 7): the whole purge, also the Cache Storage, ends before the
          // first state change. The view of the new answer then replaces the old one at once.
          try {
            await clearBrowserState(window.location.pathname);
          } catch (error) {
            if (generation.current === change) {
              setSession({ status: "loading" });
            }
            throw error;
          }
          setSignOutFailed(false);
        } else if (purgeRunning()) {
          // Packet 073 round 2 (AC-29 rule 7): an answer during a session-end purge applies after it.
          await purgeEnd();
        }
        // Round 6 (AC13): the one check before this answer can open anything. A loss, a sign-out
        // or a resume advanced the generation since this answer started, so a newer /me decides.
        // This covers every /me path: page load, focus refresh, resume, back-forward restore,
        // account switch and the access re-check.
        if (!active || generation.current !== change) {
          return;
        }
        // Packet 073 round 2: an answer that applies while the screens of an ended session are
        // frozen starts fresh screens and a fresh session handle, as a session end does.
        if (lastUser.current !== (me?.id ?? null) || sessionFrozen()) {
          sessionEpoch.current += 1;
        }
        const replacesEndedSession = sessionFrozen();
        if (replacesEndedSession) {
          setSessionToken(null);
        }
        // Packet 037, round 2: every applied change of the user or the role, and a session end,
        // drops the search term and its results (DEC-29.5, AC-02, AC-29). Packet 073 round 4: an
        // answer that replaces a frozen session is a session end too.
        if (
          replacesEndedSession ||
          lastUser.current !== (me?.id ?? null) ||
          lastRole.current !== (me?.role ?? null)
        ) {
          setSearchMemory(null);
        }
        // Round 9 (AC16): a new count generation for each confirmed change of the user, the role
        // or the session. Two changes in one React update add 2, so A to B to A is new too.
        if (
          lastUser.current !== (me?.id ?? null) ||
          lastRole.current !== (me?.role ?? null) ||
          lastToken.current !== (me?.csrf_token ?? null)
        ) {
          setCountGeneration((current) => current + 1);
          setUnread(null);
        }
        lastToken.current = me?.csrf_token ?? null;
        lastUser.current = me?.id ?? null;
        lastRole.current = me?.role ?? null;
        // Round 4 (PM-33 A): the account that history writes name. A page that a Back loaded
        // as a new document drops the query and state of an entry of another account.
        setHistoryAccount(me?.id ?? null);
        dropForeignEntry();
        // Packet 047 round 3: the board column choices of another account go too. Round 4: only
        // after a confirmed answer. A failed check (for example a 503) keeps the choices.
        if (confirmed) {
          dropForeignColumns(me?.id ?? null);
        }
        mountInteraction.current = interaction;
        setResuming(false);
        // Round 4: a /me answer that applies is the current truth about the role.
        adminOpen.current = me?.role === "service_administrator";
        checking.current = false;
        setAdminCheck("ok");
        setInboxDenied(false);
        // Packet 051 (DEC-48): the token of this applied answer binds the reads of the screens.
        setSessionToken(me?.csrf_token ?? null);
        decisionPending.current = false;
        setSession(
          me === null
            ? { status: "signed-out" }
            : { status: "signed-in", me, epoch: sessionEpoch.current },
        );
      };
      // A failed page-load read shows the sign-in link. A failed focus refresh changes nothing,
      // except that a pending admin re-check becomes "failed" (round 4). The admin screens stay
      // closed then, and the user can check again.
      const failed = () => {
        if (failClosed || decisionPending.current) {
          return apply(null, false);
        }
        if (active && id > appliedRead.current && checking.current) {
          checking.current = false;
          setAdminCheck("failed");
        }
      };
      return fetchMe(interaction).then(
        (me) => apply(me),
        () => failed(),
      );
    };
    recheckAccess.current = () => {
      // Round 5: close the request gate first, in this same call.
      adminOpen.current = false;
      checking.current = true;
      setAccessGeneration((current) => current + 1);
      // Round 6: on every loss, also while a re-check is pending, cancel every pending /me read.
      // An answer that started before this loss is ignored: an older re-check (the id check) and
      // an account switch that waits on clearBrowserState() (the generation check). Only the
      // fresh /me below, started after the latest loss, can open the admin screens again.
      generation.current += 1;
      appliedRead.current = sentReads.current;
      setAdminCheck("checking");
      read("background");
    };
    // Packet 051: background traffic (SES-01 item 3), but a failure shows the sign-in link.
    rereadSession.current = () => read("background", true);
    // Opening the page is a navigation, so it is a user action (SES-01 item 3).
    read("user");
    // A resume: the document becomes visible after a hidden period, or a focus follows one. The
    // content hides until /me answers. The read is background traffic, without the marker.
    let wasHidden = document.visibilityState === "hidden";
    // Round 6: a resume or a restore starts a new "nothing confirmed" state. Every read sent
    // before it counts as applied, and a switch that waits on the clearing stops. Only a read sent
    // after this boundary can end the hidden state or set the session.
    const boundary = () => {
      generation.current += 1;
      appliedRead.current = sentReads.current;
    };
    const resume = () => {
      wasHidden = false;
      boundary();
      // Packet 034 round 3 (PM-29 A): commit the hide in this event task, before the next paint.
      flushSync(() => setResuming(true));
      read("background");
    };
    const visibilityChanged = () => {
      if (document.visibilityState === "hidden") {
        wasHidden = true;
      } else if (wasHidden) {
        resume();
      }
    };
    document.addEventListener("visibilitychange", visibilityChanged);
    // A refresh when the window gets focus is background traffic. It never sends the marker.
    const refresh = () => (wasHidden ? resume() : read("background"));
    window.addEventListener("focus", refresh);
    // A page restored from the back-forward cache shows nothing until /me confirms the session.
    // Going back is a navigation, so the read is a user action.
    const restored = (event: PageTransitionEvent) => {
      if (event.persisted) {
        boundary();
        // Packet 034 round 3 (PM-29 A): a restored page paints its old frame otherwise. Commit
        // the hide in the pageshow task, before the browser paints the restored page.
        flushSync(() => setSession({ status: "loading" }));
        read("user");
      }
    };
    window.addEventListener("pageshow", restored);
    // Packet 029 round 7 (DEC-48): a 4001 live close is a session end, and /me decides. A close
    // before the first valid frame (a refused handshake has one form) asks for a /me read.
    liveSignals.current = {
      ended: () => endSession(true),
      check: () => read("background"),
    };
    // Packet 029 (PM-108 A): any message of another tab closes the screens of a signed-in tab and
    // reads /me. The content is never read. Chromium evicts a cached page when its channel gets a
    // message, so the channel closes at pagehide and opens again at a restore.
    const openSignal = () => {
      sessionSignal.current?.close();
      sessionSignal.current = openSessionSignal(() => {
        if (lastUser.current !== null) {
          endSession(true, false);
        }
      });
    };
    openSignal();
    const pageHidden = () => {
      sessionSignal.current?.close();
      sessionSignal.current = null;
    };
    const reopenSignal = (event: PageTransitionEvent) => {
      if (event.persisted) {
        openSignal();
      }
    };
    window.addEventListener("pagehide", pageHidden);
    window.addEventListener("pageshow", reopenSignal);
    return () => {
      active = false;
      recheckAccess.current = null;
      rereadSession.current = null;
      liveSignals.current = null;
      sessionSignal.current?.close();
      sessionSignal.current = null;
      window.removeEventListener("focus", refresh);
      window.removeEventListener("pageshow", restored);
      window.removeEventListener("pageshow", reopenSignal);
      window.removeEventListener("pagehide", pageHidden);
      document.removeEventListener("visibilitychange", visibilityChanged);
    };
  }, [endSession, quiesce]);

  // Round 7: a 401 ends the session only when it comes from the current session.
  const signedOutFor = useCallback(
    (epoch: number, reason: SessionEnd) => {
      if (epoch === sessionEpoch.current) {
        onSignedOut(reason);
      }
    },
    [onSignedOut],
  );
  // The own sign-out of the user: its logout answered, so the session ends without a 401.
  const signOutFor = useCallback(
    (epoch: number) => {
      if (epoch === sessionEpoch.current) {
        endSession(false);
      }
    },
    [endSession],
  );
  const screenEpoch = session.status === "signed-in" ? session.epoch : -1;
  // Packet 029: one live connection for each signed-in tab, for the whole session. Another user,
  // a new epoch or a new CSRF token closes it and opens a new one. No session, no connection.
  const live = useLiveSession(
    session.status === "signed-in"
      ? {
          key: `${session.me.id}:${session.epoch}:${session.me.csrf_token}`,
          csrfToken: session.me.csrf_token,
        }
      : null,
    {
      ended: () => liveSignals.current?.ended(),
      check: () => liveSignals.current?.check(),
    },
  );
  const screenSignedOut = useCallback(
    (reason: SessionEnd) => signedOutFor(screenEpoch, reason),
    [signedOutFor, screenEpoch],
  );
  // Packet 018, round 4: every admin screen reports a possible loss of admin access here (an
  // admin 403, an own role change or an own suspension). The screens close at once, and /me is
  // read again as background traffic (SES-01 item 3).
  const accessLost = useCallback(() => recheckAccess.current?.(), []);
  const inboxAccessLost = useCallback(() => {
    setInboxDenied(true);
    accessLost();
  }, [accessLost]);
  // Packet 032 (RT-04, NT-03): each reload of the notification feed adds 1, and the count and an
  // open inbox read their data again.
  const [feedRefresh, setFeedRefresh] = useState(0);
  // Round 5: the guard of a poll. The count and the inbox check it when their requests start.
  const feedGuard = useRef<(() => boolean) | null>(null);
  const reloadFeed = useCallback((guard?: () => boolean) => {
    feedGuard.current = guard ?? null;
    setFeedRefresh((current) => current + 1);
  }, []);
  const feedMayStart = useCallback(() => feedGuard.current?.() ?? true, []);
  // Packet 032 round 2: one rule for the inbox indicator and the feed. The indicator renders under
  // `inboxIndicator`, and it shows only while a resume does not hide the content. The feed
  // subscribes while it renders and polls only while it shows (spec 025 section f).
  const inboxIndicator = session.status === "signed-in" && canWrite(session.me.role) && !inboxDenied;
  const inboxIndicatorShown = inboxIndicator && !resuming;
  // Packet 064, round 7: an end of access (sign-out, expiry, a role without the inbox) drops the
  // count, so no state of the old session stays in memory.
  useEffect(() => {
    if (!inboxIndicator) {
      setUnread(null);
    }
  }, [inboxIndicator]);

  // Round 5: the request gate of adminRequest(). It sends only while the admin screens are
  // available, and it binds each 401 and 403 to the session that sent the request.
  useEffect(
    () =>
      registerAdminGate({
        open: () => adminOpen.current,
        capture: () => {
          const epoch = sessionEpoch.current;
          return {
            lost: () => {
              if (epoch === sessionEpoch.current) {
                accessLost();
              }
            },
            signedOut: (reason) => signedOutFor(epoch, reason),
          };
        },
      }),
    [accessLost, signedOutFor],
  );

  // Packet 037: a blank term opens the page with its prompt. A search from the results page
  // replaces the shown results and adds no history entry.
  const startSearch = (me: Me, term: string) => {
    setSearchMemory({
      userId: me.id,
      role: me.role,
      term: term === "" ? null : term,
      run: ++searchRuns.current,
    });
    if (route.name !== "search") {
      navigateRoute(SEARCH_PATH);
    }
  };
  // The memory of another user or another role is never shown (DEC-29.5, AC-02).
  const searchFor = (me: Me) =>
    searchMemory?.userId === me.id && searchMemory.role === me.role ? searchMemory : null;

  const handleSignOut = async (me: Me, epoch: number) => {
    setSignOutFailed(false);
    const result = await signOut(me.csrf_token, {
      clearMemory: () => signOutFor(epoch),
      navigate,
    });
    // The session can still be active, so the user stays signed in on screen. A failure of an
    // older session shows nothing on the screen of the current session.
    if (epoch === sessionEpoch.current) {
      setSignOutFailed(result === "failed");
    }
  };

  const signedIn = session.status === "signed-in" ? session : null;
  const unreadShown = unread !== null && unread.generation === countGeneration ? unread.count : null;
  const inbox = signedIn !== null && (
    <>
      {/* Packet 031 (NT-01, AC-21): the inbox with its unread count. The key holds the
          session and the role, so an account switch or a role change reads the count again
          (DEC-29.5, round 2). */}
      {canWrite(signedIn.me.role) && inboxDenied && (
        <Link to={INBOX_PATH} navigate={navigateRoute}>
          Inbox
        </Link>
      )}
      {inboxIndicator && <InboxLink unread={unreadShown} navigate={navigateRoute} />}
    </>
  );
  return (
    <main className="min-h-screen">
      {/* Packet 064, round 6 (AC16): the count reader stays here whatever the layout, so a
          resize starts no request and keeps the count. Round 9: its key is the count generation,
          so an account switch, a role change or a new session reads the count again
          (DEC-29.5). */}
      {signedIn !== null && inboxIndicator && (
        <UnreadCountReader
          key={countGeneration}
          refresh={inboxRefresh}
          liveRefresh={feedRefresh}
          liveStart={feedMayStart}
          onSignedOut={screenSignedOut}
          onAccessLost={inboxAccessLost}
          onCount={(count) => setUnread({ generation: countGeneration, count })}
        />
      )}
      {/* Packet 064: the top bar holds the page heading and, when signed in, the user bar. */}
      <TopBar
        navigate={signedIn && navigateRoute}
        visit={visit}
        hidden={resuming}
        inbox={narrow ? inbox : undefined}
        mainLinks={mainLinks}
      >
        {signedIn !== null && (
          <>
            {/* Round 7: a neutral wrapper, as on main: no landmark role and no name. */}
            <div ref={mainLinks} className={`main-links ${NAV_LINKS}`}>
              {/* Packet 024 (MY-01): My tasks for Contributors and administrators. */}
              {canWrite(signedIn.me.role) && (
                <Link to={MY_TASKS_PATH} navigate={navigateRoute}>
                  My tasks
                </Link>
              )}
              {/* Packet 064, round 3 (NT-03): the inbox sits here on a wide screen. On a narrow
                  screen the top bar shows it beside the Menu button, outside the closed Menu. */}
              {!narrow && inbox}
              <Link to={PROJECTS_PATH} navigate={navigateRoute}>
                Projects
              </Link>
              {/* Packet 076 (AC-18): the team boards. Only Contributors and administrators can
                  open one, so a Portfolio viewer gets no link. */}
              {canWrite(signedIn.me.role) && (
                <Link to={TEAM_BOARDS_PATH} navigate={navigateRoute}>
                  Team boards
                </Link>
              )}
              {/* Packet 018: administrators only. The server stays the authority (AC-16). */}
              {adminAvailable(signedIn.me, adminCheck) && (
                <Link to={ADMIN_USERS_PATH} navigate={navigateRoute}>
                  Administration
                </Link>
              )}
            </div>
            <SearchForm
              // Packet 073 round 4: the session epoch too, so a session end resets the typed term.
              key={`${signedIn.me.id}:${signedIn.me.role}:${signedIn.epoch}`}
              readsTasks={canWrite(signedIn.me.role)}
              initial={searchFor(signedIn.me)?.term ?? ""}
              onSearch={(term) => startSearch(signedIn.me, term)}
            />
            <div className="flex flex-wrap items-center gap-3 wide:ml-auto">
              <p className="text-muted-foreground">
                Signed in as <strong className="text-foreground">{signedIn.me.name || signedIn.me.email || "unnamed user"}</strong>
                {" "}({ROLE_LABELS[signedIn.me.role]})
              </p>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => void handleSignOut(signedIn.me, signedIn.epoch)}
              >
                Sign out
              </Button>
            </div>
          </>
        )}
      </TopBar>
      <div className="mx-auto flex max-w-[90rem] flex-col gap-4 px-6 pt-5 pb-10 narrow:px-3 narrow:pt-3.5">
      {(session.status === "loading" || (session.status === "signed-in" && resuming)) && (
        <p className="text-muted-foreground">Loading.</p>
      )}
      {session.status === "signed-out" && (
        <p>
          <a href={SIGN_IN_PATH} className={`${buttonVariants()} no-underline`}>
            Sign in
          </a>
        </p>
      )}
      {session.status === "signed-in" && (
        <div hidden={resuming} className="flex flex-col gap-4">
          {signOutFailed && <p role="alert">Sign-out failed. Try again.</p>}
          {adminCheck === "checking" && <p role="status">Checking your access.</p>}
          {adminCheck === "failed" && (
            <div className="flex flex-wrap items-center gap-2">
              <p role="alert">Your access could not be checked.</p>
              <Button type="button" variant="outline" onClick={accessLost}>
                Check again
              </Button>
            </div>
          )}
          {/* The key drops every draft, list and board of the previous user (DEC-29.5). Packet
              051: the epoch too, so the same user after `session_changed` gets fresh screens. */}
          <MountInteraction.Provider value={readMountInteraction}>
            <LiveContext.Provider value={live}>
            <Screen
              key={`${session.me.id}:${accessGeneration}:${session.epoch}`}
              route={route}
              visit={visit}
              me={session.me}
              navigate={navigateRoute}
              onSignedOut={screenSignedOut}
              onSessionChanged={accessLost}
              adminCheck={adminCheck}
              search={searchFor(session.me)}
              onInboxChanged={refreshInbox}
              inboxLive={feedRefresh}
              inboxLiveStart={feedMayStart}
              inboxDenied={inboxDenied}
              onInboxDenied={inboxAccessLost}
            />
            {/* Packet 032: after the screen, so the screen subscribes first, as before. */}
            <NotificationFeed
              userId={inboxIndicator ? session.me.id : null}
              indicatorShown={inboxIndicatorShown}
              onReload={reloadFeed}
              onAccessLost={inboxAccessLost}
            />
            </LiveContext.Provider>
          </MountInteraction.Provider>
        </div>
      )}
      </div>
    </main>
  );
}

interface ScreenProps {
  route: Route;
  // Packet 024, review round 2: the visit count of the address (useRoute).
  visit: number;
  me: Me;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
  onSessionChanged: () => void;
  adminCheck: AdminCheck;
  search: SearchMemory | null;
  onInboxChanged: () => void;
  // Packet 032: the reload signal of the notification feed.
  inboxLive: number;
  inboxLiveStart: () => boolean;
  inboxDenied: boolean;
  onInboxDenied: () => void;
}

// Packet 013: the screen of the current address. The key gives each board its own state.
function Screen(props: ScreenProps) {
  const { route, visit, me, navigate, onSignedOut, onSessionChanged, adminCheck, search } = props;
  const { onInboxChanged, inboxLive, inboxLiveStart, inboxDenied, onInboxDenied } = props;
  // Packet 024 (KX-07): the board text terms in page memory. The Screen key holds the user, so
  // an account switch and a sign-out drop them.
  const [textMemory] = useState<TextMemory>(() => new Map());
  // Packet 079 (KX-07 usable position, DEC-52.15): the board positions, under the same key rule.
  const [positionMemory] = useState(() => new PositionMemory());
  // Packet 018: an admin path renders an admin screen only under the round 4 rule. A user who is
  // not an administrator gets the "not found" screen. While a re-check is pending or failed, the
  // path shows nothing, and the message above the screen says why. No admin request goes out,
  // and an admin screen that unmounts here loses its pending write and its drafts.
  if (isAdminRoute(route) && !adminAvailable(me, adminCheck)) {
    return adminCheck === "ok" ? <NotFound navigate={navigate} /> : null;
  }
  if (route.name === "admin-users") {
    return (
      <AdminUsers
        me={me}
        navigate={navigate}
        onSignedOut={onSignedOut}
        onSessionChanged={onSessionChanged}
      />
    );
  }
  if (route.name === "admin-teams") {
    return (
      <AdminTeams
        me={me}
        navigate={navigate}
        onSignedOut={onSignedOut}
        onSessionChanged={onSessionChanged}
      />
    );
  }
  if (route.name === "admin-fields") {
    return (
      <AdminFields
        me={me}
        navigate={navigate}
        onSignedOut={onSignedOut}
        onSessionChanged={onSessionChanged}
      />
    );
  }
  if (route.name === "admin-team") {
    return (
      <AdminTeamMembers
        key={route.teamId}
        teamId={route.teamId}
        me={me}
        navigate={navigate}
        onSignedOut={onSignedOut}
        onSessionChanged={onSessionChanged}
      />
    );
  }
  // Packet 024 (MY-01): My tasks is the landing page of Contributors and administrators. The
  // project list stays the landing page of Portfolio viewers.
  if (route.name === "my-tasks" || (route.name === "home" && canWrite(me.role))) {
    return canWrite(me.role) ? (
      // Review round 2: a new visit reads the filters of the address again, also for "My tasks"
      // from a filtered My tasks address and for Back and Forward between its entries.
      <MyTasks key={visit} navigate={navigate} onSignedOut={onSignedOut} />
    ) : (
      <NotFound navigate={navigate} />
    );
  }
  // Packet 031 (NT-03, AC-21): the inbox for Contributors and administrators only.
  if (route.name === "inbox") {
    // Round 4: the denial stays until /me answers. Nothing mounts that reads the inbox.
    if (inboxDenied) {
      return <InboxDenied />;
    }
    return canWrite(me.role) ? (
      // Round 2 (NT-02, AC-29): the role is in the key, as for Search (packet 037), so a role
      // change drops the rows and labels loaded under the old role.
      <Inbox
        key={`${me.id}:${me.role}`}
        me={me}
        navigate={navigate}
        onSignedOut={onSignedOut}
        onCountChanged={onInboxChanged}
        onAccessLost={onInboxDenied}
        liveRefresh={inboxLive}
        liveStart={inboxLiveStart}
      />
    ) : (
      <NotFound navigate={navigate} />
    );
  }
  if (route.name === "projects" || route.name === "home") {
    return <ProjectList me={me} navigate={navigate} onSignedOut={onSignedOut} />;
  }
  if (route.name === "search") {
    // Packet 037 (FND-01): each search mounts a new results page.
    return (
      <Search
        // Round 2: the role is in the key, so a role change drops pending and loaded results.
        key={`${me.role}:${search?.run ?? 0}`}
        term={search?.term ?? null}
        readsTasks={canWrite(me.role)}
        navigate={navigate}
        onSignedOut={onSignedOut}
      />
    );
  }
  if (route.name === "task") {
    // Packet 019 (KX-07): the task detail page. The key drops the drafts of another task.
    return (
      <TaskDetail
        key={route.taskId}
        taskId={route.taskId}
        me={me}
        navigate={navigate}
        onSignedOut={onSignedOut}
      />
    );
  }
  if (route.name === "project") {
    // Packet 152 (DEC-62.1): the project page. Every reader of the project reads it (AC-02).
    return (
      <ProjectOverview
        key={`${route.projectId}:${me.role}`}
        projectId={route.projectId}
        me={me}
        navigate={navigate}
        onSignedOut={onSignedOut}
      />
    );
  }
  if (route.name === "board") {
    return (
      <Board
        key={route.projectId}
        projectId={route.projectId}
        me={me}
        navigate={navigate}
        onSignedOut={onSignedOut}
        textMemory={textMemory}
        positionMemory={positionMemory}
      />
    );
  }
  // Packet 076: the team boards. The API decides access, so a team board that the user cannot
  // open shows the same "not found" message as a missing team (AC-02, AT-41). Round 2: a confirmed
  // Portfolio viewer role unmounts them at once and sends no request, as for the inbox (PM-50 A).
  if (route.name === "team-boards") {
    // Round 3: the role is in the key, so a role change drops the answers of the old role.
    return canWrite(me.role) ? (
      <TeamBoardList key={me.role} navigate={navigate} onSignedOut={onSignedOut} />
    ) : (
      <NoTeamBoards />
    );
  }
  if (route.name === "team-board") {
    return !canWrite(me.role) ? (
      <TeamBoardNotFound navigate={navigate} />
    ) : (
      <TeamBoard
        key={`${route.teamId}:${me.role}`}
        teamId={route.teamId}
        me={me}
        navigate={navigate}
        onSignedOut={onSignedOut}
        textMemory={textMemory}
        positionMemory={positionMemory}
      />
    );
  }
  // Packet 167 (DEC-62.6, AC-02): the archived task lists, for Contributors and administrators.
  // The API decides access. A Portfolio viewer reads no task record, so the page is not offered.
  if (route.name === "project-archived" || route.name === "team-archived") {
    if (!canWrite(me.role)) {
      return <NotFound navigate={navigate} />;
    }
    const entry = route.name === "project-archived" ? "projects" : "teams";
    const id = route.name === "project-archived" ? route.projectId : route.teamId;
    return (
      <ArchivedTasks
        key={`${entry}:${id}:${me.role}`}
        entry={entry}
        id={id}
        me={me}
        navigate={navigate}
        onSignedOut={onSignedOut}
      />
    );
  }
  return <NotFound navigate={navigate} />;
}

// Round 4 (PM-50 A): the inbox denial while the /me re-check runs. It sends no request.
function InboxDenied() {
  return (
    <section aria-labelledby="inbox-heading">
      <h2 id="inbox-heading">Inbox</h2>
      <p role="alert">The inbox is not available for your role.</p>
    </section>
  );
}

function NotFound({ navigate }: { navigate: Navigate }) {
  return (
    <section aria-labelledby="not-found-heading">
      <h2 id="not-found-heading">Page not found.</h2>
      <p>
        <Link to={PROJECTS_PATH} navigate={navigate}>
          All projects
        </Link>
      </p>
    </section>
  );
}

// Packet 064, round 4 (AC16): a change across the breakpoint mounts the inbox link again in its
// other place. The render that sees the new layout runs before the commit removes the old link,
// so it can tell whether that link had the focus. Then the new link gets the focus.
function useInboxFocusAcrossLayouts(narrow: boolean) {
  const [seen, setSeen] = useState(narrow);
  const [refocus, setRefocus] = useState(false);
  if (seen !== narrow) {
    setSeen(narrow);
    const active = document.activeElement;
    setRefocus(active instanceof HTMLAnchorElement && active.getAttribute("href") === INBOX_PATH);
  }
  useLayoutEffect(() => {
    if (!refocus) {
      return;
    }
    setRefocus(false);
    document.querySelector<HTMLAnchorElement>(`a[href="${INBOX_PATH}"]`)?.focus();
  }, [refocus]);
}
