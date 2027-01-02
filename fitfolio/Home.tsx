import { useEffect, useRef, useState } from "react";
import { Bookmark, Check, Palette, Plus, X } from "lucide-react";
import { fits, isComplete, nameOf, slots, type Clothes, type Look } from "./api";
import { ItemFilter } from "./ItemFilter";
import { PaletteSheet } from "./PaletteSheet";
import { Photo } from "./Photo";
import { WeatherLine } from "./WeatherLine";

// 옷 고르기 창. 모바일은 하단, PC는 가운데에 뜬다. slot이 -1이면 닫힌다
function PickerSheet({
  slot,
  look,
  clothes,
  onPick,
  onClose,
}: {
  slot: number;
  look: Look;
  clothes: Clothes[];
  onPick: (slot: number, id: number | null) => void;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  // 닫히는 동안에도 마지막 자리를 보여준다
  const [shown, show] = useState(Math.max(slot, 0));
  if (slot >= 0 && slot !== shown) show(slot);
  useEffect(() => {
    const sheet = ref.current!;
    if (slot >= 0 && !sheet.open) {
      // 닫힐 때 브라우저가 이 버튼으로 포커스를 돌려준다
      document.getElementById("slot-" + slot)?.focus({ preventScroll: true });
      sheet.showModal();
    } else if (slot < 0 && sheet.open) sheet.close();
  }, [slot]);
  const { key, name, optional } = slots[shown];
  // 이미 입은 아우터와 상의는 겹쳐 입을 수 없다
  const items = clothes.filter(
    (x) =>
      fits(slots[shown], x) &&
      !x.retired_on &&
      !(key === "inner_id" && (x.id === look.outer_id || x.id === look.top_id)),
  );
  return (
    <dialog
      ref={ref}
      className="sheet picker"
      aria-labelledby="sheet-title"
      onClose={() => {
        if (!ref.current?.open) onClose();
      }}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div>
        <div className="sheet-head">
          <h2 id="sheet-title">{name} 고르기</h2>
          <button aria-label="닫기" onClick={onClose}>
            <X />
          </button>
        </div>
        {optional && look[key] !== null && (
          <button className="gray none" onClick={() => onPick(shown, null)}>
            {name} 빼기
          </button>
        )}
        {items.length === 0 && <p>고를 수 있는 옷이 없어요.</p>}
        {items.length > 0 && (
          <ItemFilter key={key} items={items}>
            {(matched) => (
              <ul className="items">
                {matched.map((item) => (
                  <li key={item.id}>
                    <button
                      className={look[key] === item.id ? "picked" : ""}
                      aria-current={look[key] === item.id}
                      onClick={() => onPick(shown, item.id)}
                    >
                      <Photo item={item} />
                      <b>{nameOf(item)}</b>
                      <span>{item.color}</span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </ItemFilter>
        )}
      </div>
    </dialog>
  );
}

export function Home({
  clothes,
  look,
  today,
  worn,
  saved,
  editing,
  suggested,
  busy,
  onSuggest,
  onPalettes,
  onPick,
  onWear,
  onSave,
  onChange,
  onRemove,
}: {
  clothes: Clothes[];
  look: Look;
  today: string;
  worn: boolean;
  saved: boolean;
  /** 저장한 코디를 불러와 옷을 바꾼 상태 */
  editing: boolean;
  /** 지금 보이는 코디가 추천받은 것인지 */
  suggested: boolean;
  busy: boolean;
  onSuggest: () => void;
  /** 좋아하는 색 조합을 바꿨을 때 */
  onPalettes: () => void;
  onPick: (slot: number, id: number | null) => void;
  onWear: () => void;
  onSave: () => void;
  onChange: () => void;
  onRemove: () => void;
}) {
  const [slot, pick] = useState(-1),
    [choosing, choose] = useState(false);
  const items = slots.map(({ key }) =>
    clothes.find((x) => x.id === look[key]),
  );
  // 정리한 옷은 예전 기록을 열었을 때 보이지만 새로 입거나 저장할 수는 없다
  const retired = items.filter((x) => x?.retired_on);
  const complete = isComplete(look);
  const ready = complete && !retired.length;
  return (
    <main>
      <section>
        <time dateTime={today}>
          {new Date(today + "T00:00").toLocaleDateString("ko-KR", {
            month: "long",
            day: "numeric",
            weekday: "long",
          })}
        </time>
        <div className="title-row">
          <h1>오늘의 코디</h1>
          <div>
            <button
              className="gray"
              aria-label="좋아하는 색 조합"
              aria-haspopup="dialog"
              onClick={() => choose(true)}
            >
              <Palette aria-hidden="true" />
            </button>
            <button className="gray" disabled={busy} onClick={onSuggest}>
              {suggested ? "다른 추천" : "추천 받기"}
            </button>
          </div>
        </div>
        <WeatherLine today={today} />
        <div aria-live="polite">
          {complete ? (
            <ul className="names">
              {slots.map(({ key, name }, s) => {
                const item = items[s];
                return (
                  item && (
                    <li key={key}>
                      <span>{name}</span>
                      {nameOf(item)}
                    </li>
                  )
                );
              })}
            </ul>
          ) : (
            <p>
              추천을 받거나 상의, 하의, 신발을 고르면 입거나 저장할 수 있어요.
            </p>
          )}
          {retired.length > 0 && (
            <p>
              정리한 옷이 있어요: {retired.map((x) => nameOf(x!)).join(", ")}.
              다른 옷으로 바꾸면 입거나 저장할 수 있어요.
            </p>
          )}
        </div>
      </section>
      <div className="look">
        {slots.map(({ key, name }, s) => {
          const item = items[s];
          return (
            <button
              key={key}
              id={"slot-" + s}
              className={key.replace("_id", "") + (item ? "" : " empty")}
              aria-haspopup="dialog"
              aria-label={item ? `${name} ${nameOf(item)} 바꾸기` : `${name} 고르기`}
              onClick={() => pick(s)}
            >
              {item ? (
                <Photo item={item} />
              ) : (
                <span>
                  <Plus aria-hidden="true" />
                  {key === "inner_id" ? "겹쳐 입기" : name}
                </span>
              )}
            </button>
          );
        })}
      </div>
      <footer>
        <button
          className="blue"
          disabled={!(ready || worn) || busy}
          onClick={onWear}
        >
          {worn && <Check aria-hidden="true" />}
          {worn ? "착용 취소" : "오늘 입기"}
        </button>
        {editing && (
          <button
            className="gray"
            disabled={!ready || busy}
            onClick={onChange}
          >
            수정 저장
          </button>
        )}
        <button
          className="gray"
          aria-pressed={saved}
          disabled={!(ready || saved) || busy}
          onClick={saved ? onRemove : onSave}
        >
          <Bookmark
            aria-hidden="true"
            fill={saved ? "currentColor" : "none"}
          />
          {saved ? "저장됨" : editing ? "새로 저장" : "저장"}
        </button>
      </footer>
      {choosing && (
        <PaletteSheet onChange={onPalettes} onClose={() => choose(false)} />
      )}
      <PickerSheet
        slot={slot}
        look={look}
        clothes={clothes}
        onPick={(s, id) => {
          onPick(s, id);
          pick(-1);
        }}
        onClose={() => pick(-1)}
      />
    </main>
  );
}
