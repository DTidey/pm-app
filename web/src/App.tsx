import { useCallback, useEffect, useState } from "react";

import { type Me, ROLE_LABELS, SIGN_IN_PATH, fetchMe, signOut } from "./api";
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
  // Packet 013: any API answer 401 means the session is gone. The page shows the sign-in link.
  const onSignedOut = useCallback(() => setSession({ status: "signed-out" }), []);

  useEffect(() => {
    let active = true;
    const apply = (me: Me | null) => {
      if (active) {
        setSession(me === null ? { status: "signed-out" } : { status: "signed-in", me });
      }
    };
    // Opening the page is a navigation, so it is a user action (SES-01 item 3).
    fetchMe("user").then(apply, () => apply(null));
    // A refresh when the window gets focus is background traffic. It never sends the marker.
    const refresh = () => {
      fetchMe("background").then(apply, () => undefined);
    };
    window.addEventListener("focus", refresh);
    return () => {
      active = false;
      window.removeEventListener("focus", refresh);
    };
  }, []);

  const handleSignOut = async (me: Me) => {
    setSignOutFailed(false);
    const result = await signOut(me.csrf_token, {
      clearMemory: () => setSession({ status: "signed-out" }),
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
          <Screen route={route} me={session.me} navigate={navigateRoute} onSignedOut={onSignedOut} />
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
