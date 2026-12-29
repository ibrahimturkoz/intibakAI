import { expect, type Page, test } from "@playwright/test";
import axe from "axe-core";
import { APP_ID, REPORT_ID } from "../src/test/fixtures";

const screens = [
  { name: "home", path: "/", role: null, ready: "Giriş yap" },
  { name: "login", path: "/login", role: null, ready: "Öğrenci olarak gir" },
  { name: "help", path: "/help", role: null, ready: "Yardım ve SSS" },
  { name: "verify", path: `/dogrula/${REPORT_ID}`, role: null, ready: "Rapor doğrulama" },
  { name: "kvkk", path: "/kvkk", role: "student", ready: "Metni okudum, devam et" },
  { name: "consent", path: "/consent", role: "student", ready: "Rıza vermeden devam et" },
  { name: "student", path: "/student", role: "student", ready: "Yeni başvuru" },
  {
    name: "student-application",
    path: `/student/applications/${APP_ID}`,
    role: "student",
    ready: "Durum takibi",
  },
  { name: "notifications", path: "/notifications", role: "student", ready: "Okundu işaretle" },
  { name: "commission", path: "/commission", role: "commission_chair", ready: "İncele" },
  {
    name: "commission-review",
    path: `/commission/applications/${APP_ID}`,
    role: "commission_chair",
    ready: "Yan yana karşılaştırma",
  },
  { name: "admin", path: "/admin", role: "system_admin", ready: "Sistem sağlığı" },
] as const;

async function open(page: Page, screen: (typeof screens)[number], theme: "light" | "dark") {
  await page.addInitScript((value) => localStorage.setItem("intibak-theme", value), theme);
  if (screen.role) {
    await page
      .context()
      .addCookies([{ name: "intibak_access", value: screen.role, url: "http://127.0.0.1:4310" }]);
  }
  await page.goto(screen.path);
  await expect(page.getByText(screen.ready, { exact: true }).first()).toBeVisible();
  await expect(page.locator('[aria-busy="true"]')).toHaveCount(0);
}

async function violations(page: Page) {
  await page.evaluate(axe.source);
  return page.evaluate(async () => {
    const runner = (window as unknown as { axe: typeof axe }).axe;
    const result = await runner.run(document, {
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
    });
    return result.violations.map((item) => `${item.id}: ${item.nodes[0]?.target.join(" ")}`);
  });
}

for (const screen of screens) {
  for (const theme of ["light", "dark"] as const) {
    test(`${screen.name} (${theme}) is accessible and fits the viewport`, async ({ page }) => {
      await open(page, screen, theme);
      expect(await violations(page)).toEqual([]);

      const layout = await page.evaluate(() => {
        const width = document.documentElement.clientWidth;
        const overflow = document.documentElement.scrollWidth - width;
        const clipped = Array.from(
          document.querySelectorAll("main button, main a, main input, main select, main textarea"),
        )
          .filter((node) => {
            const box = node.getBoundingClientRect();
            return box.width > 0 && (box.left < -1 || box.right > width + 1);
          })
          .map((node) => node.outerHTML.slice(0, 80));
        return { overflow, clipped, dark: document.documentElement.classList.contains("dark") };
      });
      expect(layout.dark).toBe(theme === "dark");
      expect(layout.overflow).toBeLessThanOrEqual(0);
      expect(layout.clipped).toEqual([]);

      // Computed styles are stable across operating systems, unlike font rasterization.
      const styles = await page.evaluate(() =>
        Array.from(
          document.querySelectorAll(
            "body, header, main, footer, [data-slot=card], h1, h2, button, a, input, select, textarea",
          ),
        )
          .map((node) => {
            const css = getComputedStyle(node);
            return [
              node.tagName.toLowerCase(),
              css.display,
              css.color,
              css.backgroundColor,
              css.borderTopColor,
              css.borderRadius,
              css.padding,
              css.fontSize,
              css.fontWeight,
            ].join(" | ");
          })
          .join("\n"),
      );
      expect(styles + "\n").toMatchSnapshot(`${screen.name}-${theme}.styles.txt`);
    });
  }
}

test("commission review keeps AI suggestion and decision controls apart", async ({ page }) => {
  const review = screens.find((item) => item.name === "commission-review")!;
  await open(page, review, "light");
  await expect(page.getByRole("note").first()).toContainText("nihai karar komisyonundur");
  await expect(page.getByText("Henüz komisyon işlemi yok")).toBeVisible();
  await page.getByRole("button", { name: "Onay" }).first().click();
  await expect(page.getByRole("alert").filter({ hasText: "gerekçe zorunludur" })).toBeVisible();
});

test("keyboard users reach the skip link first", async ({ page }) => {
  await open(page, screens[0], "light");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "İçeriğe geç" })).toBeFocused();
});
