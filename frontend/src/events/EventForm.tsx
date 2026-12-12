import { useRef, useState, type FormEvent } from "react";
import { request, RequestError } from "../shared/request";
export type RouteEvent = {
  id: string;
  trip_id: string;
  owner_id: string;
  title: string;
  event_date: string;
  event_time: string;
  description: string;
  location: string | null;
};
const blank = {
  title: "",
  event_date: "",
  event_time: "",
  description: "",
  location: "",
};
export function EventForm({
  tripId,
  onSaved,
  onCancel,
}: {
  tripId: string;
  onSaved: () => void;
  onCancel: () => void;
}) {
  const [values, setValues] = useState(blank);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<RequestError | null>(null);
  const pending = useRef(false);
  async function submit(e: FormEvent) {
    e.preventDefault();
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    setError(null);
    try {
      await request(`/trips/${tripId}/events`, "POST", values);
      onSaved();
    } catch (e) {
      setError(
        e instanceof RequestError
          ? e
          : new RequestError(0, "Не удалось выполнить запрос"),
      );
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }
  const labels: Record<keyof typeof blank, string> = {
    title: "Название",
    event_date: "Дата",
    event_time: "Время",
    description: "Описание",
    location: "Локация (необязательно)",
  };
  return (
    <section className="trip-card">
      <h1>Новое мероприятие</h1>
      <form onSubmit={submit} noValidate>
        {Object.entries(labels).map(([key, label]) => (
          <div key={key}>
            <label htmlFor={`event-${key}`}>{label}</label>
            <input
              id={`event-${key}`}
              type={
                key === "event_date"
                  ? "date"
                  : key === "event_time"
                    ? "time"
                    : "text"
              }
              value={values[key as keyof typeof blank]}
              disabled={busy}
              aria-invalid={Boolean(error?.fields[key])}
              aria-describedby={
                error?.fields[key] ? `event-${key}-error` : undefined
              }
              onChange={(e) => setValues({ ...values, [key]: e.target.value })}
            />
            {error?.fields[key] && (
              <p className="field-error" role="alert" id={`event-${key}-error`}>
                {error.fields[key]}
              </p>
            )}
          </div>
        ))}
        {error && !Object.keys(error.fields).length && (
          <p className="error" role="alert">
            {error.message}
          </p>
        )}
        <button disabled={busy}>Добавить</button>
        <button
          type="button"
          className="secondary"
          disabled={busy}
          onClick={onCancel}
        >
          Отмена
        </button>
      </form>
    </section>
  );
}
