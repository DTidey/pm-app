import { useCallback, useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";

import {
  type Interaction,
  type Me,
  ROLE_LABELS,
  type Role,
  SIGN_IN_PATH,
  canWrite,
  clearBrowserState,
  fetchMe,
  signOut,
} from "./api";
import { AdminTeamMembers } from "./AdminTeamMembers";
import { AdminTeams } from "./AdminTeams";
import { AdminUsers } from "./AdminUsers";
import { type AdminCheck, adminAvailable, registerAdminGate } from "./adminSession";
import { Board, type TextMemory } from "./Board";
import { dropForeignColumns } from "./columnChoice";
import { Inbox } from "./Inbox";
import { InboxLink } from "./InboxLink";
import { Link } from "./Link";
import { LiveContext, type LiveSignals, useLiveSession } from "./liveContext";
import {
  currentDoubt,
  endSession,
  raiseDoubt,
  registerConfirmer,
  settleDoubt,
} from "./sessionGate";
import { SESSION_CHANGED, type SessionSignal, openSessionSignal } from "./sessionSignal";
import { MyTasks } from "./MyTasks";
import { ProjectList } from "./ProjectList";
import { Search } from "./Search";
import { SearchForm } from "./SearchForm";
import {
  ADMIN_USERS_PATH,
  INBOX_PATH,
  MY_TASKS_PATH,
  type Navigate,
  PROJECTS_PATH,
  type Route,
  SEARCH_PATH,
  dropForeignEntry,
  isAdminRoute,
  setHistoryAccount,
  useRoute,
} from "./route";
import { TaskDetail } from "./TaskDetail";
import { MountInteraction } from "./useApiData";

// Packet 037 (FND-01, DEC-29.5): the last search term in page memory, never in the address or the
// history state. It belongs to one user in one role. `run` counts the searches, so each one mounts
// a new page.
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
  // Packet 029 round 2 (PM-108 A): the session-end signal to the other tabs of this browser.
  const sessionSignal = useRef<SessionSignal | null>(null);
  // Round 3 (PM-109 A): true after the first confirmed signed-in answer of this document.
  const confirmedOnce = useRef(false);
  // Round 4 (finding 1): true after the first /me answer of this document applied.
  const answeredOnce = useRef(false);

  useEffect(() => {
    mountInteraction.current = "user";
  });

  // Packet 013: any API answer 401 means the session is gone. The page shows the sign-in link.
  const onSignedOut = useCallback(() => {
    // Packet 029 round 3 (finding 2): close the request gate of every screen in this call.
    endSession();
    // Packet 029 round 2 (PM-108 A): a confirmed session end of a signed-in tab tells the others.
    if (lastUser.current !== null) {
      sessionSignal.current?.post();
    }
    lastUser.current = null;
    lastRole.current = null;
    adminOpen.current = false;
    checking.current = false;
    sessionEpoch.current += 1;
    const change = ++generation.current;
    appliedRead.current = sentReads.current;
    setHistoryAccount(null);
    setResuming(false);
    setSearchMemory(null);
    // Packet 034 rounds 3 and 4 (PM-29 A, PM-33 A, AC-29 rule 7): the same purge as the /me
    // path, also when the 401 of a screen answers before /me. The content hides at once. The
    // signed-out view shows only after the whole purge, and only when no newer change came.
    setSession({ status: "loading" });
    void clearBrowserState(window.location.pathname).then(() => {
      if (generation.current === change) {
        setSession({ status: "signed-out" });
      }
    });
  }, []);

  useEffect(() => {
    let active = true;
    const read = (interaction: Interaction): Promise<boolean> => {
      const id = ++sentReads.current;
      // Round 5 (blocker 1): an applied answer settles the session doubts of before this read.
      const doubtAtStart = currentDoubt();
      // Packet 047 round 4: `confirmed` is false for a failed check, which proves no account.
      const apply = async (me: Me | null, confirmed = true): Promise<boolean> => {
        if (!active || id <= appliedRead.current) {
          return false;
        }
        appliedRead.current = id;
        const change = ++generation.current;
        // DEC-29.5, AC-29: on an account switch (another user, or no user), hide everything,
        // clear the browser state, and only then render. The same user changes nothing.
        const previous = lastUser.current;
        if (previous !== null && me?.id !== previous) {
          // Packet 029 round 3 (finding 2): the request gate of every screen closes in this call,
          // before React commits the unmount.
          endSession();
          // Packet 029 round 2 (PM-108 A): a confirmed sign-out or account change tells the others.
          if (confirmed) {
            sessionSignal.current?.post();
          }
          adminOpen.current = false;
          setSession({ status: "loading" });
          setSignOutFailed(false);
          await clearBrowserState(window.location.pathname);
        }
        // Round 6 (AC13): the one check before this answer can open anything. A loss, a sign-out
        // or a resume advanced the generation since this answer started, so a newer /me decides.
        // This covers every /me path: page load, focus refresh, resume, back-forward restore,
        // account switch and the access re-check.
        if (!active || generation.current !== change) {
          return false;
        }
        if (lastUser.current !== (me?.id ?? null)) {
          sessionEpoch.current += 1;
        }
        // Packet 037, round 2: every applied change of the user or the role, and a session end,
        // drops the search term and its results (DEC-29.5, AC-02, AC-29).
        if (lastUser.current !== (me?.id ?? null) || lastRole.current !== (me?.role ?? null)) {
          setSearchMemory(null);
        }
        // Round 3 (PM-109 A): a fresh document that confirms a user, for example after a sign-in
        // in a new tab, tells the other tabs. They check /me: another user means a switch.
        if (previous === null && me !== null && !confirmedOnce.current) {
          sessionSignal.current?.post(SESSION_CHANGED);
        }
        if (me !== null) {
          confirmedOnce.current = true;
        }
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
        answeredOnce.current = true;
        settleDoubt(doubtAtStart);
        setSession(
          me === null
            ? { status: "signed-out" }
            : { status: "signed-in", me, epoch: sessionEpoch.current },
        );
        return true;
      };
      // A failed page-load read shows the sign-in link. A failed focus refresh changes nothing,
      // except that a pending admin re-check becomes "failed" (round 4). The admin screens stay
      // closed then, and the user can check again.
      const failed = (): Promise<boolean> | boolean => {
        if (interaction === "user") {
          return apply(null, false);
        }
        if (active && id > appliedRead.current && checking.current) {
          checking.current = false;
          setAdminCheck("failed");
        }
        return false;
      };
      return fetchMe(interaction).then((me) => apply(me), failed);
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
        openSignal();
        boundary();
        // Packet 034 round 3 (PM-29 A): a restored page paints its old frame otherwise. Commit
        // the hide in the pageshow task, before the browser paints the restored page.
        flushSync(() => setSession({ status: "loading" }));
        read("user");
      }
    };
    window.addEventListener("pageshow", restored);
    // Packet 029 (AT-108, AC-29 rule 7, DEC-29.5): the live channel reports the session end (a
    // 4001 close) to every tab at once. The tab takes the resume path: a new boundary, the hide
    // in this event task before the next paint, then /me. The /me path purges, or shows the new
    // user of an account switch. The live client dropped its queued refetches first.
    // A refused handshake has one form (spec 027), so the client asks for a /me check.
    // Round 2 (finding 1): the session end unmounts every screen in this event task, so no old
    // screen sends a request and no old screen state comes back. The last user stays known, so
    // /me decides: signed out (purge), another user (purge and switch) or the same user (a fresh
    // mount). Round 2 (PM-108 A): a 4001 also tells the other tabs, and their signal takes the
    // same path. A signal has no content to trust: it only starts the purge and the /me read.
    // Round 3: the request gate of every screen closes in the same call (findings 1, 2 and 5).
    const unmountScreens = () => {
      endSession();
      adminOpen.current = false;
      checking.current = false;
      boundary();
      flushSync(() => {
        setResuming(false);
        setSession({ status: "loading" });
      });
    };
    // A 4001 is a confirmed end of this session (round 3, finding 3): the session epoch advances,
    // so a late 401 of an old screen changes nothing, and the search memory and the browser state
    // of the session go before /me answers. The same user then gets a clean new session.
    const sessionEnded = () => {
      sessionSignal.current?.post();
      sessionEpoch.current += 1;
      setSearchMemory(null);
      unmountScreens();
      return clearBrowserState(window.location.pathname).then(() => read("background"));
    };
    liveSignals.current = {
      ended: () => void sessionEnded(),
      check: () => read("background").then(() => undefined),
    };
    const openSignal = () => {
      sessionSignal.current?.close();
      // A signal is not a confirmation, and its content is never read: it only starts the
      // unmount, which cancels the queued work, and the /me read. /me then decides.
      sessionSignal.current = openSessionSignal(() => {
        raiseDoubt(); // round 5 (blocker 1)
        if (lastUser.current !== null) {
          unmountScreens();
          void read("background");
        } else if (!answeredOnce.current) {
          // Round 4 (finding 1): a loading tab. Its pending /me answer can predate the signal, so
          // the boundary makes it stale, and only a /me read after the signal can show a user.
          boundary();
          void read("background");
        }
      });
    };
    openSignal();
    // Chromium evicts a cached page when its channel receives a message. The channel closes at
    // pagehide, so the page stays in the back-forward cache, and opens again at a restore.
    const pageHidden = () => {
      sessionSignal.current?.close();
      sessionSignal.current = null;
    };
    window.addEventListener("pagehide", pageHidden);
    // Round 5 (blocker 1): the /me check of the session doubt. One /me read through the normal
    // path: the same user confirms the board answer, and another user or none runs the
    // account-change purge there, so the answer is dropped.
    registerConfirmer(async () => {
      const shown = lastUser.current;
      if (shown === null) {
        return false;
      }
      const applied = await read("background");
      return applied && lastUser.current === shown;
    });
    return () => {
      active = false;
      recheckAccess.current = null;
      liveSignals.current = null;
      sessionSignal.current?.close();
      sessionSignal.current = null;
      window.removeEventListener("pagehide", pageHidden);
      registerConfirmer(null);
      window.removeEventListener("focus", refresh);
      window.removeEventListener("pageshow", restored);
      document.removeEventListener("visibilitychange", visibilityChanged);
    };
  }, []);

  // Round 7: a 401 ends the session only when it comes from the current session.
  const signedOutFor = useCallback(
    (epoch: number) => {
      if (epoch === sessionEpoch.current) {
        onSignedOut();
      }
    },
    [onSignedOut],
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
  const screenSignedOut = useCallback(() => signedOutFor(screenEpoch), [signedOutFor, screenEpoch]);
  // Packet 018, round 4: every admin screen reports a possible loss of admin access here (an
  // admin 403, an own role change or an own suspension). The screens close at once, and /me is
  // read again as background traffic (SES-01 item 3).
  const accessLost = useCallback(() => recheckAccess.current?.(), []);
  const inboxAccessLost = useCallback(() => {
    setInboxDenied(true);
    accessLost();
  }, [accessLost]);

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
            signedOut: () => signedOutFor(epoch),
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
      clearMemory: () => signedOutFor(epoch),
      navigate,
    });
    // The session can still be active, so the user stays signed in on screen. A failure of an
    // older session shows nothing on the screen of the current session.
    if (epoch === sessionEpoch.current) {
      setSignOutFailed(result === "failed");
    }
  };

  return (
    <main>
      <h1>pm-app</h1>
      {(session.status === "loading" || (session.status === "signed-in" && resuming)) && (
        <p>Loading.</p>
      )}
      {session.status === "signed-out" && (
        <p>
          <a href={SIGN_IN_PATH}>Sign in</a>
        </p>
      )}
      {session.status === "signed-in" && (
        <div hidden={resuming}>
          <div className="user-bar">
            <p>
              Signed in as <strong>{session.me.name || session.me.email || "unnamed user"}</strong>
              {" "}({ROLE_LABELS[session.me.role]})
            </p>
            {/* Packet 024 (MY-01): My tasks for Contributors and administrators. */}
            {canWrite(session.me.role) && (
              <Link to={MY_TASKS_PATH} navigate={navigateRoute}>
                My tasks
              </Link>
            )}
            {/* Packet 031 (NT-01, AC-21): the inbox with its unread count. The key holds the
                session and the role, so an account switch or a role change reads the count again
                (DEC-29.5, round 2). */}
            {canWrite(session.me.role) && inboxDenied && (
              <Link to={INBOX_PATH} navigate={navigateRoute}>
                Inbox
              </Link>
            )}
            {canWrite(session.me.role) && !inboxDenied && (
              <InboxLink
                key={`${session.me.id}:${session.me.role}:${session.epoch}`}
                refresh={inboxRefresh}
                navigate={navigateRoute}
                onSignedOut={screenSignedOut}
                onAccessLost={inboxAccessLost}
              />
            )}
            <Link to={PROJECTS_PATH} navigate={navigateRoute}>
              Projects
            </Link>
            <SearchForm
              key={`${session.me.id}:${session.me.role}`}
              readsTasks={canWrite(session.me.role)}
              initial={searchFor(session.me)?.term ?? ""}
              onSearch={(term) => startSearch(session.me, term)}
            />
            {/* Packet 018: administrators only. The server stays the authority (AC-16). */}
            {adminAvailable(session.me, adminCheck) && (
              <Link to={ADMIN_USERS_PATH} navigate={navigateRoute}>
                Administration
              </Link>
            )}
            <button type="button" onClick={() => void handleSignOut(session.me, session.epoch)}>
              Sign out
            </button>
          </div>
          {signOutFailed && <p role="alert">Sign-out failed. Try again.</p>}
          {adminCheck === "checking" && <p role="status">Checking your access.</p>}
          {adminCheck === "failed" && (
            <div className="actions">
              <p role="alert">Your access could not be checked.</p>
              <button type="button" onClick={accessLost}>
                Check again
              </button>
            </div>
          )}
          {/* The key drops every draft, list and board of the previous user (DEC-29.5). */}
          <MountInteraction.Provider value={readMountInteraction}>
            <LiveContext.Provider value={live}>
            <Screen
              key={`${session.me.id}:${accessGeneration}`}
              route={route}
              visit={visit}
              me={session.me}
              navigate={navigateRoute}
              onSignedOut={screenSignedOut}
              onSessionChanged={accessLost}
              adminCheck={adminCheck}
              search={searchFor(session.me)}
              onInboxChanged={refreshInbox}
              inboxDenied={inboxDenied}
              onInboxDenied={inboxAccessLost}
            />
            </LiveContext.Provider>
          </MountInteraction.Provider>
        </div>
      )}
    </main>
  );
}

interface ScreenProps {
  route: Route;
  // Packet 024, review round 2: the visit count of the address (useRoute).
  visit: number;
  me: Me;
  navigate: Navigate;
  onSignedOut: () => void;
  onSessionChanged: () => void;
  adminCheck: AdminCheck;
  search: SearchMemory | null;
  onInboxChanged: () => void;
  inboxDenied: boolean;
  onInboxDenied: () => void;
}

// Packet 013: the screen of the current address. The key gives each board its own state.
function Screen(props: ScreenProps) {
  const { route, visit, me, navigate, onSignedOut, onSessionChanged, adminCheck, search } = props;
  const { onInboxChanged, inboxDenied, onInboxDenied } = props;
  // Packet 024 (KX-07): the board text terms in page memory. The Screen key holds the user, so
  // an account switch and a sign-out drop them.
  const [textMemory] = useState<TextMemory>(() => new Map());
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
  if (route.name === "board") {
    return (
      <Board
        key={route.projectId}
        projectId={route.projectId}
        me={me}
        navigate={navigate}
        onSignedOut={onSignedOut}
        textMemory={textMemory}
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
