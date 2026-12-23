// Packet 096 AC6 (DEC-52.12): the CSP check of the Base UI Dialog. The production CSP has
// `style-src 'self'`, so the Dialog must not add a <style> element.
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import { Checkbox } from "./checkbox";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "./dialog";

afterEach(cleanup);

test("dec52.12 an open dialog adds no style element", async () => {
  const before = document.querySelectorAll("style").length;
  render(
    <Dialog open>
      <DialogContent>
        <DialogTitle>Change team</DialogTitle>
        <DialogDescription>2 selected.</DialogDescription>
      </DialogContent>
    </Dialog>,
  );
  await screen.findByRole("dialog", { name: "Change team" });
  expect(document.querySelectorAll("style")).toHaveLength(before);
});

test("dec52.12 Escape closes the dialog through onOpenChange", async () => {
  let open = true;
  const view = render(
    <Dialog open onOpenChange={(next) => (open = next)}>
      <DialogContent>
        <DialogTitle>Preview</DialogTitle>
      </DialogContent>
    </Dialog>,
  );
  fireEvent.keyDown(await screen.findByRole("dialog"), { key: "Escape" });
  await waitFor(() => expect(open).toBe(false));
  view.unmount();
});

test("the checkbox is a native input with its label", () => {
  render(<Checkbox aria-label="Select T-1" defaultChecked={false} />);
  const box = screen.getByRole("checkbox", { name: "Select T-1" }) as HTMLInputElement;
  expect(box.tagName).toBe("INPUT");
  expect(box.type).toBe("checkbox");
  fireEvent.click(box);
  expect(box.checked).toBe(true);
});
