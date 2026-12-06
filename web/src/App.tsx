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
import { Board } from "./Board";
import { Link } from "./Link";
import { ProjectList } from "./ProjectList";
import { type Navigate, PROJECTS_PATH, type Route, useRoute } from "./route";

type SessionState =
  | { status: "loading" }
  | { status: "signed-out" }
  | { status: "signed-in"; me: Me };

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

  // Packet 013: any API answer 401 means the session is gone. The page shows the sign-in link.
  const onSignedOut = useCallback(() => {
    appliedRead.current = sentReads.current;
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
        // DEC-29.5, AC-29: on an account switch (another user, or no user), hide everything,
        // clear the browser state, and only then render. The same user changes nothing.
        const previous = lastUser.current;
        if (previous !== null && me?.id !== previous) {
          setSession({ status: "loading" });
          setSignOutFailed(false);
          await clearBrowserState(window.location.pathname);
          if (!active || appliedRead.current !== id) {
            return;
          }
        }
        lastUser.current = me?.id ?? null;
        setSession(me === null ? { status: "signed-out" } : { status: "signed-in", me });
      };
      // A failed page-load read shows the sign-in link. A failed focus refresh changes nothing.
      fetchMe(interaction).then(apply, () => (interaction === "user" ? apply(null) : undefined));
    };
    // Opening the page is a navigation, so it is a user action (SES-01 item 3).
    read("user");
    // A refresh when the window gets focus is background traffic. It never sends the marker.
    const refresh = () => read("background");
    window.addEventListener("focus", refresh);
    // A page restored from the back-forward cache shows nothing until /me confirms the session.
    // Going back is a navigation, so the read is a user action.
    const restored = (event: PageTransitionEvent) => {
      if (event.persisted) {
        setSession({ status: "loading" });
        read("user");
      }
    };
    window.addEventListener("pageshow", restored);
    return () => {
      active = false;
      window.removeEventListener("focus", refresh);
      window.removeEventListener("pageshow", restored);
    };
  }, []);

  const handleSignOut = async (me: Me) => {
    setSignOutFailed(false);
    const result = await signOut(me.csrf_token, {
      clearMemory: onSignedOut,
      navigate,
    });
    // The session can still be active, so the user stays signed in on screen.
    setSignOutFailed(result === "failed");
  };

  return (
    <main>
      <h1>pm-app</h1>
      {session.status === "loading" && <p>Loading.</p>}
      {session.status === "signed-out" && (
        <p>
          <a href={SIGN_IN_PATH}>Sign in</a>
        </p>
      )}
      {session.status === "signed-in" && (
        <>
          <div className="user-bar">
            <p>
              Signed in as <strong>{session.me.name || session.me.email || "unnamed user"}</strong>
              {" "}({ROLE_LABELS[session.me.role]})
            </p>
            <button type="button" onClick={() => void handleSignOut(session.me)}>
              Sign out
            </button>
          </div>
          {signOutFailed && <p role="alert">Sign-out failed. Try again.</p>}
          {/* The key drops every draft, list and board of the previous user (DEC-29.5). */}
          <Screen
            key={session.me.id}
            route={route}
            me={session.me}
            navigate={navigateRoute}
            onSignedOut={onSignedOut}
          />
        </>
      )}
    </main>
  );
}

interface ScreenProps {
  route: Route;
  me: Me;
  navigate: Navigate;
  onSignedOut: () => void;
}

// Packet 013: the screen of the current address. The key gives each board its own state.
function Screen({ route, me, navigate, onSignedOut }: ScreenProps) {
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
