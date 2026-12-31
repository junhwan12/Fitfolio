import { useEffect, useRef } from "react";
import { X } from "lucide-react";
import { fields, sampleBody, type Body } from "./body";

// 열릴 때만 렌더링한다. 닫히면 부모가 제거한다
export function BodySheet({
  body,
  onSave,
  onClose,
}: {
  body: Body | null;
  onSave: (body: Body | null) => void;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (ref.current!.open) return;
    document.getElementById("edit-body")?.focus({ preventScroll: true });
    ref.current!.showModal();
  }, []);
  const close = () => ref.current?.close();
  return (
    <dialog
      ref={ref}
      className="sheet"
      aria-labelledby="body-title"
      onClose={onClose}
    >
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const data = new FormData(e.currentTarget);
          onSave(
            Object.fromEntries(
              fields.map(({ key }) => [key, Number(data.get(key))]),
            ) as Body,
          );
          close();
        }}
      >
        <div className="sheet-head">
          <h2 id="body-title">내 치수</h2>
          <button type="button" aria-label="닫기" onClick={close}>
            <X />
          </button>
        </div>
        <p>단위는 cm예요. 이 브라우저에만 저장하고 서버로 보내지 않아요.</p>
        <div className="body-fields">
          {fields.map(({ key, label, min, max }) => (
            <label key={key}>
              {label}
              <input
                name={key}
                type="number"
                inputMode="decimal"
                step="0.1"
                required
                min={min}
                max={max}
                placeholder={"예: " + sampleBody[key]}
                defaultValue={body?.[key]}
              />
            </label>
          ))}
        </div>
        <div className="body-actions">
          {body && (
            <button
              type="button"
              className="gray"
              onClick={() => {
                onSave(null);
                close();
              }}
            >
              치수 삭제
            </button>
          )}
          <button className="blue">치수 저장</button>
        </div>
      </form>
    </dialog>
  );
}
