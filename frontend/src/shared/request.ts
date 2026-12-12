export class RequestError extends Error {
  constructor(
    public status: number,
    message: string,
    public fields: Record<string, string> = {},
  ) {
    super(message);
  }
}
export async function request<T>(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<T> {
  const response = await fetch(`/api/v1${path}`, {
    method,
    credentials: "same-origin",
    cache: "no-store",
    headers:
      body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 204) return undefined as T;
  const data = await response.json();
  if (!response.ok)
    throw new RequestError(
      response.status,
      data.error?.message || "Не удалось выполнить запрос",
      Object.fromEntries(
        (data.error?.fields || []).map(
          (v: { field: string; message: string }) => [v.field, v.message],
        ),
      ),
    );
  return data as T;
}
