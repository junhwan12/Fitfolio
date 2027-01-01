import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import { sleeves, type Clothes, type Sleeve } from "./api";
import { ItemFilter } from "./ItemFilter";
import { Photo } from "./Photo";

const types = ["아우터", "상의", "하의", "신발", "잡화"];

// 열릴 때만 렌더링한다. 닫히면 부모가 제거한다
function ItemSheet({
  item,
  onSleeve,
  onClose,
}: {
  item: Clothes;
  onSleeve: (sleeve: Sleeve) => Promise<void>;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null),
    [busy, setBusy] = useState(false),
    [failed, fail] = useState(false);
  async function change(sleeve: Sleeve) {
    if (busy || sleeve === item.sleeve) return;
    setBusy(true);
    fail(false);
    await onSleeve(sleeve).catch(() => fail(true));
    setBusy(false);
  }
  useEffect(() => {
    if (!ref.current!.open) ref.current!.showModal();
  }, []);
  const close = () => ref.current?.close();
  const details = [
    ["브랜드", item.brand],
    ["카테고리", item.category],
    ["핏", item.fit],
    ["색상", item.color],
    ["사이즈", item.size],
    ["가격", item.price === null ? null : item.price.toLocaleString() + "원"],
  ];
  return (
    <dialog
      ref={ref}
      className="sheet"
      aria-labelledby="item-title"
      onClose={onClose}
      onClick={(e) => {
        if (e.target === e.currentTarget) close();
      }}
    >
      <div>
        <div className="sheet-head">
          <h2 id="item-title">{item.name}</h2>
          <button aria-label="닫기" onClick={close}>
            <X />
          </button>
        </div>
        <div className="detail">
          <Photo item={item} />
          <dl>
            {details.map(([name, value]) => (
              <div key={name}>
                <dt>{name}</dt>
                {/* 시트에 값이 없는 항목은 빈칸으로 숨기지 않는다 */}
                <dd>{value ?? "기록 없음"}</dd>
              </div>
            ))}
          </dl>
        </div>
        {item.type === "상의" && (
          <div className="sleeve">
            <div className="filters" role="group" aria-label="소매">
              소매
              {sleeves.map((sleeve) => (
                <button
                  key={sleeve}
                  className={item.sleeve === sleeve ? "blue" : "gray"}
                  aria-pressed={item.sleeve === sleeve}
                  disabled={busy}
                  onClick={() => change(sleeve)}
                >
                  {sleeve}
                </button>
              ))}
            </div>
            {failed && (
              <p role="alert">소매를 바꾸지 못했어요. 다시 눌러 주세요.</p>
            )}
          </div>
        )}
      </div>
    </dialog>
  );
}

export function Closet({
  clothes,
  onSleeve,
}: {
  clothes: Clothes[];
  onSleeve: (id: number, sleeve: Sleeve) => Promise<void>;
}) {
  const [type, filter] = useState<string | null>(null),
    [openedId, open] = useState<number | null>(null);
  const of = (t: string | null) =>
    t ? clothes.filter((x) => x.type === t) : clothes;
  const opened = clothes.find((x) => x.id === openedId);
  const list = (shown: Clothes[]) => (
    <ul className="items">
      {shown.map((item) => (
        <li key={item.id}>
          <button
            aria-haspopup="dialog"
            onClick={(e) => {
              // 닫힐 때 브라우저가 이 버튼으로 포커스를 돌려준다
              e.currentTarget.focus({ preventScroll: true });
              open(item.id);
            }}
          >
            <Photo item={item} />
            <b>{item.name}</b>
            <span>{item.color}</span>
          </button>
        </li>
      ))}
    </ul>
  );
  return (
    <article className="closet">
      <h1>
        내 옷장 <small>{clothes.length}</small>
      </h1>
      {!clothes.length ? (
        <p>아직 등록한 옷이 없어요.</p>
      ) : (
        <>
          <div className="filters types" role="group" aria-label="종류">
            {[null, ...types].map((t) => (
              <button
                key={t}
                className={type === t ? "blue" : "gray"}
                aria-pressed={type === t}
                onClick={() => filter(t)}
              >
                {t ?? "전체"}
              </button>
            ))}
          </div>
          {/* 전체에서는 모든 종류의 카테고리가 섞이므로 거르지 않는다 */}
          {type ? (
            <ItemFilter key={type} items={of(type)}>
              {list}
            </ItemFilter>
          ) : (
            list(clothes)
          )}
        </>
      )}
      {opened && (
        <ItemSheet
          item={opened}
          onSleeve={(sleeve) => onSleeve(opened.id, sleeve)}
          onClose={() => open(null)}
        />
      )}
    </article>
  );
}
