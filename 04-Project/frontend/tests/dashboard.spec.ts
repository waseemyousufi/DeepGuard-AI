import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { expect, test, type Page } from "@playwright/test";

async function downloadCsv(page: Page, name: string) {
  const pending = page.waitForEvent("download");
  await page.getByRole("button", { name, exact: true }).click();
  const download = await pending;
  const text = await readFile(await download.path(), "utf8");
  return text.trim().split(/\r?\n/);
}

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/DeepGuard/);
  await expect(page.getByRole("main")).toContainText("82,332 flows");
});

test("review flags stay with their model and only affect export status", async ({ page }) => {
  const main = page.getByRole("main");
  await page.getByLabel("Flow source").selectOption("sample");
  await expect(main).toContainText("12 flows");
  await page.getByLabel("Reveal label").check();
  await expect(main).toContainText("False alert");
  await page.getByRole("button", { name: "Alert Review" }).click();
  await page.getByRole("button", { name: "Mark reviewed" }).click();
  const model = page.getByLabel("Detection model");
  await model.selectOption("Logistic");
  await expect(page.getByRole("button", { name: "Mark reviewed" })).toBeVisible();
  await model.selectOption("DNN");
  await expect(page.getByRole("button", { name: "Reopen alert" })).toBeVisible();
  await page.getByLabel("Filter decisions").selectOption("Reviewed");
  await expect(main.locator("table").first().locator("tbody tr")).toHaveCount(1);

  await page.getByRole("button", { name: "Exports" }).click();
  const decisions = await downloadCsv(page, "All decisions");
  expect(decisions).toHaveLength(13);
  expect(decisions[0]).toBe("id,model,score,action,reason,review_status");
  expect(decisions[1]).toMatch(/^1,DNN,0\.89878\d+,Simulate block,score >= T2,Reviewed$/);
  const open = await downloadCsv(page, "Open alerts");
  expect(open).toEqual([decisions[0], ...decisions.filter((line) => line.endsWith(",Open"))]);
  expect(open).toHaveLength(10);
});

test("evaluation displays the sample metrics and exports all three models", async ({ page }) => {
  await page.getByLabel("Flow source").selectOption("sample");
  const main = page.getByRole("main");
  await expect(main).toContainText("12 flows");
  await page.getByRole("button", { name: "Evaluation" }).click();
  await expect(main).toContainText("Confusion matrix");
  await expect(main).toContainText("87.50%");
  await expect(main).toContainText("Detection by recorded category");
  await page.getByRole("button", { name: "Exports" }).click();
  const [header, ...rows] = await downloadCsv(page, "Model comparison");
  expect(rows.map((row) => row.split(",")[0])).toEqual(["DNN", "Logistic", "Autoencoder"]);
  expect(header).toContain("T1,T2");
  expect(rows[0].split(",")[header.split(",").indexOf("recall")]).toBe("0.875");
});

test("uploaded CSVs report schema errors and unlabeled files still score", async ({ page }) => {
  await page.getByLabel("Flow source").selectOption("upload");
  const input = page.locator('input[type="file"]');
  await input.setInputFiles({
    name: "bad.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("id,dur\n1,9\n"),
  });
  await expect(page.getByText(/Missing required fields/)).toBeVisible();
  await input.setInputFiles(resolve(__dirname, "../../data/features-only.csv"));
  const main = page.getByRole("main");
  await expect(main).toContainText("Unlabeled data");
  await expect(page.getByLabel("Reveal label")).toHaveCount(0);
  await expect(main).toContainText("0.898781");
  await page.getByRole("button", { name: "Evaluation" }).click();
  await expect(main).toContainText(/no label column|evaluation requires/i);
  await expect(main).not.toContainText("Confusion matrix");
});

test("mobile decision rows, paging and inspector stay in sync", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const firstRow = page.locator("tbody tr").first();
  await expect(firstRow.getByText("Simulate block")).toBeVisible();
  const bounds = await firstRow.getByText("Simulate block").boundingBox();
  expect(bounds!.x + bounds!.width).toBeLessThanOrEqual(390);
  await page.getByRole("button", { name: "Next page" }).click();
  await page.getByRole("button", { name: "Inspect flow 11", exact: true }).click();
  await expect(page.getByLabel("Flow ID", { exact: true })).toHaveValue("11");
  await page.getByRole("button", { name: "Next", exact: true }).click();
  await expect(page.getByLabel("Flow ID", { exact: true })).toHaveValue("12");
  await page.getByLabel("Detection model").selectOption("Autoencoder");
  await expect(page.getByText("Reconstruction MSE")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});

test("long uploaded values do not overlap decisions or metrics", async ({ page }) => {
  const protocol = "X".repeat(80);
  const service = "W".repeat(80);
  const category = "Y".repeat(80);
  const sample = await readFile(resolve(__dirname, "../../data/sample-flows.csv"), "utf8");
  const csv = sample
    .replace(",udp,-,", `,${protocol},${service},`)
    .replace(",Exploits,1", `,${category},1`);
  await page.getByLabel("Flow source").selectOption("upload");
  await page.getByLabel("Upload a flow table").setInputFiles({
    name: "long-values.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(csv),
  });

  async function checkCell(value: string) {
    const cell = page.getByRole("cell", { name: value, exact: true });
    await expect(cell).toBeVisible();
    expect(await cell.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(true);
  }

  await checkCell(protocol);
  await checkCell(service);
  await page.getByRole("button", { name: "Evaluation" }).click();
  await checkCell(category);
  await page.setViewportSize({ width: 390, height: 844 });
  await checkCell(category);
});

test("the slide 13 walkthrough matches the saved models on flow 254", async ({ page }) => {
  await page.getByLabel("Flow source").selectOption("sample");
  await expect(page.getByRole("main")).toContainText("12 flows");
  await page.getByLabel("Flow ID", { exact: true }).fill("254");
  const inspector = page.locator(".inspector");
  await expect(inspector.locator(".score-line")).toContainText("0.768059");
  await expect(inspector.locator(".badge")).toHaveText("Review");

  await page.getByRole("button", { name: "Alert Review" }).click();
  await expect(page.getByLabel("Flow ID", { exact: true })).toHaveValue("254");
  const comparison = page.locator("section").filter({
    has: page.getByRole("heading", { name: "Compare the selected flow" }),
  });
  await expect(comparison.locator("tbody .badge")).toHaveText(["Review", "Review", "Allow"]);
  await page.getByLabel("Reveal label").check();
  await expect(inspector).toContainText("Attack · Correct alert at T1");
  await page.getByRole("button", { name: "Mark reviewed" }).click();
  await page.getByRole("button", { name: "Exports" }).click();
  const open = await downloadCsv(page, "Open alerts");
  expect(open.some((row) => row.startsWith("254,"))).toBe(false);
  const all = await downloadCsv(page, "All decisions");
  expect(all.find((row) => row.startsWith("254,"))).toMatch(/,Review,.*,Reviewed$/);
});
