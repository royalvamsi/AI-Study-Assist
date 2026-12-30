import { test, expect } from "@playwright/test";
const live = process.env.LIVE_AI === "1";
test.afterEach(async ({ page }) => {
  if (live && (await page.context().cookies()).some((c) => c.name === "sid")) {
    await page.request.delete("/api/account", { headers: { "x-study": "1" } });
  }
});
test("learning journey", async ({ page }) => {
  const btn = (name: string) =>
    page.getByRole("button", { name, exact: true }).first();
  const shot = async (name: string) =>
    page.screenshot({ path: "../docs/" + name + ".png", fullPage: true });
  const fit = async () =>
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    ).toBeTruthy();
  page.on("pageerror", (e) => {
    throw e;
  });
  await page.goto("/");
  await btn("Get started").waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  await shot("welcome");
  await btn("Get started").click();
  await page.getByLabel("Email").fill("Maya@" + Date.now() + ".test");
  await page.getByLabel("Password").fill("test-only-password");
  await btn("Create account").click();
  await btn("Upload notes").waitFor();
  await page
    .locator("img")
    .first()
    .evaluate((e: HTMLImageElement) => e.decode());
  for (const width of [360, 390, 768, 1024, 1440, 1920]) {
    await page.setViewportSize({ width, height: 900 });
    await fit();
    if (width === 390 || width === 1440) await shot("home-" + width);
  }
  await btn("Upload notes").click();
  await page.locator("[type=file]").setInputFiles({
    name: "Biology.txt",
    mimeType: "text/plain",
    buffer: Buffer.from(
      "Mitochondria supply energy inside living cells. Photosynthesis produces sugars from sunlight.",
    ),
  });
  await page.getByText(/Ready/).waitFor();
  await btn("Ask Milo").click();
  await page
    .getByLabel("Question", { exact: true })
    .fill("What are mitochondria?");
  await btn("Send").click();
  if (!live)
    await page
      .getByText(/Local excerpts/)
      .last()
      .waitFor();
  await btn("[1] Biology.txt · p. 1").click();
  await btn("Close").click();
  await btn("Quizzes").click();
  await btn("Create quiz").click();
  await btn("Open quiz").click();
  await page.getByLabel(/Timed practice/).check();
  if (live) {
    await page.locator("article button").last().click();
    await btn("Continue").click();
  } else {
    await btn("mitochondria").click();
    await page.getByText("Correct", { exact: true }).waitFor();
    await btn("Continue").click();
    await page
      .locator("article button")
      .filter({ hasText: /^produces$/ })
      .click();
    await btn("Continue").click();
    await btn("Retry missed questions").click();
    await expect(page.getByText("1 of 1", { exact: true })).toBeVisible();
  }
  await btn("Flashcards").click();
  await btn("Create flashcards").click();
  await btn("Open flashcards").click();
  await page.locator(".flip").click();
  await btn("Good").click();
  await btn("Planner").click();
  await btn("Create plan").click();
  await btn("Open plan").click();
  await page.locator("article input[type=checkbox]").first().click();
  await expect(
    page.locator("article input[type=checkbox]").first(),
  ).toBeChecked();
  const saved = page.waitForEvent("download");
  await btn("Export pending sessions").click();
  expect((await saved).suggestedFilename()).toBe("revision.ics");
  await btn("Progress").click();
  await expect(page.getByText("Recent quiz accuracy")).toBeVisible();
  await btn("Settings").click();
  await page.getByLabel(/Use previous messages/).uncheck();
  await page.getByLabel(/Add reminders/).check();
  await btn("Save preferences").click();
  await btn("Upload notes").waitFor();
  await btn("Settings").click();
  await expect(page.getByLabel(/Use previous messages/)).not.toBeChecked();
  await btn("Resource Explorer").click();
  await page.getByLabel("Lowest eligible price first").check();
  await btn("Compare resources").click();
  await page.locator(".winner").waitFor();
  await expect(page.locator(".winner")).toContainText("Lowest eligible price");
  if (process.env.PREVIEW === "https://127.0.0.1:8443") {
    await expect(page.locator(".winner")).toContainText("SAVE200");
    await expect(page.locator(".winner")).toContainText("INR 500");
  }
  await shot("compare");
  const merchantTest =
    (await page.locator(".winner a").count()) > 0 &&
    process.env.PREVIEW !== "https://127.0.0.1:8443";
  await page.getByLabel(/Budget/).fill("499");
  await btn("Compare resources").click();
  if (merchantTest) {
    await expect(page.locator(".winner")).toContainText("INR 0");
    await expect(page.locator(".winner a")).toHaveAttribute(
      "href",
      /^https:\/\/www\.simplilearn\.com\//,
    );
  } else {
    await expect(page.getByText(/No matches/)).toBeVisible();
  }
  await page.setViewportSize({ width: 360, height: 800 });
  await fit();
  await btn("Theme").click();
  await btn("Menu").click();
  await btn("Settings").click();
  page.on("dialog", (d) => d.accept());
  await btn("Delete account").click();
  await btn("Get started").waitFor();
});

test("scan a page and follow a citation through the library", async ({
  page,
}) => {
  test.skip(process.env.STUDY_OCR_TEST !== "1", "Requires native OCR");
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true }).first();
  await page.goto("/");
  await button("Get started").click();
  await page.getByLabel("Email").fill("ocr" + Date.now() + "@example.test");
  await page.getByLabel("Password").fill("test-only-password");
  await button("Create account").click();
  await button("Upload notes").click();
  const data = await page.evaluate(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 1050;
    canvas.height = 210;
    const g = canvas.getContext("2d")!;
    g.fillStyle = "white";
    g.fillRect(0, 0, 1050, 210);
    g.fillStyle = "black";
    g.font = "54px Arial";
    g.fillText("Solar energy is renewable", 35, 95);
    return canvas.toDataURL().split(",")[1];
  });
  await page.locator("[type=file]").setInputFiles({
    name: "Scan.png",
    mimeType: "image/png",
    buffer: Buffer.from(data, "base64"),
  });
  await page.getByText(/Ready/).waitFor();
  await button("Ask Milo").click();
  await page.getByLabel("Question", { exact: true }).fill("Solar energy");
  await button("Send").click();
  await button("[1] Scan.png · p. 1").click();
  await expect(page.getByRole("dialog")).toContainText(/renewable/i);
  await button("Close").click();
  await button("Settings").click();
  page.on("dialog", (d) => d.accept());
  await button("Delete account").click();
  await button("Get started").waitFor();
});
