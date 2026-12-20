import { expect, test } from "@playwright/test";

const headers = { Origin: "http://localhost:8000" };

test("trip search filters by title or destination, restores the list and opens a result", async ({
  page,
}) => {
  const suffix = `${test.info().project.name}-${Date.now()}`;
  expect(
    (
      await page.request.post("/api/v1/auth/register", {
        headers,
        data: {
          email: `trip-search-${suffix}@example.com`,
          password: "Example9!",
        },
      })
    ).status(),
  ).toBe(201);
  for (const [title, destination] of [
    ["Летние каникулы", "Казань"],
    ["Выходные", "Пермь"],
  ]) {
    expect(
      (
        await page.request.post("/api/v1/trips", {
          headers,
          data: {
            title,
            destination,
            start_date: "2027-06-01",
            end_date: "2027-06-05",
          },
        })
      ).status(),
    ).toBe(201);
  }

  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");
  const cards = page.locator(".trip-link");
  await expect(cards).toHaveCount(2);
  const initial = await cards.allTextContents();
  const search = page.getByRole("searchbox", { name: "Поиск поездок" });
  await expect(search).toBeVisible();

  const requests: string[] = [];
  page.on("request", (request) => {
    if (new URL(request.url()).pathname.startsWith("/api/v1/")) {
      requests.push(request.url());
    }
  });

  await search.fill("КАНИКУЛ");
  await expect(cards).toHaveCount(1);
  await expect(cards.first()).toContainText("Летние каникулы");

  await search.fill("пЕРМ");
  await expect(cards).toHaveCount(1);
  await expect(cards.first()).toContainText("Выходные");

  await search.fill("несуществующая поездка");
  await expect(cards).toHaveCount(0);
  await expect(
    page.getByText("Поездки не найдены", { exact: true }),
  ).toBeVisible();

  await search.fill("");
  await expect(cards).toHaveCount(2);
  expect(await cards.allTextContents()).toEqual(initial);
  expect(requests).toEqual([]);

  const box = await search.boundingBox();
  expect(box?.height).toBeGreaterThanOrEqual(44);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);

  await search.fill("Казань");
  await page.getByRole("button", { name: /Летние каникулы/ }).click();
  await expect(
    page.getByRole("heading", { name: "Летние каникулы", exact: true }),
  ).toBeVisible();
});

test("trip search preserves the empty state and the load error recovery", async ({
  page,
}) => {
  const suffix = `${test.info().project.name}-${Date.now()}`;
  expect(
    (
      await page.request.post("/api/v1/auth/register", {
        headers,
        data: {
          email: `empty-search-${suffix}@example.com`,
          password: "Example9!",
        },
      })
    ).status(),
  ).toBe(201);
  await page.route("**/api/v1/trips", (route) =>
    route.fulfill({
      status: 500,
      json: { error: { message: "Не удалось загрузить поездки" } },
    }),
  );
  await page.goto("/");
  await expect(page.getByRole("alert")).toContainText(
    "Не удалось загрузить поездки",
  );
  await page.unroute("**/api/v1/trips");
  await page.getByRole("button", { name: "Попробовать снова" }).click();
  await expect(
    page.getByText("Поездок пока нет — создайте первую"),
  ).toBeVisible();
  await expect(page.locator(".trip-link")).toHaveCount(0);
});
