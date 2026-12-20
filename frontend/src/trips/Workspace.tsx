import { useEffect, useState } from "react";
import { request, RequestError } from "../shared/request";
import type { User } from "../shared/api";
import { TripDetail } from "./TripDetail";
import { TripForm } from "./TripForm";
import { filterTrips } from "./filterTrips";
import "./styles.css";
export type Trip = {
  id: string;
  title: string;
  start_date: string;
  end_date: string;
  destination: string;
  organizer_id: string;
};
function currentTrip() {
  return location.pathname.match(/^\/trips\/([^/]+)$/)?.[1] || null;
}
export function Workspace({ user }: { user: User }) {
  const [items, setItems] = useState<Trip[]>([]);
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<string | null>(currentTrip);
  const [creating, setCreating] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<RequestError | null>(null);
  const [version, setVersion] = useState(0);
  useEffect(() => {
    let active = true;
    request<{ items: Trip[] }>("/trips")
      .then((d) => {
        if (active) {
          setItems(d.items);
          setError(null);
        }
      })
      .catch((e) => {
        if (active)
          setError(
            e instanceof RequestError
              ? e
              : new RequestError(0, "Не удалось загрузить поездки"),
          );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [version]);
  useEffect(() => {
    const pop = () => {
      setSelected(currentTrip());
      setCreating(false);
      setVersion((v) => v + 1);
    };
    window.addEventListener("popstate", pop);
    return () => window.removeEventListener("popstate", pop);
  }, []);
  function open(id: string) {
    setSelected(id);
    setCreating(false);
    history.pushState(null, "", `/trips/${id}`);
  }
  function back() {
    setSelected(null);
    setCreating(false);
    setLoading(true);
    setVersion((v) => v + 1);
    history.pushState(null, "", "/");
  }
  if (creating)
    return (
      <TripForm
        onSaved={(t) => {
          setItems((old) => [...old, t]);
          open(t.id);
        }}
        onCancel={() => setCreating(false)}
      />
    );
  if (selected)
    return (
      <TripDetail key={selected} user={user} tripId={selected} onBack={back} />
    );
  const visibleItems = filterTrips(items, query);
  return (
    <section>
      <div className="toolbar">
        <h1>Мои поездки</h1>
        <button disabled={loading} onClick={() => setCreating(true)}>
          Создать поездку
        </button>
      </div>
      {!loading && !error && items.length > 0 && (
        <div>
          <label htmlFor="trip-search">Поиск поездок</label>
          <input
            id="trip-search"
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </div>
      )}
      {loading ? (
        <p role="status">Загрузка</p>
      ) : error ? (
        <>
          <p role="alert" className="error">
            Не удалось загрузить поездки
          </p>
          <button
            onClick={() => {
              setLoading(true);
              setVersion((v) => v + 1);
            }}
          >
            Попробовать снова
          </button>
        </>
      ) : !items.length ? (
        <p>Поездок пока нет — создайте первую</p>
      ) : visibleItems.length ? (
        visibleItems.map((t) => (
          <button
            className="trip-card trip-link"
            key={t.id}
            onClick={() => open(t.id)}
          >
            <strong>{t.title}</strong>
            <span>
              {t.start_date} — {t.end_date}
            </span>
            <span>{t.destination}</span>
            <span>
              {t.organizer_id === user.id ? "Организатор" : "Участник"}
            </span>
          </button>
        ))
      ) : (
        <p role="status">Поездки не найдены</p>
      )}
    </section>
  );
}
