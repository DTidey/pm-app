import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  // Packet 013: the development server answers every page path, for example /projects/<id>,
  // with index.html. This is the Vite default, set here so that a test can check it.
  appType: "spa",
  plugins: [react()],
  test: {
    environment: "jsdom",
    setupFiles: ["./src/testSetup.ts"],
  },
});
