import { useCallback, useEffect, useRef, useState } from "react";

import {
  type Interaction,
  type Me,
  ROLE_LABELS,
  SIGN_IN_PATH,
  clearBrowserState,
  fetchMe,
  signOut,
} from "./api";
import { AdminTeamMembers } from "./AdminTeamMembers";
import { AdminTeams } from "./AdminTeams";
import { AdminUsers } from "./AdminUsers";
import { Board } from "./Board";
import { Link } from "./Link";
import { ProjectList } from "./ProjectList";
import {
  ADMIN_USERS_PATH,
  type Navigate,
  PROJECTS_PATH,
  type Route,
  isAdminRoute,
  useRoute,
} from "./route";
import { MountInteraction } from "./useApiData";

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
  const [route, navigateRoute] = useRoute();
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
  // Packet 018, round 2: the /me read of the effect below, so a screen can ask for a fresh
  // session after a write that changed the user's own access. One /me client only.
  const readSession = useRef<((interaction: Interaction) => void) | null>(null);

  useEffect(() => {
    mountInteraction.current = "user";
  });

  // Packet 013: any API answer 401 means the session is gone. The page shows the sign-in link.
  const onSignedOut = useCallback(() => {
    sessionEpoch.current += 1;
    generation.current += 1;
    appliedRead.current = sentReads.current;
    setResuming(false);
    setSession({ status: "signed-out" });
  }, []);

  useEffect(() => {
    let active = true;
    const read = (interaction: Interaction) => {
      const id = ++sentReads.current;
      const apply = async (me: Me | null) => {
        if (!active || id <= appliedRead.current) {
          return;
        }
        appliedRead.current = id;
        const change = ++generation.current;
        // DEC-29.5, AC-29: on an account switch (another user, or no user), hide everything,
        // clear the browser state, and only then render. The same user changes nothing.
        const previous = lastUser.current;
        if (previous !== null && me?.id !== previous) {
          setSession({ status: "loading" });
          setSignOutFailed(false);
          await clearBrowserState(window.location.pathname);
          if (!active || generation.current !== change) {
            return;
          }
        }
        if (lastUser.current !== (me?.id ?? null)) {
          sessionEpoch.current += 1;
        }
        lastUser.current = me?.id ?? null;
        mountInteraction.current = interaction;
        setResuming(false);
        setSession(
          me === null
            ? { status: "signed-out" }
            : { status: "signed-in", me, epoch: sessionEpoch.current },
        );
      };
      // A failed page-load read shows the sign-in link. A failed focus refresh changes nothing.
      fetchMe(interaction).then(apply, () => (interaction === "user" ? apply(null) : undefined));
    };
    readSession.current = read;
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
      setResuming(true);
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
        setSession({ status: "loading" });
        read("user");
      }
    };
    window.addEventListener("pageshow", restored);
    return () => {
      active = false;
      readSession.current = null;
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
  const screenSignedOut = useCallback(() => signedOutFor(screenEpoch), [signedOutFor, screenEpoch]);
  // Packet 018, round 2: re-read /me after an own role change or suspension, or after an admin
  // request answered 403. The refetch is background traffic (SES-01 item 3). A new role then
  // hides the Administration link, and an admin path shows "Page not found.".
  const refreshSession = useCallback(() => readSession.current?.("background"), []);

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
            {/* Packet 018: administrators only. The server stays the authority (AC-16). */}
            {session.me.role === "service_administrator" && (
              <Link to={ADMIN_USERS_PATH} navigate={navigateRoute}>
                Administration
              </Link>
            )}
            <button type="button" onClick={() => void handleSignOut(session.me, session.epoch)}>
              Sign out
            </button>
          </div>
          {signOutFailed && <p role="alert">Sign-out failed. Try again.</p>}
          {/* The key drops every draft, list and board of the previous user (DEC-29.5). */}
          <MountInteraction.Provider value={readMountInteraction}>
            <Screen
              key={session.me.id}
              route={route}
              me={session.me}
              navigate={navigateRoute}
              onSignedOut={screenSignedOut}
              onSessionChanged={refreshSession}
            />
          </MountInteraction.Provider>
        </div>
      )}
    </main>
  );
}

interface ScreenProps {
  route: Route;
  me: Me;
  navigate: Navigate;
  onSignedOut: () => void;
  onSessionChanged: () => void;
}

// Packet 013: the screen of the current address. The key gives each board its own state.
function Screen({ route, me, navigate, onSignedOut, onSessionChanged }: ScreenProps) {
  // Packet 018: a user who is not an administrator gets the "not found" screen on an admin path,
  // and the page sends no admin request. The server denies these requests anyway.
  if (isAdminRoute(route) && me.role !== "service_administrator") {
    return <NotFound navigate={navigate} />;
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
  if (route.name === "projects") {
    return <ProjectList me={me} navigate={navigate} onSignedOut={onSignedOut} />;
  }
  if (route.name === "board") {
    return (
      <Board
        key={route.projectId}
        projectId={route.projectId}
        me={me}
        navigate={navigate}
        onSignedOut={onSignedOut}
      />
    );
  }
  return <NotFound navigate={navigate} />;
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
