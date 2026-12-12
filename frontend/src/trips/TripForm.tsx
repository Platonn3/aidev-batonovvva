import { useRef, useState, type FormEvent } from "react";
import { request, RequestError } from "../shared/request";
import type { Trip } from "./Workspace";
const blank = { title: "", start_date: "", end_date: "", destination: "" };
export function TripForm({
  initial,
  onSaved,
  onCancel,
}: {
  initial?: Trip;
  onSaved: (trip: Trip) => void;
  onCancel: () => void;
}) {
  const [values, setValues] = useState(
    initial
      ? {
          title: initial.title,
          start_date: initial.start_date,
          end_date: initial.end_date,
          destination: initial.destination,
        }
      : blank,
  );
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
      const d = await request<{ trip: Trip }>(
        initial ? `/trips/${initial.id}` : "/trips",
        initial ? "PATCH" : "POST",
        values,
      );
      onSaved(d.trip);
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
    start_date: "Дата начала",
    end_date: "Дата окончания",
    destination: "Место назначения",
  };
  return (
    <section className="trip-card">
      <h1>{initial ? "Редактировать поездку" : "Новая поездка"}</h1>
      <form onSubmit={submit} noValidate>
        {Object.entries(labels).map(([key, label]) => (
          <div key={key}>
            <label htmlFor={key}>{label}</label>
            <input
              id={key}
              type={key.endsWith("date") ? "date" : "text"}
              value={values[key as keyof typeof blank]}
              disabled={busy}
              onChange={(e) => setValues({ ...values, [key]: e.target.value })}
              aria-invalid={Boolean(error?.fields[key])}
              aria-describedby={error?.fields[key] ? `${key}-error` : undefined}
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
        <button disabled={busy}>
          {initial ? "Сохранить" : "Создать поездку"}
        </button>
        <button
          type="button"
          className="secondary"
          onClick={onCancel}
          disabled={busy}
        >
          Отмена
        </button>
      </form>
    </section>
  );
}
