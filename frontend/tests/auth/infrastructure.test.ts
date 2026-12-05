import { expect, test } from "vitest";
test("DOM supports associated form controls", () => {
  document.body.innerHTML =
    '<label for="email">Электронная почта</label><input id="email" />';
  expect(document.querySelector("label")?.htmlFor).toBe("email");
});
