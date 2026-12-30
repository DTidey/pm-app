// Packet 029: the live client (spec 025 sections a and b, spec 027, spec 028). One connection to
// /api/v1/live for each signed-in tab and session. Frames hold identifiers only (DEC-29.1): a view
// that gets one reads its data again through the REST routes.
//
// The client sends `hello` with the CSRF token first, then one `subscribe` for each subscription,
// each with a new `sub` ID. After a close it reconnects with exponential backoff and full jitter,
// from 1 to 30 seconds (P, ARCHITECTURE.md 6.8, packet 053). A 4001 close means that the session
// ended: the client stops and tells the app, which hides the content and reads /me (AT-108,
// AC-29 rule 7).

export const LIVE_PATH = "/api/v1/live";
export const LIVE_SUBPROTOCOL = "pm.live.v1";

// Spec 027, "Frames and close reasons".
export const SESSION_ENDED = 4001;
export const CONNECTION_LIMIT = 4003;
// A close that the client itself starts. 4000-4999 are private codes.
const CLIENT_CLOSE = 4000;

// P (ARCHITECTURE.md 6.8): exponential backoff with jitter, 1 to 30 seconds.
export const MIN_RETRY_MS = 1_000;
export const MAX_RETRY_MS = 30_000;
// P (packet 053): the ceiling of the first retry. Clients that lose their connection together, for
// example at a deploy, spread their first reconnect over 1 to 5 seconds (R-038 reconnect burst).
export const FIRST_RETRY_CEILING_MS = 5_000;
// New (spec 025 section h): 60 seconds without any frame is a lost connection.
export const WATCHDOG_MS = 60_000;

// The wait before retry `attempt` (0, 1, 2, ...): a uniform random time from 1 second to
// min(30 s, 5 s x 2^attempt). The whole window is random (full jitter), so a herd stays spread
// on every attempt, also when the first attempts fail together at a restart.
export function retryDelay(attempt: number, random: () => number): number {
  const ceiling = Math.min(MAX_RETRY_MS, FIRST_RETRY_CEILING_MS * 2 ** attempt);
  return Math.round(MIN_RETRY_MS + random() * (ceiling - MIN_RETRY_MS));
}

// The part of the browser WebSocket that the client uses, so a test can give a fake one.
export interface LiveSocket {
  readonly readyState: number;
  onopen: ((event: Event) => void) | null;
  onmessage: ((event: MessageEvent) => void) | null;
  onclose: ((event: CloseEvent) => void) | null;
  onerror: ((event: Event) => void) | null;
  send(data: string): void;
  close(code?: number, reason?: string): void;
}

export type SocketFactory = (url: string, protocol: string) => LiveSocket;

// A frame of a subscription. Only the keys of spec 028, "Event frames", have a meaning here.
export interface LiveFrame {
  type: string;
  sub?: string;
  column?: unknown;
  task_id?: unknown;
  project_id?: unknown; // packet 153: `project.changed`
  change?: unknown;
  code?: unknown;
}

export interface SubscriptionHandlers {
  // `column.changed` and `task.left_board`. Packet 030: also `task.changed`. Packet 032: also
  // `notifications.changed`. Packet 153: also `project.changed`.
  frame: (frame: LiveFrame) => void;
  // The server confirmed the subscription. Events after its snapshot follow.
  subscribed: () => void;
  // `subscription.closed {reason: access}` ("access") or `error {code}` ("error"). Packet 030
  // round 2: `code` is the code of an `error` frame, for example `not_found` or `limit`.
  closed: (kind: "access" | "error", code?: string) => void;
  // `view.refetch {sub}`: the view refetches and removes what the refetch does not return.
  refetch: () => void;
  // The connection is gone. Queued and held reloads of it are dropped. `ended`: a 4001 close.
  reset: (ended: boolean) => void;
}

export interface LiveSubscription {
  // True while the connection is open and the server confirmed this subscription.
  readonly confirmed: boolean;
  // Subscribe again after `subscription.closed`, on the open connection.
  renew: () => void;
  close: () => void;
}

export type LiveState = "connecting" | "open" | "waiting" | "stopped";

