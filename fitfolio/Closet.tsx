import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";

type Clothes = {
  id: number;
  type: string;
  category: string;
  fit: string | null;
  color: string;
  name: string;
  brand: string | null;
  size: string | null;
  price: number | null;
  photo: string | null;
};
const types = ["아우터", "상의", "하의", "신발", "잡화"];

function Photo({ item }: { item: Clothes }) {
  const [failed, fail] = useState(false);
  return (
    <span className="photo">
      {item.photo && !failed ? (
        <img
          src={"/api/photos/" + item.photo}
          alt=""
          loading="lazy"
          onError={() => fail(true)}
        />
      ) : (
        <span>{failed ? "사진을 불러오지 못했어요" : "사진 없음"}</span>
      )}
    </span>
  );
}

// 열릴 때만 렌더링한다. 닫히면 부모가 제거한다
function ItemSheet({ item, onClose }: { item: Clothes; onClose: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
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
      </div>
    </dialog>
  );
}

export function Closet() {
  const [items, setItems] = useState<Clothes[] | null>(null),
    [failed, fail] = useState(false),
    [attempt, retry] = useState(0),
    [type, filter] = useState<string | null>(null),
    [opened, open] = useState<Clothes | null>(null);
  useEffect(() => {
    const request = new AbortController();
    fail(false);
    fetch("/api/clothes", { signal: request.signal })
      .then((response) => {
        if (!response.ok) throw new Error(String(response.status));
        return response.json();
      })
      .then(setItems)
      .catch(() => {
        if (!request.signal.aborted) fail(true);
      });
    return () => request.abort();
  }, [attempt]);

  const count = (t: string) => items!.filter((x) => x.type === t).length;
  const shown = items?.filter((x) => !type || x.type === type);
  return (
    <article className="closet">
      <h1>내 옷장</h1>
      {failed ? (
        <div role="alert">
          <p>
            옷 목록을 불러오지 못했어요. API와 DB 컨테이너가 켜져 있는지 확인해
            주세요.
          </p>
          <button className="gray" onClick={() => retry(attempt + 1)}>
            다시 시도
          </button>
        </div>
      ) : !shown ? (
        <p role="status">옷을 불러오는 중이에요.</p>
      ) : !items!.length ? (
        <p>아직 등록한 옷이 없어요.</p>
      ) : (
        <>
          <div className="filters" role="group" aria-label="종류">
            {[null, ...types].map((t) => (
              <button
                key={t}
                className={type === t ? "blue" : "gray"}
                aria-pressed={type === t}
                onClick={() => filter(t)}
              >
                {t ?? "전체"} {t ? count(t) : items!.length}
              </button>
            ))}
          </div>
          {shown.length === 0 && <p>이 종류의 옷이 없어요.</p>}
          <ul>
            {shown.map((item) => (
              <li key={item.id}>
                <button
                  aria-haspopup="dialog"
                  onClick={(e) => {
                    // 닫힐 때 브라우저가 이 버튼으로 포커스를 돌려준다
                    e.currentTarget.focus({ preventScroll: true });
                    open(item);
                  }}
                >
                  <Photo item={item} />
                  <b>{item.name}</b>
                  <span>{item.color}</span>
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
      {opened && <ItemSheet item={opened} onClose={() => open(null)} />}
    </article>
  );
}
