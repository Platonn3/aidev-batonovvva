import { useEffect, useId, useRef, type ReactNode } from "react";
export function Modal({
  title,
  children,
  onClose,
  busy = false,
  showCancel = true,
}: {
  title: string;
  children: ReactNode;
  onClose: () => void;
  busy?: boolean;
  showCancel?: boolean;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    const node = dialog.current!;
    node.showModal();
    return () => {
      node.close();
      previous?.focus();
    };
  }, []);
  return (
    <dialog
      ref={dialog}
      aria-labelledby={titleId}
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) onClose();
      }}
    >
      <div className="modal-content">
        <h2 id={titleId}>{title}</h2>
        {children}
        {showCancel && (
          <button className="secondary" disabled={busy} onClick={onClose}>
            Отмена
          </button>
        )}
      </div>
    </dialog>
  );
}