export interface LiveOptions {
  csrfToken: string;
  // A 4001 close: the session ended.
  onSessionEnded: () => void;
  // A close before the first valid frame: a refused handshake has one form, and a wrong CSRF
  // token closes after the open (1008). The app reads /me. The next retry waits for the answer.
  onCheckSession: () => Promise<void> | void;
  socket?: SocketFactory;
  url?: string;
  random?: () => number;
}

interface Entry {
  topic: string;
  handlers: SubscriptionHandlers;
  sub: string | null;
  status: "pending" | "subscribed" | "closed";
}

const OPEN = 1;
// The frame types of a subscription (spec 028, "Event frames" and the control frames).
const FRAME_TYPES: ReadonlySet<string> = new Set([
  "subscribed",
  "error",
  "subscription.closed",
  "view.refetch",
  "column.changed",
  "task.left_board",
  // Packet 030: the task page (spec 025 section b).
  "task.changed",
  // Packet 032: the own inbox (AC-27 rule 13).
  "notifications.changed",
  // Packet 153: the project page (spec 147 section h).
  "project.changed",
]);

function browserSocket(url: string, protocol: string): LiveSocket {
  return new WebSocket(url, protocol);
}

export function liveUrl(location: Location = window.location): string {
  const scheme = location.protocol === "https:" ? "wss:" : "ws:";
  return `${scheme}//${location.host}${LIVE_PATH}`;
}

function parse(data: unknown): LiveFrame | null {
  if (typeof data !== "string") {
    return null;
  }
  try {
    const frame: unknown = JSON.parse(data);
    if (typeof frame !== "object" || frame === null || Array.isArray(frame)) {
      return null;
    }
    const type = (frame as { type?: unknown }).type;
    return typeof type === "string" ? (frame as LiveFrame) : null;
  } catch {
    return null;
  }
}

export class LiveClient {
  private current: LiveState = "stopped";
  private socket: LiveSocket | null = null;
  private heard = false;
  private attempt = 0;
  private retry: ReturnType<typeof setTimeout> | null = null;
  private watchdog: ReturnType<typeof setTimeout> | null = null;
  private subCount = 0;
  // Round 2 (finding 2): the session check that the next retry waits for.
  private checkRound = 0;
  // Round 3 (finding 6): true while the /me check runs. A wake event does not end this wait, so
  // no socket opens with the CSRF token of a session that can be over.
  private verifying = false;
  private readonly entries = new Set<Entry>();
  private readonly bySub = new Map<string, Entry>();
  private readonly listeners = new Set<() => void>();
  private readonly options: Required<LiveOptions>;

  constructor(options: LiveOptions) {
    this.options = {
      csrfToken: options.csrfToken,
      onSessionEnded: options.onSessionEnded,
      onCheckSession: options.onCheckSession,
      socket: options.socket ?? browserSocket,
      random: options.random ?? Math.random,
      url: options.url ?? liveUrl(),
    };
  }

  get state(): LiveState {
    return this.current;
  }

  start(): void {
    window.addEventListener("online", this.wake);
    document.addEventListener("visibilitychange", this.visible);
    window.addEventListener("pagehide", this.pageHidden);
    this.connect();
  }

  // The app closes the client when the session, the user or the CSRF token changes.
  dispose(): void {
    window.removeEventListener("online", this.wake);
    document.removeEventListener("visibilitychange", this.visible);
    window.removeEventListener("pagehide", this.pageHidden);
    this.stop(false);
    this.entries.clear();
    this.listeners.clear();
  }

  // Packet 073 round 2 (AC-29 rule 7): the session of the tab ended. The client stops now, as for
  // a 4001 close: no further frame reaches a subscription, the queued reloads go, and no listener
  // is told, so nothing renders. The app disposes the client after its purge.
  halt(): void {
    this.clearRetry();
    this.checkRound += 1;
    this.verifying = false;
    const socket = this.socket;
    this.detach();
    socket?.close(1000);
    if (this.current !== "stopped") {
      this.resetEntries(true);
      this.current = "stopped";
    }
  }

