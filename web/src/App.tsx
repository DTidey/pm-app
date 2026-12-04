import { useEffect, useState } from "react";

import { type Me, ROLE_LABELS, SIGN_IN_PATH, fetchMe, signOut } from "./api";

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
          <p>
            Signed in as <strong>{session.me.name || session.me.email || "unnamed user"}</strong>
            {" "}({ROLE_LABELS[session.me.role]})
          </p>
          <button type="button" onClick={() => void handleSignOut(session.me)}>
            Sign out
          </button>
          {signOutFailed && <p role="alert">Sign-out failed. Try again.</p>}
        </>
      )}
    </main>
  );
}
