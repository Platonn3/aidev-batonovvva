import { expect, test, type Page } from "@playwright/test";
const walk = "Прогулка по улице Баумана",
  museum = "Музей естественной истории Татарстана";
async function prepare(page: Page) {
  await page.goto("/register");
  await page
    .getByLabel("Электронная почта")
    .fill(`review-${test.info().project.name}-${Date.now()}@example.com`);
  await page.getByLabel("Пароль").fill("Example9!");
  await page.getByRole("button", { name: "Зарегистрироваться" }).click();
  await expect(
    page.getByRole("heading", { name: "Мои поездки" }),
  ).toBeVisible();
  const r = await page.request.post("/api/v1/trips", {
    headers: { Origin: "http://localhost:8000" },
    data: {
      title: "Казань",
      start_date: "2027-06-01",
      end_date: "2027-06-05",
      destination: "Казань",
    },
  });
  const trip = (await r.json()).trip;
  await page.goto(`/trips/${trip.id}`);
  await expect(
    page.getByRole("heading", { name: "Казань", exact: true }),
  ).toBeVisible();
  return trip;
}
test("review: malformed invitation is an error state, never a render crash", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/join/%");
  await expect(
    page.getByRole("heading", { name: "Приглашение в поездку" }),
  ).toBeVisible();
  await expect(page.getByRole("alert")).toBeVisible();
  expect(errors).toEqual([]);
});
test("review: invitation dialog has an accessible name; failed request ends loading and can retry", async ({
  page,
}) => {
  await prepare(page);
  await page.route("**/api/v1/trips/*/invitations", (r) => r.abort("failed"));
  await page.getByRole("button", { name: "Пригласить", exact: true }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toHaveAccessibleName("Пригласить в поездку");
  await expect(dialog.getByRole("alert")).toBeVisible();
  await expect(dialog.getByText("Загрузка", { exact: true })).toHaveCount(0);
  await page.unroute("**/api/v1/trips/*/invitations");
  await dialog.getByRole("button", { name: "Попробовать снова" }).click();
  await expect(dialog.getByLabel("Ссылка-приглашение")).toBeVisible();
});
test("review: event form is a named modal over the trip; network error preserves input", async ({
  page,
}) => {
  await prepare(page);
  await page.getByRole("button", { name: "Добавить мероприятие" }).click();
  const dialog = page.getByRole("dialog", { name: "Новое мероприятие" });
  await expect(dialog).toBeVisible();
  await expect(
    page.getByRole("heading", {
      name: "Казань",
      exact: true,
      includeHidden: true,
    }),
  ).toBeAttached();
  await dialog.getByLabel("Название", { exact: true }).fill(walk);
  await page.route("**/api/v1/trips/*/events", (r) => r.abort("failed"));
  await dialog.getByRole("button", { name: "Добавить", exact: true }).click();
  await expect(dialog.getByRole("alert")).toBeVisible();
  await expect(dialog.getByLabel("Название", { exact: true })).toHaveValue(
    walk,
  );
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Добавить мероприятие" }),
  ).toBeFocused();
});
test("review: UI orders date, time and numeric ID for multiple route entries", async ({
  page,
}) => {
  const trip = await prepare(page);
  const base = `/api/v1/trips/${trip.id}/events`;
  const headers = { Origin: "http://localhost:8000" };
  for (let i = 1; i <= 12; i++) {
    const r = await page.request.post(base, {
      headers,
      data: {
        title: i === 2 || i === 12 ? museum : walk,
        event_date: i > 10 ? "2027-05-01" : "2027-06-01",
        event_time: i === 11 ? "14:00" : "10:00",
        description: "Главная пешеходная улица Казани",
      },
    });
    expect(r.status()).toBe(201);
  }
  await page.reload();
  await expect(page.locator("article")).toHaveCount(12);
  expect(await page.locator("article h3").allTextContents()).toEqual([
    museum,
    walk,
    walk,
    museum,
    ...Array(8).fill(walk),
  ]);
});

test("review: failed invitation request leaves loading and retries", async ({
  page,
}) => {
  await prepare(page);
  await page.route("**/api/v1/trips/*/invitations", (r) => r.abort("failed"));
  await page.getByRole("button", { name: "Пригласить", exact: true }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByRole("alert")).toBeVisible();
  await expect(dialog.getByText("Загрузка", { exact: true })).toHaveCount(0);
  await page.unroute("**/api/v1/trips/*/invitations");
  await dialog.getByRole("button", { name: "Попробовать снова" }).click();
  await expect(dialog.getByLabel("Ссылка-приглашение")).toBeVisible();
});
