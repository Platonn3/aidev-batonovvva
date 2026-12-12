import { expect, test } from "@playwright/test";
for (const mode of ["register", "login"] as const) {
  test(`FR-007/008: invitation survives ${mode}; repeat does not duplicate membership`, async ({
    browser,
  }) => {
    const organizer = await browser.newContext({
      baseURL: "http://localhost:8000",
    });
    const participant = await browser.newContext({
      baseURL: "http://localhost:8000",
    });
    try {
      const first = await organizer.newPage();
      const second = await participant.newPage();
      const suffix = `${mode}-${test.info().project.name}-${Date.now()}`;
      await first.goto("/register");
      await first
        .getByLabel("Электронная почта")
        .fill(`anna-${suffix}@example.com`);
      await first.getByLabel("Пароль").fill("Example9!");
      await first.getByRole("button", { name: "Зарегистрироваться" }).click();
      await expect(
        first.getByRole("heading", { name: "Мои поездки" }),
      ).toBeVisible();
      const response = await first.request.post("/api/v1/trips", {
        headers: { Origin: "http://localhost:8000" },
        data: {
          title: "Казань",
          start_date: "2027-06-01",
          end_date: "2027-06-05",
          destination: "Казань",
        },
      });
      const trip = (await response.json()).trip;
      await first.goto(`/trips/${trip.id}`);
      await first
        .getByRole("button", { name: "Пригласить", exact: true })
        .click();
      const url = await first.getByLabel("Ссылка-приглашение").inputValue();
      expect(url).toContain("/join/");
      if (mode === "login") {
        await second.goto("/register");
        await second
          .getByLabel("Электронная почта")
          .fill(`boris-${suffix}@example.com`);
        await second.getByLabel("Пароль").fill("Example9!");
        await second
          .getByRole("button", { name: "Зарегистрироваться" })
          .click();
        await second
          .getByRole("button", { name: "Выйти", exact: true })
          .click();
      }
      await second.goto(url);
      await expect(
        second.getByRole("heading", { name: "Приглашение в поездку" }),
      ).toBeVisible();
      await expect(
        second.getByRole("heading", { name: "Казань", exact: true }),
      ).toHaveCount(0);
      await second.getByRole("button", { name: "Войти", exact: true }).click();
      if (mode === "register")
        await second
          .getByRole("link", { name: "Нет аккаунта? Зарегистрироваться" })
          .click();
      await second
        .getByLabel("Электронная почта")
        .fill(`boris-${suffix}@example.com`);
      await second.getByLabel("Пароль").fill("Example9!");
      await second
        .getByRole("button", {
          name: mode === "register" ? "Зарегистрироваться" : "Войти",
          exact: true,
        })
        .click();
      await expect(
        second.getByRole("heading", { name: "Казань", exact: true }),
      ).toBeVisible();
      const before = await second.request.get(
        `/api/v1/trips/${trip.id}/members`,
      );
      expect((await before.json()).items).toHaveLength(2);
      await second.goto(url);
      await expect(
        second.getByRole("heading", { name: "Казань", exact: true }),
      ).toBeVisible();
      expect(
        (
          await (
            await second.request.get(`/api/v1/trips/${trip.id}/members`)
          ).json()
        ).items,
      ).toHaveLength(2);
      await first.reload();
      await expect(
        first.getByText(`boris-${suffix}@example.com`, { exact: true }),
      ).toBeVisible();
    } finally {
      await organizer.close().catch(() => {});
      await participant.close().catch(() => {});
    }
  });
}
