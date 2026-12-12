import { useEffect, useState, useRef, type FormEvent } from "react";
import { request, RequestError } from "../shared/request";
import type { User } from "../shared/api";
import "./styles.css";
export type Trip = {
  id: string;
  title: string;
  start_date: string;
  end_date: string;
  destination: string;
  organizer_id: string;
};
const blank = { title: "", start_date: "", end_date: "", destination: "" };
export function Workspace({ user }: { user: User }) {
  const [items, setItems] = useState<Trip[]>([]);
  const [selected, setSelected] = useState<Trip | null>(null);
  const [editing, setEditing] = useState(false);
  const [values, setValues] = useState(blank);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<RequestError | null>(null);
  const [busy, setBusy] = useState(false);
  const pending = useRef(false);
  function fail(reason: unknown) {
    setError(
      reason instanceof RequestError
        ? reason
        : new RequestError(0, "Не удалось выполнить запрос"),
    );
  }
  useEffect(() => {
    let active = true;
    request<{ items: Trip[] }>("/trips")
      .then((data) => {
        if (active) {
          setItems(data.items);
          const id = location.pathname.split("/")[2];
          setSelected(data.items.find((t) => t.id === id) || null);
        }
      })
      .catch((e) => {
        if (active) fail(e);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);
  async function create(event: FormEvent) {
    event.preventDefault();
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    setError(null);
    try {
      const data = await request<{ trip: Trip }>("/trips", "POST", values);
      setItems((old) => [...old, data.trip]);
      setSelected(data.trip);
      setEditing(false);
      history.pushState(null, "", `/trips/${data.trip.id}`);
    } catch (e) {
      fail(e);
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }
  const labels: Record<keyof typeof blank, string> = {
    title: "Название",
    start_date: "Дата начала",
    end_date: "Дата окончания",
    destination: "Место назначения",
  };
  if (editing)
    return (
      <section className="trip-card">
        <h1>Новая поездка</h1>
        <form onSubmit={create} noValidate>
          {Object.entries(labels).map(([key, label]) => (
            <div key={key}>
              <label htmlFor={key}>{label}</label>
              <input
                id={key}
                type={key.endsWith("date") ? "date" : "text"}
                value={values[key as keyof typeof blank]}
                disabled={busy}
                onChange={(e) =>
                  setValues({ ...values, [key]: e.target.value })
                }
                aria-invalid={Boolean(error?.fields[key])}
                aria-describedby={
                  error?.fields[key] ? `${key}-error` : undefined
                }
              />
              {error?.fields[key] && (
                <p className="field-error" id={`${key}-error`} role="alert">
                  {error.fields[key]}
                </p>
              )}
            </div>
          ))}
          {error && !Object.keys(error.fields).length && (
            <p role="alert" className="error">
              {error.message}
            </p>
          )}
          <button disabled={busy}>Создать поездку</button>
          <button
            type="button"
            className="secondary"
            onClick={() => {
              setEditing(false);
              setError(null);
            }}
            disabled={busy}
          >
            Отмена
          </button>
        </form>
      </section>
    );
  if (selected)
    return (
      <section className="trip-card">
        <h1>{selected.title}</h1>
        <p>
          {selected.start_date} — {selected.end_date}
        </p>
        <p>{selected.destination}</p>
        <p>Организатор</p>
        <button
          className="secondary"
          onClick={() => {
            setSelected(null);
            history.pushState(null, "", "/");
          }}
        >
          К списку поездок
        </button>
      </section>
    );
  return (
    <section>
      <div className="toolbar">
        <h1>Мои поездки</h1>
        <button
          disabled={loading}
          onClick={() => {
            setValues(blank);
            setError(null);
            setEditing(true);
          }}
        >
          Создать поездку
        </button>
      </div>
      {loading ? (
        <p role="status">Загрузка</p>
      ) : error ? (
        <p role="alert" className="error">
          Не удалось загрузить поездки
        </p>
      ) : items.length ? (
        items.map((t) => (
          <button
            className="trip-card trip-link"
            key={t.id}
            onClick={() => {
              setSelected(t);
              history.pushState(null, "", `/trips/${t.id}`);
            }}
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
        <p>Поездок пока нет — создайте первую</p>
      )}
    </section>
  );
}
