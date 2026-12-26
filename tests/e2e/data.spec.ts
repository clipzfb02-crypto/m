import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";
import { logFood, openAdd, openApp, setOwnTargets, summary } from "./helpers";

test("a backup restores the whole diary on a new device", async ({ page, browser }) => {
  await openApp(page);
  await setOwnTargets(page);
  await page.getByRole("button", { name: "Take a photo of a meal" }).waitFor();
  await page.locator("input[type=file]").first().setInputFiles("tests/fixtures/meal.jpg");
  await page.getByRole("button", { name: "Save meal" }).click();
  await page.getByRole("link", { name: "Settings" }).click();
  const [backup] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Save a backup" }).click()]);
  const [sheet] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: /spreadsheet/ }).click()]);
  expect(await readFile(await sheet.path(), "utf8")).toContain("Fried eggs");

  const phone = await browser.newPage({ serviceWorkers: "block" });
  await openApp(phone);
  await phone.getByText("Restore a backup").click();
  await phone.locator("input[type=file]").setInputFiles({ name: "b.json", mimeType: "application/json", buffer: await readFile(await backup.path()) });
  await expect(phone.getByText("1 meal and 1 photo")).toBeVisible();
  await phone.getByRole("button", { name: "Merge into my diary" }).click();
  await expect(summary(phone)).toContainText("442 eaten");
  await expect(phone.getByRole("link", { name: /Fried eggs/ }).locator("img")).toBeVisible();
  await phone.close();
});

test("deleting everything needs the word and starts over", async ({ page }) => {
  await openApp(page);
  await setOwnTargets(page);
  await page.getByRole("link", { name: "Settings" }).click();
  await page.getByRole("button", { name: "Delete everything…" }).click();
  await page.getByRole("button", { name: "Delete everything", exact: true }).click();
  await expect(page.getByText("Type DELETE in capital letters")).toBeVisible();
  await page.getByLabel("Type DELETE to confirm").fill("DELETE");
  await page.getByRole("button", { name: "Delete everything", exact: true }).click();
  await expect(page.getByRole("heading", { name: "What's your goal?" })).toBeVisible();
});

test("weight, water and food show up in progress", async ({ page }) => {
  await openApp(page);
  await setOwnTargets(page);
  await logFood(page, { name: "Porridge", kcal: "300" });
  const water = page.getByRole("region", { name: "Water" });
  await water.getByRole("button", { name: /^\+/ }).first().click();
  await expect(water.getByRole("button", { name: /^Undo last/ })).toBeEnabled();
  await page.getByRole("link", { name: "Progress" }).click();
  await expect(page.getByText("1 day", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Add weight" }).click();
  await page.getByRole("dialog").getByLabel(/Weight/).fill("80");
  await page.getByRole("dialog").getByRole("button", { name: /Save/ }).click();
  await expect(page.getByRole("list", { name: "Weigh-ins" })).toContainText("80");
});

test("a favorite is offered first and can be removed", async ({ page }) => {
  await openApp(page);
  await setOwnTargets(page);
  await logFood(page, { name: "Porridge", kcal: "300" });
  await page.getByRole("link", { name: /Porridge/ }).click();
  await page.getByRole("button", { name: "Save as a favorite" }).click();
  await expect(page.getByRole("button", { name: "Remove from favorites" })).toBeVisible();
  await page.getByRole("link", { name: "Diary" }).click();
  await openAdd(page);
  await page.getByRole("region", { name: "Favorites" }).getByRole("button", { name: /Porridge/ }).click();
  await expect(summary(page)).toContainText("600 eaten");
});

test.describe("offline", () => {
  test.use({ serviceWorkers: "allow" });

  test("the app opens and logs a meal without a connection", async ({ page, context }) => {
    await openApp(page);
    await setOwnTargets(page);
    await page.evaluate(() => navigator.serviceWorker.ready);
    await page.reload();
    await context.setOffline(true);
    await page.reload();
    await logFood(page, { name: "Porridge", kcal: "300" });
    await page.reload();
    await expect(summary(page)).toContainText("300 eaten");
  });
});
