import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const PAGES = [
  { path: "/", status: 200 },
  { path: "/paper", status: 200 },
  { path: "/privacy", status: 200 },
  { path: "/terms", status: 200 },
  { path: "/no-such-page", status: 404 },
];

for (const { path, status } of PAGES) {
  for (const colorScheme of ["light", "dark"] as const) {
    test(`${path} works in ${colorScheme} mode`, async ({ page }) => {
      const problems: string[] = [];
      page.on("console", (message) => {
        const expected = status === 404 && message.text().includes("404");
        if (message.type() === "error" && !expected) problems.push(message.text());
      });
      page.on("pageerror", (error) => problems.push(error.message));

      await page.emulateMedia({ colorScheme });
      const response = await page.goto(path, { waitUntil: "networkidle" });
      expect(response?.status()).toBe(status);
      await expect(page.locator("h1")).toHaveCount(1);

      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth,
      );
      expect(overflow).toBe(false);

      const { violations } = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
        .analyze();
      expect(violations.map(({ id, nodes }) => `${id}: ${nodes[0]?.html}`)).toEqual([]);
      expect(problems).toEqual([]);
    });
  }
}

test("the demo video and its poster are served", async ({ page, request }) => {
  await page.goto("/");
  const video = page.locator("video");
  await expect(video).toHaveAttribute("poster", "/joulegap-demo.jpg");
  expect((await request.get("/joulegap-demo.jpg")).headers()["content-type"]).toBe("image/jpeg");
  const file = await request.get("/joulegap-demo.mp4");
  expect(file.headers()["content-type"]).toBe("video/mp4");
  expect((await file.body()).length).toBeLessThan(5_000_000);
  await expect(page.getByRole("region", { name: "The study in 23 seconds" })).toContainText(
    "Sascha Ende",
  );
});

test("the home page links to every post", async ({ page }) => {
  await page.goto("/");
  const links = page.getByRole("region", { name: "Posts about this project" }).getByRole("link");
  await expect(links).toHaveCount(6);
  await expect(links.first()).toBeVisible();
});

test("buttons and links outside of text are easy to hit", async ({ page }) => {
  await page.goto("/");
  const small = await page
    .locator("header a, footer a, main button, main select, main input, main summary")
    .evaluateAll((elements) =>
      elements
        .filter((element) => element.getClientRects().length > 0)
        .filter((element) => element.getBoundingClientRect().height < 40)
        .map((element) => element.textContent),
    );
  expect(small).toEqual([]);
});

test("the footer shows the year, the author, support links and the live status", async ({
  page,
}) => {
  await page.goto("/");
  const footer = page.locator("footer");
  await expect(footer).toContainText(String(new Date().getFullYear()));
  for (const href of [
    "https://tanisheesh.in",
    "https://github.com/sponsors/tanisheesh",
    "https://buymeacoffee.com/tanisheesh",
    "/api-docs",
    "/privacy",
    "/terms",
  ]) {
    await expect(footer.locator(`a[href="${href}"]`)).toBeVisible();
  }
  await expect(footer).toContainText("All Systems Functional");
});

test("the footer says so when the health check fails", async ({ page }) => {
  await page.route("**/api/health", (route) => route.fulfill({ status: 503, body: "{}" }));
  await page.goto("/");
  await expect(page.locator("footer")).toContainText("System Degraded");
});

test("the API reference loads", async ({ page }) => {
  const errors: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  await page.goto("/api-docs");
  await expect(page.getByRole("heading", { name: "Status of the website" })).toBeVisible({
    timeout: 20_000,
  });
  expect(errors).toEqual([]);
});
