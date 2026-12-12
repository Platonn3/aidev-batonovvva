import { useEffect, useState } from "react";
import type { User } from "../shared/api";
import { request, RequestError } from "../shared/request";
export function JoinPage({
  token,
  user,
}: {
  token: string;
  user: User | null;
}) {
  const [error, setError] = useState<string | null>(null);
  const [ready, setReady] = useState(false);
  const [version, setVersion] = useState(0);
  useEffect(() => {
    let active = true;
    async function join() {
      try {
        await request(`/invitations/${encodeURIComponent(token)}`);
        if (!active) return;
        if (user) {
          const d = await request<{ trip_id: string }>(
            `/invitations/${encodeURIComponent(token)}/join`,
            "POST",
          );
          if (active) location.replace(`/trips/${d.trip_id}`);
        } else setReady(true);
      } catch (e) {
        if (active)
          setError(
            e instanceof RequestError
              ? e.message
              : "Не удалось выполнить запрос",
          );
      }
    }
    void join();
    return () => {
      active = false;
    };
  }, [token, user, version]);
  return (
    <section className="card">
      <h1>Приглашение в поездку</h1>
      {error ? (
        <>
          <p role="alert" className="error">
            {error}
          </p>
          <button
            onClick={() => {
              setError(null);
              setVersion((v) => v + 1);
            }}
          >
            Попробовать снова
          </button>
        </>
      ) : ready ? (
        <>
          <p>Войдите или зарегистрируйтесь, чтобы присоединиться</p>
          <button
            onClick={() =>
              location.assign(`/login?join=${encodeURIComponent(token)}`)
            }
          >
            Войти
          </button>
        </>
      ) : (
        <p role="status">Загрузка</p>
      )}
    </section>
  );
}
