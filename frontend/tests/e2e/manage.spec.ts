import { expect, test } from "@playwright/test";
test("FR-005/006/012/013: edit own trip/event, confirm deletions, participant loses access", async ({
  page,
  browser,
}) => {
  const other = await browser.newContext({ baseURL: "http://localhost:8000" });
  try {
    const suffix = `${test.info().project.name}-${Date.now()}`;
    await page.goto("/register");
    await page
      .getByLabel("Электронная почта")
      .fill(`anna-manage-${suffix}@example.com`);
    await page.getByLabel("Пароль").fill("Example9!");
    await page.getByRole("button", { name: "Зарегистрироваться" }).click();
    await expect(
      page.getByRole("heading", { name: "Мои поездки" }),
    ).toBeVisible();
    const headers = { Origin: "http://localhost:8000" };
    const trip = (
      await (
        await page.request.post("/api/v1/trips", {
          headers,
          data: {
            title: "Казань",
            start_date: "2027-06-01",
            end_date: "2027-06-05",
            destination: "Казань",
          },
        })
      ).json()
    ).trip;
    const base = `/api/v1/trips/${trip.id}`;
    const event = (
      await (
        await page.request.post(base + "/events", {
          headers,
          data: {
            title: "Прогулка по улице Баумана",
            event_date: "2027-06-01",
            event_time: "10:00",
            description: "Главная пешеходная улица Казани",
          },
        })
      ).json()
    ).event;
    const url = (
      await (await page.request.post(base + "/invitations", { headers })).json()
    ).url;
    await other.request.post("/api/v1/auth/register", {
      headers,
      data: {
        email: `boris-manage-${suffix}@example.com`,
        password: "Example9!",
      },
    });
    await other.request.post(
      `/api/v1/invitations/${url.split("/").pop()}/join`,
      { headers },
    );
    const second = await other.newPage();
    await second.goto(`/trips/${trip.id}`);
    await expect(
      second.getByRole("heading", { name: "Казань", exact: true }),
    ).toBeVisible();
    await expect(
      second.getByRole("button", { name: "Редактировать", exact: true }),
    ).toHaveCount(0);
    await expect(
      second.getByRole("button", { name: "Изменить", exact: true }),
    ).toHaveCount(0);
    expect(
      (
        await other.request.patch(base + `/events/${event.id}`, {
          headers,
          data: { title: "Казань" },
        })
      ).status(),
    ).toBe(403);
    await page.goto(`/trips/${trip.id}`);
    await page
      .getByRole("button", { name: "Редактировать", exact: true })
      .click();
    await page.getByLabel("Дата окончания").fill("2027-06-01");
    await page.getByRole("button", { name: "Сохранить", exact: true }).click();
    await expect(
      page.getByRole("heading", { name: "Казань", exact: true }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Изменить", exact: true }).click();
    await page.getByLabel("Время", { exact: true }).fill("14:00");
    await page.getByRole("button", { name: "Сохранить", exact: true }).click();
    await expect(page.locator("article")).toContainText("14:00");
    await page
      .locator("article")
      .getByRole("button", { name: "Удалить", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "Удалить мероприятие?" }),
    ).toBeVisible();
    await page
      .getByRole("dialog")
      .getByRole("button", { name: "Удалить", exact: true })
      .click();
    await expect(page.locator("article")).toHaveCount(0);
    await second.reload();
    await expect(
      second.getByText("В маршруте пока пусто — добавьте первое мероприятие"),
    ).toBeVisible();
    await page.getByRole("button", { name: "Удалить", exact: true }).click();
    await expect(
      page.getByRole("heading", { name: "Удалить поездку?" }),
    ).toBeVisible();
    await page
      .getByRole("dialog")
      .getByRole("button", { name: "Удалить", exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name: "Мои поездки" }),
    ).toBeVisible();
    await expect(
      page.getByText("Поездок пока нет — создайте первую"),
    ).toBeVisible();
    await second.reload();
    await expect(second.getByText("Нет доступа к этой поездке")).toBeVisible();
    expect((await other.request.get(base)).status()).toBe(404);
  } finally {
    await other.close().catch(() => {});
  }
});
