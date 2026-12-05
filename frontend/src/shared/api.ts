export type User = { id: string; email: string; display_name: string | null };
export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public fields: string[] = [],
  ) {
    super(message);
  }
}
export async function api(
  path: string,
  body?: { email: string; password: string } | null,
): Promise<{ user: User } | null> {
  const response = await fetch(`/api/v1/auth/${path}`, {
    method: body === undefined ? "GET" : "POST",
    credentials: "same-origin",
    cache: "no-store",
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (response.status === 204) return null;
  const data = await response.json();
  if (!response.ok)
    throw new ApiError(
      response.status,
      data.error?.code || "internal_error",
      data.error?.message || "Не удалось выполнить запрос",
      (data.error?.fields || []).map((field: { field: string }) => field.field),
    );
  return data;
}
