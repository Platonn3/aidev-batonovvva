import { useEffect, useRef, useState } from "react";
import type { User } from "../shared/api";
import { request, RequestError } from "../shared/request";
import { Modal } from "../shared/Modal";
import { EventForm, type RouteEvent } from "../events/EventForm";
import { InviteDialog } from "../invitations/InviteDialog";
import { TripForm } from "./TripForm";
import type { Trip } from "./Workspace";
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
  const [editing, setEditing] = useState(false);
  const [editEvent, setEditEvent] = useState<RouteEvent | null>(null);
  const [inviting, setInviting] = useState(false);
  const [deleting, setDeleting] = useState<"trip" | RouteEvent | null>(null);
  const [busy, setBusy] = useState(false);
  const pending = useRef(false);
  const [version, setVersion] = useState(0);
  function fail(e: unknown) {
    setError(
      e instanceof RequestError
        ? e
        : new RequestError(0, "Не удалось выполнить запрос"),
    );
  }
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
        if (active) fail(e);
      });
    return () => {
      active = false;
    };
  }, [tripId, version]);
  async function remove() {
    if (!deleting || pending.current) return;
    pending.current = true;
    setBusy(true);
    try {
      await request(
        `/trips/${tripId}` +
          (deleting === "trip" ? "" : `/events/${deleting.id}`),
        "DELETE",
      );
      if (deleting === "trip") {
        onBack();
      } else {
        setData((d) =>
          d
            ? { ...d, events: d.events.filter((e) => e.id !== deleting.id) }
            : d,
        );
        setDeleting(null);
        setVersion((v) => v + 1);
      }
    } catch (e) {
      fail(e);
      setDeleting(null);
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }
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
  if (editing)
    return (
      <TripForm
        initial={data.trip}
        onCancel={() => setEditing(false)}
        onSaved={(t) => {
          setData({ ...data, trip: t });
          setEditing(false);
          setVersion((v) => v + 1);
        }}
      />
    );
  return (
    <section>
      <div className="trip-card">
        <h1>{data.trip.title}</h1>
        <p>
          {data.trip.start_date} — {data.trip.end_date}
        </p>
        <p>{data.trip.destination}</p>
        {data.trip.organizer_id === user.id && (
          <div className="actions">
            <button className="secondary" onClick={() => setEditing(true)}>
              Редактировать
            </button>
            <button
              className="danger"
              onClick={(event) => {
                event.currentTarget.focus();
                setDeleting("trip");
              }}
            >
              Удалить
            </button>
            <button
              onClick={(event) => {
                event.currentTarget.focus();
                setInviting(true);
              }}
            >
              Пригласить
            </button>
          </div>
        )}
      </div>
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
        <button
          onClick={(event) => {
            event.currentTarget.focus();
            setAdding(true);
          }}
        >
          Добавить мероприятие
        </button>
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
            {e.owner_id === user.id && (
              <div className="actions">
                <button
                  className="secondary"
                  onClick={(event) => {
                    event.currentTarget.focus();
                    setEditEvent(e);
                  }}
                >
                  Изменить
                </button>
                <button
                  className="danger"
                  onClick={(event) => {
                    event.currentTarget.focus();
                    setDeleting(e);
                  }}
                >
                  Удалить
                </button>
              </div>
            )}
          </article>
        ))
      ) : (
        <p>В маршруте пока пусто — добавьте первое мероприятие</p>
      )}
      <button className="secondary" onClick={onBack}>
        К списку поездок
      </button>
      {(adding || editEvent) && (
        <EventForm
          tripId={tripId}
          initial={editEvent || undefined}
          onCancel={() => {
            setAdding(false);
            setEditEvent(null);
          }}
          onSaved={() => {
            setAdding(false);
            setEditEvent(null);
            setVersion((v) => v + 1);
          }}
        />
      )}
      {inviting && (
        <InviteDialog tripId={tripId} onClose={() => setInviting(false)} />
      )}{" "}
      {deleting && (
        <Modal
          title={
            deleting === "trip" ? "Удалить поездку?" : "Удалить мероприятие?"
          }
          onClose={() => setDeleting(null)}
          busy={busy}
        >
          <p>
            {deleting === "trip"
              ? `Поездка «${data.trip.title}» и её маршрут станут недоступны всем участникам. Действие нельзя отменить.`
              : `Мероприятие «${deleting.title}» будет удалено из маршрута. Действие нельзя отменить.`}
          </p>
          <button className="danger" disabled={busy} onClick={remove}>
            Удалить
          </button>
        </Modal>
      )}
    </section>
  );
}
