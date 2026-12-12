import { expect, test } from "@playwright/test";

test("FR-003: create a trip; invalid dates keep form values and show field error", async ({
  page,
}) => {
  await page.goto("/register");
  await page
    .getByLabel("Электронная почта")
    .fill(`trip-${test.info().project.name}-${Date.now()}@example.com`);
  await page.getByLabel("Пароль").fill("Example9!");
  await page.getByRole("button", { name: "Зарегистрироваться" }).click();
  await page.getByRole("button", { name: "Создать поездку" }).click();
  await page.getByLabel("Название", { exact: true }).fill("Казань");
  await page.getByLabel("Дата начала").fill("2027-06-01");
  await page.getByLabel("Дата окончания").fill("2027-05-01");
  await page.getByLabel("Место назначения").fill("Казань");
  await page.getByRole("button", { name: "Создать поездку" }).click();
  await expect(
    page.getByText("Дата окончания должна быть позже даты начала"),
  ).toBeVisible();
  await expect(page.getByLabel("Название", { exact: true })).toHaveValue(
    "Казань",
  );
  await page.getByLabel("Дата окончания").fill("2027-06-05");
  await page.getByRole("button", { name: "Создать поездку" }).click();
  await expect(
    page.getByRole("heading", { name: "Казань", exact: true }),
  ).toBeVisible();
});
