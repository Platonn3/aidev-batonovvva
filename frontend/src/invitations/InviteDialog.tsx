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
  useEffect(() => {
    let active = true;
    request<{ url: string }>(`/trips/${tripId}/invitations`, "POST")
      .then((d) => {
        if (active) setUrl(d.url);
      })
      .catch(() => {
        if (active) setError(true);
      });
    return () => {
      active = false;
    };
  }, [tripId]);
  async function copy() {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
    } catch {
      setError(true);
    }
  }
  return (
    <Modal onClose={onClose}>
      <h2>Пригласить в поездку</h2>
      <p>Отправьте эту ссылку попутчику — после входа он станет участником</p>
      {error && (
        <p role="alert" className="error">
          Не удалось выполнить запрос
        </p>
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
      ) : (
        <p role="status">Загрузка</p>
      )}
    </Modal>
  );
}
