// TCP pass-through in the runner container (packet 015, review round 2). Chromium resolves
// pm.localhost to its own loopback address, so this forwards 127.0.0.1:<port> to the development
// proxy on the e2e Compose network. It passes bytes only: TLS stays between Chromium and Nginx,
// with the full certificate check.
import net from "node:net";

const port = Number(process.argv[2]);
const host = process.argv[3];
if (!Number.isInteger(port) || port < 1 || port > 65535 || !host) {
  console.error("usage: node forward.mjs <port> <proxy host>");
  process.exit(64);
}

const server = net.createServer((client) => {
  const upstream = net.connect(port, host);
  const close = () => {
    client.destroy();
    upstream.destroy();
  };
  client.on("error", close);
  upstream.on("error", close);
  client.pipe(upstream).pipe(client);
});
server.listen(port, "127.0.0.1", () => {
  console.log(`forward.mjs: 127.0.0.1:${port} -> ${host}:${port}`);
});
