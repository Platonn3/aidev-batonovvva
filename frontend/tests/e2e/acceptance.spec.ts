import { expect, test } from "@playwright/test";

test("FR-005/012: all edited fields survive reload for organizer and participant", async ({
  page,
  browser,
}) => {
  const other = await browser.newContext({ baseURL: "http://localhost:8000" });
  try {
    const suffix = `${test.info().project.name}-${Date.now()}`;
    const headers = { Origin: "http://localhost:8000" };
    expect(
      (
        await page.request.post("/api/v1/auth/register", {
          headers,
          data: {
            email: `anna-fields-${suffix}@example.com`,
            password: "Example9!",
          },
        })
      ).status(),
    ).toBe(201);
    const trip = (
      await (
        await page.request.post("/api/v1/trips", {
          headers,
          data: {
            title: "Казань",
            destination: "Казань",
            start_date: "2027-06-01",
            end_date: "2027-06-05",
          },
        })
      ).json()
    ).trip;
    const base = `/api/v1/trips/${trip.id}`;
    expect(
      (
        await page.request.post(base + "/events", {
          headers,
          data: {
            title: "Прогулка по улице Баумана",
            event_date: "2027-06-01",
            event_time: "10:00",
            description: "Главная пешеходная улица Казани",
            location: "ул. Баумана",
          },
        })
      ).status(),
    ).toBe(201);
    const invite = (
      await (await page.request.post(base + "/invitations", { headers })).json()
    ).url
      .split("/")
      .pop();
    expect(
      (
        await other.request.post("/api/v1/auth/register", {
          headers,
          data: {
            email: `boris-fields-${suffix}@example.com`,
            password: "Example9!",
          },
        })
      ).status(),
    ).toBe(201);
    expect(
      (
        await other.request.post(`/api/v1/invitations/${invite}/join`, {
          headers,
        })
      ).status(),
    ).toBe(200);
    const second = await other.newPage();
    await second.goto(`/trips/${trip.id}`);
    await expect(
      second.getByRole("heading", { name: "Казань", exact: true }),
    ).toBeVisible();
    await page.goto(`/trips/${trip.id}`);
    await page
      .getByRole("button", { name: "Редактировать", exact: true })
      .click();
    const title = "Казань, 01.06–05.06";
    await page.getByLabel("Название", { exact: true }).fill(title);
    await page.getByLabel("Место назначения").fill("Казанский Кремль");
    await page.getByLabel("Дата начала").fill("2027-06-02");
    await page.getByLabel("Дата окончания").fill("2027-06-06");
    await page.getByRole("button", { name: "Сохранить", exact: true }).click();
    await expect(
      page.getByRole("heading", { name: title, exact: true }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Изменить", exact: true }).click();
    await page
      .getByLabel("Название", { exact: true })
      .fill("Музей естественной истории Татарстана");
    await page.getByLabel("Дата", { exact: true }).fill("2027-06-02");
    await page.getByLabel("Время", { exact: true }).fill("14:00");
    await page.getByLabel("Описание").fill("Зал сибирского мамонта");
    await page.getByLabel("Локация (необязательно)").fill("Казанский Кремль");
    await page.getByRole("button", { name: "Сохранить", exact: true }).click();
    await expect(page.locator("article")).toContainText(
      "Зал сибирского мамонта",
    );
    for (const reader of [page, second]) {
      await reader.reload();
      await expect(
        reader.getByRole("heading", { name: title, exact: true }),
      ).toBeVisible();
      await expect(reader.locator("article")).toContainText(
        "Музей естественной истории Татарстана",
      );
      await expect(reader.locator("article")).toContainText(
        "Зал сибирского мамонта",
      );
      await expect(reader.locator("article")).toContainText("Казанский Кремль");
      await expect(reader.locator("article")).toContainText("14:00");
      const detail = await (await reader.request.get(base)).json();
      expect(detail.trip).toMatchObject({
        title,
        destination: "Казанский Кремль",
        start_date: "2027-06-02",
        end_date: "2027-06-06",
      });
      expect(detail.events[0]).toMatchObject({
        title: "Музей естественной истории Татарстана",
        description: "Зал сибирского мамонта",
        location: "Казанский Кремль",
        event_date: "2027-06-02",
        event_time: "14:00",
      });
    }
  } finally {
    await other.close();
  }
});
