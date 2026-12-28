import { devices, expect, test, type Page } from "@playwright/test";

const chart = (page: Page) =>
  page.getByRole("img", { name: /Speedup against power/ }).filter({ visible: true });

test("the filters change the chart and the table together", async ({ page }) => {
  await page.goto("/");
  await page.getByText("Show the numbers").click();
  const rows = page.getByRole("region", { name: "All comparisons" }).locator("tbody tr");
  await expect(rows).toHaveCount(90);

  await page.getByRole("combobox", { name: "Change" }).selectOption("Spinning");
  await expect(rows).toHaveCount(6);
  await page
    .getByRole("combobox", { name: "Processor" })
    .selectOption({ label: "Boost off (33 changes)" });
  await expect(rows).toHaveCount(3);

  await page.getByRole("combobox", { name: "Change" }).selectOption("Vector code");
  await expect(page.getByText("This kind was not measured with boost off.")).toBeVisible();
});

async function findMark(page: Page) {
  await page.goto("/");
  await page.getByRole("combobox", { name: "Change" }).selectOption("Spinning");
  await chart(page).scrollIntoViewIfNeeded();
  const area = await chart(page).locator("path.fill-orange").last().boundingBox();
  if (!area) throw new Error("the chart has no orange mark");
  return { x: area.x + area.width / 2, y: area.y + area.height / 2 };
}

test("pointing at a mark names the change, and Escape or leaving hides it", async ({ page }) => {
  const spot = await findMark(page);
  const tooltip = page.locator("strong", { hasText: "Wait loop" });
  await page.mouse.move(spot.x, spot.y);
  await expect(tooltip).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(tooltip).toHaveCount(0);
  await page.mouse.move(spot.x + 1, spot.y);
  await expect(tooltip).toBeVisible();
  await page.mouse.move(0, 0);
  await expect(tooltip).toHaveCount(0);
});

test("a tap keeps the name of a change open until the next tap elsewhere", async ({ browser }) => {
  const context = await browser.newContext({
    ...devices["Pixel 7"],
    baseURL: test.info().project.use.baseURL,
  });
  const page = await context.newPage();
  const spot = await findMark(page);
  const tooltip = page.locator("strong", { hasText: "Wait loop" });
  await page.touchscreen.tap(spot.x, spot.y);
  await expect(tooltip).toBeVisible();
  await page.getByRole("heading", { name: "Power against speed" }).tap();
  await expect(tooltip).toHaveCount(0);
  await context.close();
});

test("the form places a change in the chart and explains bad input", async ({ page }) => {
  await page.goto("/");
  const cross = chart(page).getByTestId("own-change");
  const answer = page.locator("output");
  await expect(answer).toHaveText("Faster, and 20% less energy.");
  const before = await cross.getAttribute("d");

  await page.getByRole("spinbutton", { name: "Power ratio" }).fill("3");
  await expect(answer).toHaveText("Faster, but 100% more energy.");
  expect(await cross.getAttribute("d")).not.toBe(before);

  const edge = page.getByText("the cross sits at its edge");
  await expect(edge).toHaveCount(0);
  await page.getByRole("spinbutton", { name: "Speedup" }).fill("50");
  await expect(edge).toBeVisible();

  await page.getByRole("spinbutton", { name: "Speedup" }).fill("");
  await expect(answer).toHaveText("Enter two numbers between 0.01 and 1000.");
  await expect(page.getByRole("spinbutton", { name: "Speedup" })).toHaveAttribute(
    "aria-invalid",
    "true",
  );
  await expect(cross).toHaveCount(0);
});

test("the results can be read without JavaScript", async ({ browser, baseURL }) => {
  const context = await browser.newContext({ javaScriptEnabled: false, baseURL });
  const page = await context.newPage();
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    "Does faster code use less energy?",
  );
  await expect(chart(page)).toBeVisible();
  await expect(page.getByText("4 of 6 diverge")).toBeVisible();
  await context.close();
});

test("the install commands can be copied", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/");
  await page.getByRole("button", { name: "Copy" }).first().click();
  await expect(page.getByRole("button", { name: "Copied" })).toBeVisible();
  const text = await page.evaluate(() => navigator.clipboard.readText());
  expect(text).toContain("git clone https://github.com/tanisheesh/joulegap");
});

test("a refused copy tells the user what to do", async ({ page }) => {
  await page.addInitScript(() => {
    navigator.clipboard.writeText = () => Promise.reject(new Error("refused"));
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Copy" }).first().click();
  await expect(page.getByText("Select the text to copy it")).toBeVisible();
});
