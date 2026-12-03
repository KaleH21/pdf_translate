import { expect, test, type Page } from "@playwright/test";

const realModel = process.env.DOCUTRANSLATE_E2E_REAL_MODEL === "1";

function nativePdf(mismatch = false) {
  const objects = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Count 2 /Kids [3 0 R 4 0 R] >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 6 0 R >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 7 0 R >>",
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
  ];
  for (const value of [
    "The supply voltage is 3.50 V [12].",
    mismatch ? "Fixture mismatch at 001 mV." : "Results appear in the final report.",
  ]) {
    const stream = `BT /F1 14 Tf 60 700 Td (${value}) Tj ET\n`;
    objects.push(`<< /Length ${stream.length} >>\nstream\n${stream}endstream`);
  }
  let pdf = "%PDF-1.4\n";
  const offsets: number[] = [];
  objects.forEach((object, index) => {
    offsets.push(pdf.length);
    pdf += `${index + 1} 0 obj\n${object}\nendobj\n`;
  });
  const xref = pdf.length;
  pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
  for (const offset of offsets) pdf += `${String(offset).padStart(10, "0")} 00000 n \n`;
  pdf += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(pdf);
}

async function selectPdf(page: Page, buffer: Buffer, name = "technical-notes.pdf") {
  await page.getByRole("button", { name: "Tải PDF lên" }).first().click();
  const dialog = page.getByRole("dialog", { name: "Tải PDF lên" });
  await dialog.getByLabel("Chọn tệp PDF").setInputFiles({
    name, mimeType: "application/pdf", buffer,
  });
  await dialog.getByRole("button", { name: "Tải PDF lên" }).click();
  return dialog;
}

test("uploads, reconnects, reviews, exports, reopens and deletes a local PDF", async ({ page }, testInfo) => {
  test.setTimeout(85_000);
  const external: string[] = [];
  await page.route("**/*", async (route) => {
    const url = new URL(route.request().url());
    if (!["127.0.0.1", "localhost"].includes(url.hostname)) {
      external.push(url.origin);
      await route.abort();
    } else {
      await route.continue();
    }
  });

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Tài liệu" })).toBeVisible();
  const dialog = await selectPdf(page, Buffer.from("bad pdf"), "invalid.pdf");
  await expect(dialog.getByRole("alert")).toHaveText("Tệp đã chọn không phải PDF.");
  await dialog.getByLabel("Chọn tệp PDF").setInputFiles({
    name: "technical-notes.pdf", mimeType: "application/pdf", buffer: nativePdf(),
  });
  await dialog.getByRole("button", { name: "Tải PDF lên" }).click();
  await expect(page.getByRole("heading", { name: "technical-notes.pdf" })).toBeVisible();
  await expect(page.getByRole("img", { name: "PDF gốc, trang 1" })).toBeVisible();
  if (!realModel) await page.route("**/jobs/*/events", (route) => route.abort());
  await page.getByRole("button", { name: "Bắt đầu dịch" }).click();
  if (!realModel) {
    await expect(page.getByText("Đang kết nối lại…")).toBeVisible();
    await page.unroute("**/jobs/*/events");
  }

  await page.reload();
  await expect(page.getByText("Dịch hoàn tất", { exact: true })).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("3.50 V [12]", { exact: false })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 850 });
  await page.getByRole("button", { name: "Trang sau" }).click();
  await page.getByRole("tab", { name: "Bản dịch" }).click();
  await expect(page.getByText("Trang gốc 2 / 2")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Bản dịch tiếng Việt" })).toBeVisible();

  await page.getByRole("button", { name: "Xuất PDF" }).click();
  await expect(page.getByRole("link", { name: "Tải PDF xuống" })).toBeVisible({ timeout: 20_000 });
  await page.reload();
  const downloadLink = page.getByRole("link", { name: "Tải PDF xuống" });
  await expect(downloadLink).toBeVisible();
  const download = page.waitForEvent("download");
  await downloadLink.click();
  const exported = await download;
  expect(exported.suggestedFilename()).toBe("technical-notes-vi.pdf");
  if (realModel) {
    const location = testInfo.outputPath("technical-notes-vi.pdf");
    await exported.saveAs(location);
    await testInfo.attach("Vietnamese PDF", { path: location, contentType: "application/pdf" });
  }
  await page.getByRole("button", { name: "Xóa tài liệu" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Xóa tài liệu" }).click();
  await expect(page.getByRole("heading", { name: "Tài liệu" })).toBeVisible();
  await expect(page.getByRole("link", { name: "technical-notes.pdf" })).toHaveCount(0);
  expect(external).toEqual([]);
});

test("shows local model setup and prevents starting when assets are missing", async ({ page }) => {
  test.skip(realModel);
  await page.route("**/models/status", (route) => route.fulfill({
    json: { status: "MISSING", reason: "Fixture assets are absent" },
  }));
  await page.goto("/");
  await selectPdf(page, nativePdf(), "model-check.pdf");
  await expect(page.getByText("Mô hình chưa sẵn sàng")).toBeVisible();
  await expect(page.getByRole("button", { name: "Bắt đầu dịch" })).toBeDisabled();
  await page.getByRole("button", { name: "Xóa tài liệu" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Xóa tài liệu" }).click();
  await expect(page.getByRole("heading", { name: "Tài liệu" })).toBeVisible();
});

test("keeps committed output visible and locates a failed protected segment", async ({ page }) => {
  test.skip(realModel);
  await page.goto("/");
  await selectPdf(page, nativePdf(true), "partial.pdf");
  await page.getByRole("button", { name: "Bắt đầu dịch" }).click();
  await expect(page.getByText("Dịch thất bại", { exact: true })).toBeVisible();
  await expect(page.getByText("Bản dịch chưa hoàn chỉnh")).toBeVisible();
  await expect(page.getByText("3.50 V [12]", { exact: false })).toBeVisible();
  await expect(page.getByRole("button", { name: "Xuất PDF" })).toBeDisabled();
  await page.getByRole("button", { name: "Xem trang" }).click();
  await expect(page.getByText("Trang gốc 2 / 2")).toBeVisible();
  await expect(page.getByText("Fixture mismatch at 001 mV.", { exact: true })).toBeVisible();
  await expect(page.getByText("Văn bản gốc", { exact: false })).toBeVisible();
  await page.getByRole("button", { name: "Xóa tài liệu" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Xóa tài liệu" }).click();
  await expect(page.getByRole("heading", { name: "Tài liệu" })).toBeVisible();
});
