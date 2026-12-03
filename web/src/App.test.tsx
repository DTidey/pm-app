// Packet 002-api-web-skeleton, AC9: the placeholder page renders.
import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { App } from "./App";

test("renders the placeholder page", () => {
  render(<App />);
  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("pm-app");
  expect(screen.getByRole("main").textContent).toContain("not built yet");
});
