import { expect, test } from "@playwright/test";

test("real built UI: register, reload, logout, denied old token and login", async ({
  page,
  context,
}) => {
  const email = `e2e-${test.info().project.name}-${Date.now()}@example.com`;
  await page.goto("/register");
  await page.getByLabel("Электронная почта").fill(email);
  await page.getByLabel("Пароль").fill("Example9!");
  await page.getByRole("button", { name: "Зарегистрироваться" }).click();
  await expect(page.getByText(email, { exact: true })).toBeVisible();
  const old = (await context.cookies()).find((c) => c.name === "session")!;
  expect(old.httpOnly).toBe(true);
  await page.reload();
  await expect(page.getByText(email, { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Выйти" }).click();
  await expect(page.getByRole("button", { name: "Войти" })).toBeVisible();
  const denied = await page.request.get("/api/v1/auth/me", {
    headers: { Cookie: `session=${old.value}` },
  });
  expect(denied.status()).toBe(401);
  await page.getByLabel("Электронная почта").fill(email);
  await page.getByLabel("Пароль").fill("Another9!");
  await page.getByRole("button", { name: "Войти" }).click();
  await expect(page.getByRole("alert")).toContainText(
    "Неверная почта или пароль",
  );
  await page.getByLabel("Пароль").fill("Example9!");
  await page.getByRole("button", { name: "Войти" }).click();
  await expect(page.getByText(email, { exact: true })).toBeVisible();
  expect(await page.evaluate(() => localStorage.length)).toBe(0);
  expect(new URL(page.url()).search).toBe("");
});

test("form layout and accessible controls at 360px", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 844 });
  await page.goto("/register");
  await expect(
    page.getByRole("button", { name: "Зарегистрироваться" }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  for (const element of await page.locator("input, button").all()) {
    const box = await element.boundingBox();
    expect(box!.height).toBeGreaterThanOrEqual(44);
    expect(box!.width).toBeGreaterThanOrEqual(44);
  }
  await page.getByLabel("Электронная почта").focus();
  expect(
    await page
      .getByLabel("Электронная почта")
      .evaluate((el) => getComputedStyle(el).outlineStyle),
  ).not.toBe("none");
  await page.screenshot({
    path: `../.local/screens/register-360-${test.info().project.name}.png`,
    fullPage: true,
  });
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/login");
  await page.screenshot({
    path: `../.local/screens/login-1280-${test.info().project.name}.png`,
    fullPage: true,
  });
  expect((await page.request.get("/api/v1/unknown")).status()).toBe(404);
});

test("network logout failure preserves user; pending login blocks duplicate submission", async ({
  page,
}) => {
  const email = `network-${test.info().project.name}-${Date.now()}@example.com`;
  await page.goto("/register");
  await page.getByLabel("Электронная почта").fill(email);
  await page.getByLabel("Пароль").fill("Example9!");
  await page.getByRole("button", { name: "Зарегистрироваться" }).click();
  await expect(page.getByText(email, { exact: true })).toBeVisible();
  await page.route("**/api/v1/auth/logout", (route) => route.abort("failed"));
  await page.getByRole("button", { name: "Выйти" }).click();
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page.getByText(email, { exact: true })).toBeVisible();
  await page.unroute("**/api/v1/auth/logout");
  await page.getByRole("button", { name: "Выйти" }).click();
  await expect(page.getByRole("button", { name: "Войти" })).toBeVisible();
  let release!: () => void;
  let requests = 0;
  const pending = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/api/v1/auth/login", async (route) => {
    requests++;
    await pending;
    await route.continue();
  });
  await page.getByLabel("Электронная почта").fill(email);
  await page.getByLabel("Пароль").fill("Example9!");
  await page.getByRole("button", { name: "Войти" }).click();
  await expect.poll(() => requests).toBe(1);
  await expect(page.getByRole("button", { name: "Войти" })).toBeDisabled();
  await page.locator("form").evaluate((form) => {
    form.dispatchEvent(
      new Event("submit", { bubbles: true, cancelable: true }),
    );
    form.dispatchEvent(
      new Event("submit", { bubbles: true, cancelable: true }),
    );
  });
  expect(requests).toBe(1);
  release();
  await expect(page.getByText(email, { exact: true })).toBeVisible();
  expect(requests).toBe(1);
});
