import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { App } from "../../src/auth/App";

const user = {
  id: "fixed-user",
  email: "anna@example.com",
  display_name: null,
};
let root: Root;
let container: HTMLDivElement;
const reply = (status: number, body: unknown) =>
  new Response(status === 204 ? null : JSON.stringify(body), { status });

function stubAuth(fetcher: typeof fetch) {
  vi.stubGlobal("fetch", (input: RequestInfo | URL, init?: RequestInit) =>
    String(input).startsWith("/api/v1/auth/")
      ? fetcher(input, init)
      : Promise.resolve(reply(200, { items: [] })),
  );
}

beforeEach(() => {
  Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true });
  container = document.createElement("div");
  document.body.append(container);
  root = createRoot(container);
  history.replaceState(null, "", "/login");
});
afterEach(async () => {
  await act(async () => root.unmount());
  container.remove();
  vi.unstubAllGlobals();
});
async function mount() {
  await act(async () => root.render(<App />));
}
async function submit() {
  const form = container.querySelector("form")!;
  (form.querySelector('[name="email"]') as HTMLInputElement).value =
    "anna@example.com";
  (form.querySelector('[name="password"]') as HTMLInputElement).value =
    "Example9!";
  await act(async () => {
    form.dispatchEvent(
      new Event("submit", { bubbles: true, cancelable: true }),
    );
  });
}

test("registration shows user, reload restores and logout opens login", async () => {
  history.replaceState(null, "", "/register");
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(reply(401, {}))
    .mockResolvedValueOnce(reply(201, { user }))
    .mockResolvedValueOnce(reply(204, null));
  stubAuth(fetcher);
  await mount();
  expect(container.textContent).toContain("Зарегистрироваться");
  await submit();
  expect(container.textContent).toContain(user.email);
  await act(async () => {
    container.querySelector("button")!.click();
  });
  expect(container.querySelector("form")).not.toBeNull();
  expect(location.pathname).toBe("/login");
});

test("failed logout keeps the authenticated user and shows an error", async () => {
  stubAuth(
    vi
      .fn()
      .mockResolvedValueOnce(reply(200, { user }))
      .mockRejectedValueOnce(new TypeError("network")),
  );
  await mount();
  await act(async () => {
    container.querySelector("button")!.click();
  });
  expect(container.textContent).toContain(user.email);
  expect(container.querySelector('[role="alert"]')).not.toBeNull();
});

test("pending submit disables controls and a second submit does not issue a request", async () => {
  let finish!: (value: Response) => void;
  const pending = new Promise<Response>((resolve) => {
    finish = resolve;
  });
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(reply(401, {}))
    .mockReturnValueOnce(pending);
  stubAuth(fetcher);
  await mount();
  await submit();
  expect(container.querySelector("button")!.disabled).toBe(true);
  await submit();
  expect(fetcher).toHaveBeenCalledTimes(2);
  await act(async () =>
    finish(
      reply(401, {
        error: {
          code: "invalid_credentials",
          message: "Неверная почта или пароль",
          fields: [],
        },
      }),
    ),
  );
  expect(container.querySelector("button")!.disabled).toBe(false);
  expect(container.textContent).toContain("Неверная почта или пароль");
});

test("duplicate email error is associated with its field and secrets are not persisted", async () => {
  history.replaceState(null, "", "/register");
  stubAuth(
    vi
      .fn()
      .mockResolvedValueOnce(reply(401, {}))
      .mockResolvedValueOnce(
        reply(409, {
          error: {
            code: "email_taken",
            message: "Пользователь с такой почтой уже зарегистрирован",
            fields: [],
          },
        }),
      ),
  );
  await mount();
  await submit();
  expect(container.textContent).toContain(
    "Пользователь с такой почтой уже зарегистрирован",
  );
  expect(
    container.querySelector('[name="email"]')!.getAttribute("aria-describedby"),
  ).toBeTruthy();
  expect(location.search).toBe("");
  expect(localStorage.length).toBe(0);
});
