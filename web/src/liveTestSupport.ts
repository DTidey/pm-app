// Packet 029: fake sockets for the live tests. `InertSocket` never opens (testSetup gives it to
// every test). `FakeServer` hands out `FakeSocket`s that a test opens, feeds and closes.
import { act } from "@testing-library/react";

import type { LiveSocket, SocketFactory } from "./live";

export class InertSocket {
  readyState = 0;
  onopen = null;
  onmessage = null;
  onclose = null;
  onerror = null;
  send(): void {}
  close(): void {}
}

export class FakeSocket implements LiveSocket {
  readyState = 0;
  onopen: ((event: Event) => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onclose: ((event: CloseEvent) => void) | null = null;
  onerror: ((event: Event) => void) | null = null;
  readonly sent: Record<string, unknown>[] = [];
  closedBy: number | null = null;

  constructor(
    readonly url: string,
    readonly protocol: string,
  ) {}

  send(data: string): void {
    this.sent.push(JSON.parse(data) as Record<string, unknown>);
  }

  close(code = 1000): void {
    this.closedBy = code;
    this.readyState = 3;
  }

  open(): void {
    act(() => {
      this.readyState = 1;
      this.onopen?.(new Event("open"));
    });
  }

  frame(frame: Record<string, unknown> | string): void {
    const data = typeof frame === "string" ? frame : JSON.stringify(frame);
    act(() => {
      this.onmessage?.(new MessageEvent("message", { data }));
    });
  }

  // The server closes the socket. A close before the open is a refused handshake (code 1006).
  serverClose(code: number): void {
    act(() => {
      this.readyState = 3;
      this.onclose?.(new CloseEvent("close", { code }));
    });
  }

  // The `sub` of the last subscribe message for `topic`.
  subOf(topic: string): string {
    const found = [...this.sent].reverse().find((m) => m.type === "subscribe" && m.topic === topic);
    if (found === undefined) {
      throw new Error(`no subscribe for ${topic}: ${JSON.stringify(this.sent)}`);
    }
    return String(found.sub);
  }
}

export class FakeServer {
  readonly sockets: FakeSocket[] = [];
  readonly factory: SocketFactory = (url, protocol) => {
    const socket = new FakeSocket(url, protocol);
    this.sockets.push(socket);
    return socket;
  };

  get last(): FakeSocket {
    const socket = this.sockets.at(-1);
    if (socket === undefined) {
      throw new Error("no socket");
    }
    return socket;
  }

  // Open the last socket and confirm every subscribe on it.
  accept(): FakeSocket {
    const socket = this.last;
    socket.open();
    for (const message of socket.sent.filter((m) => m.type === "subscribe")) {
      socket.frame({ type: "subscribed", sub: message.sub });
    }
    return socket;
  }
}
