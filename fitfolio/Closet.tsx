import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import { nameOf, sleeves, warmths, type Clothes, type Sleeve } from "./api";
import { ItemFilter } from "./ItemFilter";
import { Photo } from "./Photo";

const types = ["아우터", "상의", "하의", "신발", "잡화"];

// 여러 값 중 하나를 고르는 단추 한 줄
function Choice<T extends string>({
  name,
  options,
  value,
  busy,
  onPick,
}: {
  name: string;
  options: readonly T[];
  value: T | null;
  busy: boolean;
  onPick: (option: T) => void;
}) {
  return (
    <div className="filters choice" role="group" aria-label={name}>
      {name}
      {options.map((option) => (
        <button
          key={option}
          className={value === option ? "blue" : "gray"}
          aria-pressed={value === option}
          disabled={busy}
          onClick={() => {
            if (option !== value) onPick(option);
          }}
        >
          {option}
        </button>
      ))}
    </div>
  );
}

// 열릴 때만 렌더링한다. 닫히면 부모가 제거한다
function ItemSheet({
  item,
  onSleeve,
  onWarmth,
  onPhoto,
  onCutout,
  onRename,
  onRetire,
  onClose,
}: {
  item: Clothes;
  onSleeve: (sleeve: Sleeve) => Promise<void>;
  onWarmth: (warmth: number) => Promise<void>;
  onPhoto: (file: File) => Promise<void>;
  onCutout: (use: boolean) => Promise<void>;
  onRename: (name: string) => Promise<void>;
  onRetire: (retire: boolean) => Promise<void>;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null),
    picker = useRef<HTMLInputElement>(null),
    [busy, setBusy] = useState(false),
    [name, setName] = useState(nameOf(item)),
    [error, setError] = useState<string | null>(null);
  async function run(action: () => Promise<void>) {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (e) {
      setError(
        e instanceof TypeError || !(e instanceof Error)
          ? "서버에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요."
          : e.message,
      );
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    if (!ref.current!.open) ref.current!.showModal();
  }, []);
  const close = () => ref.current?.close();
  const details = [
    // 품번은 아래에 따로 보여준다
    ["상품명", item.name.replace(item.code ?? "", "").replace(/^[\s_]+|[\s_]+$/g, "")],
    // 품번은 아는 옷만 보여준다
    ...(item.code ? [["품번", item.code]] : []),
    ["브랜드", item.brand],
    ["카테고리", item.category],
    ["핏", item.fit],
    ["색상", item.color],
    ["사이즈", item.size],
    ["가격", item.price === null ? null : item.price.toLocaleString() + "원"],
    ...(item.retired_on ? [["정리한 날", item.retired_on.split("-").join(".")]] : []),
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
          <h2 id="item-title">{nameOf(item)}</h2>
          <button aria-label="닫기" onClick={close}>
            <X />
          </button>
        </div>
        {error && <p role="alert">{error}</p>}
        <div className="detail">
          <div>
            <Photo item={item} />
            <button
              className="gray"
              disabled={busy}
              onClick={() => picker.current!.click()}
            >
              {item.photo ? "사진 바꾸기" : "사진 넣기"}
            </button>
            {item.cutout && (
              <button
                className="gray"
                disabled={busy}
                onClick={() => run(() => onCutout(!item.use_cutout))}
              >
                {item.use_cutout ? "원본 쓰기" : "배경 빼기"}
              </button>
            )}
            <input
              ref={picker}
              type="file"
              accept="image/*"
              hidden
              aria-label="옷 사진 파일"
              onChange={(e) => {
                const file = e.target.files?.[0];
                // 같은 파일을 다시 골라도 반응하게 한다
                e.target.value = "";
                if (file) run(() => onPhoto(file));
              }}
            />
          </div>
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
        <form
          className="rename"
          onSubmit={(e) => {
            e.preventDefault();
            run(() => onRename(name.trim()));
          }}
        >
          <label htmlFor="short-name">이름</label>
          <input
            id="short-name"
            value={name}
            maxLength={30}
            onChange={(e) => setName(e.target.value)}
          />
          <button
            className="gray"
            disabled={busy || !name.trim() || name.trim() === nameOf(item)}
          >
            바꾸기
          </button>
        </form>
        {item.type === "상의" && (
          <Choice
            name="소매"
            options={sleeves}
            value={item.sleeve}
            busy={busy}
            onPick={(sleeve) => run(() => onSleeve(sleeve))}
          />
        )}
        {["아우터", "상의", "하의"].includes(item.type) && (
          <Choice
            name="두께"
            options={warmths}
            value={item.warmth === null ? null : warmths[item.warmth - 1]}
            busy={busy}
            onPick={(name) => run(() => onWarmth(warmths.indexOf(name) + 1))}
          />
        )}
        <div className="retire">
          <button
            className="gray"
            disabled={busy}
            onClick={() => run(() => onRetire(!item.retired_on))}
          >
            {item.retired_on ? "옷장으로 되돌리기" : "옷 정리하기"}
          </button>
          <p>
            {item.retired_on
              ? "되돌리면 옷장과 고르기 창에 다시 보여요."
              : "옷장과 고르기 창에서 숨겨요. 입은 기록은 남아요."}
          </p>
        </div>
      </div>
    </dialog>
  );
}

export function Closet({
  clothes: all,
  onSleeve,
  onWarmth,
  onPhoto,
  onCutout,
  onRename,
  onRetire,
}: {
  clothes: Clothes[];
  onSleeve: (id: number, sleeve: Sleeve) => Promise<void>;
  onWarmth: (id: number, warmth: number) => Promise<void>;
  onPhoto: (id: number, file: File) => Promise<void>;
  onCutout: (id: number, use: boolean) => Promise<void>;
  onRename: (id: number, name: string) => Promise<void>;
  onRetire: (id: number, retire: boolean) => Promise<void>;
}) {
  const [type, filter] = useState<string | null>(null),
    [openedId, open] = useState<number | null>(null),
    [retired, showRetired] = useState(false);
  const clothes = all.filter((x) => !!x.retired_on === retired);
  const retiredCount = all.filter((x) => x.retired_on).length;
  const of = (t: string | null) =>
    t ? clothes.filter((x) => x.type === t) : clothes;
  // 창을 연 채 정리해도 바로 되돌릴 수 있게 전체에서 찾는다
  const opened = all.find((x) => x.id === openedId);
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
            <b>{nameOf(item)}</b>
            <span>{item.color}</span>
          </button>
        </li>
      ))}
    </ul>
  );
  return (
    <article className="closet">
      <div className="closet-head">
        <h1>
          {retired ? "정리한 옷" : "내 옷장"} <small>{clothes.length}</small>
        </h1>
        {(retired || retiredCount > 0) && (
          <button
            className="gray"
            onClick={() => {
              showRetired(!retired);
              filter(null);
            }}
          >
            {retired ? "옷장 보기" : `정리한 옷 ${retiredCount}`}
          </button>
        )}
      </div>
      {!clothes.length ? (
        <p>{retired ? "정리한 옷이 없어요." : "옷장에 옷이 없어요."}</p>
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
          onWarmth={(warmth) => onWarmth(opened.id, warmth)}
          onPhoto={(file) => onPhoto(opened.id, file)}
          onCutout={(use) => onCutout(opened.id, use)}
          onRename={(name) => onRename(opened.id, name)}
          onRetire={(retire) => onRetire(opened.id, retire)}
          onClose={() => open(null)}
        />
      )}
    </article>
  );
}
