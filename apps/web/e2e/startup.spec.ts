import { expect, test } from "@playwright/test";

test("the production web app reaches the local API", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("link", { name: "DocuTranslate" })).toBeVisible();
  await expect(page.getByRole("status").filter({ hasText: "API cục bộ đang hoạt động." }))
    .toHaveCount(1);
});
