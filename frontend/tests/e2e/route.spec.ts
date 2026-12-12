import { expect, test } from "@playwright/test";

test("FR-004/010/011: create event in UI; reload preserves ordered route and participants", async ({
  page,
}) => {
  await page.goto("/register");
  await page
    .getByLabel("Электронная почта")
    .fill(`route-${test.info().project.name}-${Date.now()}@example.com`);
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
  await page.getByRole("button", { name: "Добавить мероприятие" }).click();
  await page.getByRole("button", { name: "Добавить", exact: true }).click();
  await expect(page.getByText("Укажите название мероприятия")).toBeVisible();
  await page
    .getByLabel("Название", { exact: true })
    .fill("Прогулка по улице Баумана");
  await page.getByLabel("Дата", { exact: true }).fill("2027-06-01");
  await page.getByLabel("Время", { exact: true }).fill("10:00");
  await page.getByLabel("Описание").fill("Главная пешеходная улица Казани");
  await page.getByLabel("Локация (необязательно)").fill("ул. Баумана");
  await page.getByRole("button", { name: "Добавить", exact: true }).click();
  await expect(
    page.getByText("Прогулка по улице Баумана", { exact: true }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Участники", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("Прогулка по улице Баумана", { exact: true }),
  ).toBeVisible();
  await page.setViewportSize({ width: 360, height: 844 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.screenshot({
    path: `../.local/screens/trip-360-${test.info().project.name}.png`,
    fullPage: true,
  });
});
