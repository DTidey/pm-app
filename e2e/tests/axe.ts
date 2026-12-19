// Packet 063: the axe-core scan of one screen against WCAG 2.2 level A and AA (David Tidey,
// 2026-12-18). A violation fails the test. The one list of excluded rules is below.
import AxeBuilder from "@axe-core/playwright";
import { type Page, expect, test } from "@playwright/test";

// The axe-core tags of WCAG 2.0, 2.1 and 2.2 at level A and AA. axe-core 4.14 has no "wcag22a"
// tag: WCAG 2.2 adds no level A rule that axe-core can test.
export const WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

// The known false positives. Each entry names the axe-core rule and the reason. Spec 063 lists
// the same entries. An entry turns the rule off on every screen.
export const EXCLUDED_RULES: { rule: string; reason: string }[] = [];

// Merge with packet 064: a change of viewport starts short opacity transitions (the card controls
// fade in over 120 ms). axe-core reads the colours mid-fade and reports a false contrast failure,
// so the scan waits for each running CSS transition to end. Endless animations are not waited for.
async function transitionsSettled(page: Page): Promise<void> {
  await page.evaluate(async () => {
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    const running = document.getAnimations().filter((animation) => animation instanceof CSSTransition);
    await Promise.all(running.map((animation) => animation.finished.catch(() => undefined)));
  });
}

export async function scan(page: Page, screen: string): Promise<void> {
  await transitionsSettled(page);
  let builder = new AxeBuilder({ page }).withTags(WCAG_TAGS);
  if (EXCLUDED_RULES.length > 0) {
    builder = builder.disableRules(EXCLUDED_RULES.map((entry) => entry.rule));
  }
  const results = await builder.analyze();
  await test.info().attach(`axe ${screen}`, {
    body: JSON.stringify({ url: results.url, violations: results.violations }, null, 2),
    contentType: "application/json",
  });
  const found = results.violations.map(
    (violation) => `${violation.id} (${violation.impact}): ${violation.nodes.map((node) => node.target.join(" ")).join(", ")}`,
  );
  console.log(`[axe] ${screen}: ${found.length} violations, ${results.passes.length} rules passed, ${results.incomplete.length} to review`);
  for (const line of found) {
    console.log(`[axe] ${screen}: ${line}`);
  }
  expect(found, `axe-core violations of WCAG 2.2 A and AA on ${screen}`).toEqual([]);
}
