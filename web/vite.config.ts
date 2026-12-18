import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  // Packet 013: the development server answers every page path, for example /projects/<id>,
  // with index.html. This is the Vite default, set here so that a test can check it.
  appType: "spa",
  // Packet 064: Tailwind CSS v4 builds the one packaged stylesheet (CSP-01, style-src 'self').
  plugins: [react(), tailwindcss()],
  // Packet 064: the "@/" import alias of shadcn/ui comes from the paths of tsconfig.json.
  resolve: { tsconfigPaths: true },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/testSetup.ts"],
  },
});
