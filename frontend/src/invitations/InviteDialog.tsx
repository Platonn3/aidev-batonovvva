import { useEffect, useState } from "react";
import { request } from "../shared/request";
import { Modal } from "../shared/Modal";
export function InviteDialog({
  tripId,
  onClose,
}: {
  tripId: string;
  onClose: () => void;
}) {
  const [url, setUrl] = useState("");
  const [error, setError] = useState(false);
  const [copied, setCopied] = useState(false);
  const [loading, setLoading] = useState(true);
  const [version, setVersion] = useState(0);
  useEffect(() => {
    let active = true;
    request<{ url: string }>(`/trips/${tripId}/invitations`, "POST")
      .then((d) => {
        if (active) setUrl(d.url);
      })
      .catch(() => {
        if (active) setError(true);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [tripId, version]);
  async function copy() {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
    } catch {
      setError(true);
    }
  }
  return (
    <Modal title="Пригласить в поездку" onClose={onClose}>
      <p>Отправьте эту ссылку попутчику — после входа он станет участником</p>
      {error && (
        <>
          <p role="alert" className="error">
            Не удалось выполнить запрос
          </p>
          {!url && (
            <button
              onClick={() => {
                setError(false);
                setLoading(true);
                setVersion((v) => v + 1);
              }}
            >
              Попробовать снова
            </button>
          )}
        </>
      )}
      {url ? (
        <>
          <label htmlFor="invitation-url">Ссылка-приглашение</label>
          <input id="invitation-url" value={url} readOnly />
          <button onClick={copy}>
            {copied ? "Скопировано" : "Скопировать ссылку"}
          </button>
          {copied && <p role="status">Ссылка скопирована</p>}
        </>
      ) : loading ? (
        <p role="status">Загрузка</p>
      ) : null}
    </Modal>
  );
}