  onChange(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  subscribe(topic: string, handlers: SubscriptionHandlers): LiveSubscription {
    const entry: Entry = { topic, handlers, sub: null, status: "pending" };
    this.entries.add(entry);
    if (this.current === "open") {
      this.sendSubscribe(entry);
    }
    return {
      get confirmed() {
        return entry.status === "subscribed";
      },
      renew: () => {
        if (this.entries.has(entry) && entry.status === "closed" && this.current === "open") {
          this.sendSubscribe(entry);
        }
      },
      close: () => {
        if (!this.entries.delete(entry)) {
          return;
        }
        if (entry.sub !== null) {
          this.bySub.delete(entry.sub);
          if (entry.status !== "closed") {
            this.send({ type: "unsubscribe", sub: entry.sub });
          }
        }
      },
    };
  }

  private changed(): void {
    for (const listener of [...this.listeners]) {
      listener();
    }
  }

  private setState(next: LiveState): void {
    if (this.current !== next) {
      this.current = next;
      this.changed();
    }
  }

  private send(message: object): void {
    if (this.socket?.readyState === OPEN) {
      this.socket.send(JSON.stringify(message));
    }
  }

  private sendSubscribe(entry: Entry): void {
    if (entry.sub !== null) {
      this.bySub.delete(entry.sub);
    }
    this.subCount += 1;
    entry.sub = `s${this.subCount}`;
    entry.status = "pending";
    this.bySub.set(entry.sub, entry);
    this.send({ type: "subscribe", sub: entry.sub, topic: entry.topic });
  }

  private connect(): void {
    this.clearRetry();
    this.checkRound += 1;
    this.heard = false;
    this.setState("connecting");
    let socket: LiveSocket;
    try {
      socket = this.options.socket(this.options.url, LIVE_SUBPROTOCOL);
    } catch {
      this.lost(null, 1006);
      return;
    }
    this.socket = socket;
    socket.onopen = () => this.onOpen(socket);
    socket.onmessage = (event) => this.onMessage(socket, event);
    socket.onclose = (event) => this.lost(socket, event.code);
    socket.onerror = () => undefined; // a close event always follows
  }

  private onOpen(socket: LiveSocket): void {
    if (socket !== this.socket) {
      return;
    }
    this.armWatchdog();
    // Spec 025 section a: the first message is `hello` with the CSRF token of the session.
    this.send({ type: "hello", csrf_token: this.options.csrfToken });
    this.setState("open");
    for (const entry of this.entries) {
      this.sendSubscribe(entry);
    }
  }

  private onMessage(socket: LiveSocket, event: MessageEvent): void {
    if (socket !== this.socket) {
      return;
    }
    // Round 2 (finding 8): only a valid frame counts. Malformed text, an unknown type and a frame
    // of an old or unknown `sub` change nothing: no watchdog, no backoff reset.
    const frame = parse(event.data);
    if (frame === null) {
      return;
    }
    const entry = typeof frame.sub === "string" ? this.bySub.get(frame.sub) : undefined;
    const valid = frame.type === "heartbeat" || (entry !== undefined && FRAME_TYPES.has(frame.type));
    if (!valid) {
      return;
    }
    this.armWatchdog();
    if (!this.heard) {
      // The first valid frame proves that the server accepted `hello`: the backoff starts again.
      this.heard = true;
      this.attempt = 0;
    }
    if (entry === undefined) {
      return; // a heartbeat
    }
    switch (frame.type) {
      case "subscribed":
        entry.status = "subscribed";
        this.changed();
        entry.handlers.subscribed();
        return;
      case "error":
      case "subscription.closed":
        entry.status = "closed";
        this.bySub.delete(frame.sub as string);
        this.changed();
        if (frame.type === "error") {
          entry.handlers.closed("error", typeof frame.code === "string" ? frame.code : undefined);
        } else {
          entry.handlers.closed("access");
        }
        return;
      case "view.refetch":
        entry.handlers.refetch();
        return;
      case "column.changed":
      case "task.left_board":
      case "task.changed":
      case "notifications.changed":
      case "project.changed":
        entry.handlers.frame(frame);
        return;
      default:
        return; // a frame type of a later packet
    }
  }

  // The current socket closed (or the client gave it up). `socket` null: it never existed.
  private lost(socket: LiveSocket | null, code: number): void {
    if (socket !== null && socket !== this.socket) {
      return;
    }
    const heard = this.heard;
    this.detach();
    if (code === SESSION_ENDED) {
      // Spec 027: the session ended. No reconnect. The app hides the content and reads /me.
      // Packet 073 (AC-29 rule 7): the listeners are not told. A told listener renders before
      // the purge of the app ends. After the purge, the app hides the content and disposes this
      // client.
      // Packet 085: the app learns of the end before any subscription reset. It freezes the old
      // screens, and its freeze hook halts this client, so every reset runs inside the freeze.
      // Without a hook, halt() resets here. After the hook, it is a no-op. A throwing callback
      // still stops the client.
      try {
        this.options.onSessionEnded();
      } finally {
        this.halt();
      }
      return;
    }
    this.resetEntries(false);
    if (code === CONNECTION_LIMIT) {
      // A 4003 close reconnects only when the user comes back to this tab (`wake`), so tabs of
      // one session do not push each other out in a loop. A sibling tab tells this tab of a
      // session end through the session signal (sessionSignal.ts).
      this.setState("waiting");
      return;
    }
    if (heard) {
      this.schedule();
      return;
    }
    // Round 2 (finding 2): a close before the first valid frame. A refused handshake has one form
    // (spec 027), and the CSRF token of an older session closes with 1008 after the open. The app
    // reads /me, and the next retry starts only after the answer.
    this.setState("waiting");
    const round = ++this.checkRound;
    this.verifying = true;
    void Promise.resolve()
      .then(() => this.options.onCheckSession())
      .catch(() => undefined)
      .then(() => {
        if (round !== this.checkRound) {
          return;
        }
        this.verifying = false;
        if (this.current === "waiting" && this.retry === null) {
          this.schedule();
        }
      });
  }

  private detach(): void {
    this.clearWatchdog();
    const socket = this.socket;
    this.socket = null;
    if (socket !== null) {
      socket.onopen = null;
      socket.onmessage = null;
      socket.onclose = null;
      socket.onerror = null;
    }
  }

  private resetEntries(ended: boolean): void {
    this.bySub.clear();
    for (const entry of this.entries) {
      entry.sub = null;
      entry.status = "pending";
    }
    for (const entry of [...this.entries]) {
      entry.handlers.reset(ended);
    }
  }

  private schedule(): void {
    this.clearRetry();
    const delay = retryDelay(this.attempt, this.options.random);
    this.attempt += 1;
    this.setState("waiting");
    this.retry = setTimeout(() => {
      this.retry = null;
      this.connect();
    }, delay);
  }

  private stop(ended: boolean): void {
    this.clearRetry();
    this.checkRound += 1;
    this.verifying = false;
    const socket = this.socket;
    const hadSocket = socket !== null;
    this.detach();
    if (socket !== null) {
      socket.close(1000);
    }
    if (hadSocket || this.current !== "stopped") {
      this.resetEntries(ended);
    }
    this.setState("stopped");
  }

  private readonly wake = (): void => {
    if (this.current === "waiting" && !this.verifying) {
      this.connect();
    }
  };

  private readonly visible = (): void => {
    if (document.visibilityState === "visible") {
      this.wake();
    }
  };

  // A page with an open socket does not enter the back-forward cache. A restored page gets a new
  // client after /me (App.tsx).
  private readonly pageHidden = (): void => {
    this.stop(false);
  };

  private armWatchdog(): void {
    this.clearWatchdog();
    const socket = this.socket;
    this.watchdog = setTimeout(() => {
      this.watchdog = null;
      if (socket !== null && socket === this.socket) {
        this.lost(socket, CLIENT_CLOSE);
        socket.close(CLIENT_CLOSE, "watchdog");
      }
    }, WATCHDOG_MS);
  }

  private clearWatchdog(): void {
    if (this.watchdog !== null) {
      clearTimeout(this.watchdog);
      this.watchdog = null;
    }
  }

  private clearRetry(): void {
    if (this.retry !== null) {
      clearTimeout(this.retry);
      this.retry = null;
    }
  }
}
