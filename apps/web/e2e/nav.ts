import type { Page } from "@playwright/test";
export async function navigate(page: Page, name: string) {
  const link = page.getByRole("link", { name, exact: true });
  if (!(await link.first().isVisible()))
    await page.getByRole("button", { name: "More", exact: true }).click();
  await link.last().click();
}
