import { useEffect, useState } from "react";
import type { User } from "../shared/api";
import { request, RequestError } from "../shared/request";
import { EventForm, type RouteEvent } from "../events/EventForm";
import type { Trip } from "./Workspace";
import { InviteDialog } from "../invitations/InviteDialog";
type Detail = {
  trip: Trip;
  members: { user: User; role: "organizer" | "participant" }[];
  events: RouteEvent[];
};
export function TripDetail({
  tripId,
  onBack,
  user,
}: {
  tripId: string;
  onBack: () => void;
  user: User;
}) {
  const [data, setData] = useState<Detail | null>(null);
  const [error, setError] = useState<RequestError | null>(null);
  const [adding, setAdding] = useState(false);
  const [inviting, setInviting] = useState(false);
  const [version, setVersion] = useState(0);
  useEffect(() => {
    let active = true;
    request<Detail>(`/trips/${tripId}`)
      .then((d) => {
        if (active) {
          setData(d);
          setError(null);
        }
      })
      .catch((e) => {
        if (active)
          setError(
            e instanceof RequestError
              ? e
              : new RequestError(0, "Не удалось выполнить запрос"),
          );
      });
    return () => {
      active = false;
    };
  }, [tripId, version]);
  if (adding)
    return (
      <EventForm
        tripId={tripId}
        onCancel={() => setAdding(false)}
        onSaved={() => {
          setAdding(false);
          setVersion((v) => v + 1);
        }}
      />
    );
  if (error)
    return (
      <section>
        <p role="alert" className="error">
          {error.message}
        </p>
        <button
          className="secondary"
          onClick={() => {
            setError(null);
            setVersion((v) => v + 1);
          }}
        >
          Попробовать снова
        </button>
        <button className="secondary" onClick={onBack}>
          К списку поездок
        </button>
      </section>
    );
  if (!data) return <p role="status">Загрузка</p>;
  return (
    <section>
      <div className="trip-card">
        <h1>{data.trip.title}</h1>
        <p>
          {data.trip.start_date} — {data.trip.end_date}
        </p>
        <p>{data.trip.destination}</p>
        {data.trip.organizer_id === user.id && (
          <button onClick={() => setInviting(true)}>Пригласить</button>
        )}
      </div>
      {inviting && (
        <InviteDialog tripId={tripId} onClose={() => setInviting(false)} />
      )}
      <div className="trip-card">
        <h2>Участники</h2>
        {data.members.map((m) => (
          <p key={m.user.id}>
            {m.user.display_name || m.user.email}{" "}
            {m.role === "organizer" && (
              <span className="role">Организатор</span>
            )}
          </p>
        ))}
      </div>
      <div className="toolbar">
        <h2>Маршрут</h2>
        <button onClick={() => setAdding(true)}>Добавить мероприятие</button>
      </div>
      {data.events.length ? (
        data.events.map((e) => (
          <article key={e.id} className="trip-card route-event">
            <h3>{e.title}</h3>
            <p className="date-badge">
              {e.event_date} · {e.event_time}
            </p>
            <p>{e.description}</p>
            {e.location && <p>{e.location}</p>}
          </article>
        ))
      ) : (
        <p>В маршруте пока пусто — добавьте первое мероприятие</p>
      )}
      <button className="secondary" onClick={onBack}>
        К списку поездок
      </button>
    </section>
  );
}
