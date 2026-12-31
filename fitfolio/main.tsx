import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { createRoot } from "react-dom/client";
import {
  Bookmark,
  ChevronLeft,
  ChevronRight,
  Grid2X2,
  History,
  House,
  Shirt,
  Check,
  ArrowLeftRight,
  X,
} from "lucide-react";
const names = [
  "올리브 헌팅 재킷",
  "블랙 봄버",
  "카멜 셔켓",
  "크림 케이블 니트",
  "네이비 맨투맨",
  "옥스퍼드 셔츠",
  "워싱 블랙진",
  "블루 데님",
  "베이지 치노",
  "스웨이드 모카신",
  "화이트 스니커즈",
  "블랙 로퍼",
];
const labels = ["아우터", "상의", "하의", "신발"];
const initial = [
  [0, 3, 6, 9],
  [1, 4, 7, 10],
  [2, 5, 8, 11],
  [0, 5, 7, 9],
  [1, 3, 8, 10],
];
const key = "fitfolio.demo.v1";
type Records = { saved: number[][]; wear: Record<string, number[]> };
// 품목 4개가 각자 맞는 자리의 번호인지 확인
function isLook(x: unknown): x is number[] {
  return (
    Array.isArray(x) &&
    x.length === 4 &&
    x.every((n, s) => Number.isInteger(n) && Math.floor(n / 3) === s)
  );
}
// 저장된 값은 손상될 수 있으므로 올바른 항목만 불러온다
function load(): Records {
  try {
    const data = JSON.parse(localStorage.getItem(key) ?? "null");
    return {
      saved: Array.isArray(data?.saved) ? data.saved.filter(isLook) : [],
      wear: Object.fromEntries(
        Object.entries(data?.wear ?? {}).filter(([, v]) => isLook(v)),
      ) as Record<string, number[]>,
    };
  } catch {
    return { saved: [], wear: {} };
  }
}
function photo(n: number) {
  return (
    <span
      role="img"
      aria-label={names[n]}
      className={n > 8 ? "shoe" : "item"}
      style={{
        backgroundPosition:
          (n % 3) * 50 + "% " + (n > 8 ? 50 : Math.floor(n / 3) * 50) + "%",
      }}
    />
  );
}
const narrow = matchMedia("(max-width: 760px)");
function useNarrow() {
  return useSyncExternalStore(
    (notify) => {
      narrow.addEventListener("change", notify);
      return () => narrow.removeEventListener("change", notify);
    },
    () => narrow.matches,
  );
}
type OptionsProps = {
  slot: number;
  current: number;
  onPick: (n: number) => void;
};
function Options({ slot, current, onPick }: OptionsProps) {
  return (
    <div className="options">
      {[0, 1, 2].map((k) => {
        const n = slot * 3 + k;
        return (
          <button
            key={k}
            className={current === n ? "picked" : ""}
            aria-current={current === n}
            onClick={() => onPick(n)}
          >
            {photo(n)}
            {names[n]}
          </button>
        );
      })}
    </div>
  );
}
// 모바일용 하단 선택 창. slot이 -1이면 닫힌다
function PickerSheet({
  slot,
  look,
  onPick,
  onClose,
}: {
  slot: number;
  look: number[];
  onPick: (slot: number, n: number) => void;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  // 닫히는 동안에도 마지막 품목을 보여준다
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
  return (
    <dialog
      ref={ref}
      className="sheet"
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
          <h2 id="sheet-title">{labels[shown]} 교체</h2>
          <button aria-label="닫기" onClick={onClose}>
            <X />
          </button>
        </div>
        <Options
          slot={shown}
          current={look[shown]}
          onPick={(n) => onPick(shown, n)}
        />
      </div>
    </dialog>
  );
}
function App() {
  const isNarrow = useNarrow();
  const [sets, update] = useState(initial),
    [i, select] = useState(0),
    [tab, open] = useState(0),
    [slot, pick] = useState(-1),
    [records, set] = useState(load),
    [error, warn] = useState(false);
  const look = sets[i],
    day = () => new Date().toLocaleDateString("sv-SE"),
    same = (x?: number[]) => x?.join() == look.join(),
    saved = records.saved.some(same),
    worn = same(records.wear[day()]);
  function persist(next: Records) {
    set(next);
    try {
      localStorage.setItem(key, JSON.stringify(next));
    } catch {
      warn(true);
    }
  }
  function change(s: number, n: number) {
    update(
      sets.map((a, j) => (j === i ? a.map((v, k) => (k === s ? n : v)) : a)),
    );
    pick(-1);
  }
  function move(j: number) {
    select((j + 5) % 5);
    pick(-1);
  }
  function wear() {
    const d = day(),
      w = { ...records.wear };
    if (same(w[d])) delete w[d];
    else {
      if (w[d] && !confirm("오늘 기록한 코디를 교체할까요?")) return;
      w[d] = [...look];
    }
    persist({ ...records, wear: w });
  }
  return (
    <>
      <header>
        <strong>FITFOLIO</strong>
        <nav aria-label="주요 메뉴">
          {[
            { name: "홈", Icon: House, to: 0, on: tab !== 2 },
            { name: "기록", Icon: History, to: 2, on: tab === 2 },
          ].map(({ name, Icon, to, on }) => (
            <button
              key={name}
              className={on ? "active" : ""}
              aria-current={on ? "page" : undefined}
              onClick={() => {
                open(to);
                pick(-1);
              }}
            >
              <Icon aria-hidden="true" />
              {name}
            </button>
          ))}
        </nav>
        <small>로컬 데모</small>
      </header>
      {error && (
        <p role="alert">
          이 브라우저에서는 새로고침 후 기록이 사라질 수 있습니다.
        </p>
      )}
      {tab === 2 ? (
        <article>
          {["저장한 코디", "착용 기록"].map((title, t) => (
            <section key={t}>
              <h2>{title}</h2>
              {(t ? Object.values(records.wear) : records.saved).length ===
                0 && <p>아직 기록이 없습니다.</p>}
              {(t ? Object.values(records.wear) : records.saved).map((a, j) => (
                <button
                  className="row"
                  key={j}
                  onClick={() => {
                    update(sets.map((v, k) => (k === i ? a : v)));
                    open(0);
                  }}
                >
                  {t ? Object.keys(records.wear)[j] : "코디 " + (j + 1)}
                  {a.map((n) => (
                    <span key={n}>{photo(n)}</span>
                  ))}
                  <ChevronRight />
                </button>
              ))}
            </section>
          ))}
        </article>
      ) : (
        <main>
          <section>
            <small>DAILY LOOK</small>
            <h1>{tab ? "코디 편집" : "오늘의 코디"}</h1>
            <div className="bar">
              <button aria-label="이전" onClick={() => move(i - 1)}>
                <ChevronLeft />
              </button>
              0{i + 1} <em>/ 05</em>
              <button aria-label="다음" onClick={() => move(i + 1)}>
                <ChevronRight />
              </button>
            </div>
            <div className="bar">
              {[Shirt, Grid2X2].map((Icon, j) => (
                <button
                  key={j}
                  className={tab === j ? "blue" : "gray"}
                  onClick={() => {
                    open(j);
                    pick(-1);
                  }}
                >
                  <Icon />
                  {j ? "GRID" : "LOOK"}
                </button>
              ))}
            </div>
            <p aria-live="polite">{look.map((n) => names[n]).join(" · ")}</p>
          </section>
          {tab ? (
            <div>
              <div className="grid">
                {look.map((n, s) => (
                  <button
                    key={s}
                    id={"slot-" + s}
                    aria-haspopup={isNarrow ? "dialog" : undefined}
                    className={slot === s ? "picked" : ""}
                    onClick={() => pick(s)}
                  >
                    {photo(n)}
                    {labels[s]}
                    <ArrowLeftRight />
                  </button>
                ))}
              </div>
              {isNarrow && (
                <PickerSheet
                  slot={slot}
                  look={look}
                  onPick={change}
                  onClose={() => pick(-1)}
                />
              )}
              {slot >= 0 && !isNarrow ? (
                <Options
                  slot={slot}
                  current={look[slot]}
                  onPick={(n) => change(slot, n)}
                />
              ) : (
                <p>교체할 품목을 선택하세요.</p>
              )}
            </div>
          ) : (
            <div className="look">
              {look.map((n, j) => (
                <button
                  key={j}
                  aria-label={names[n] + " 교체"}
                  onClick={() => {
                    open(1);
                    pick(j);
                  }}
                >
                  {photo(n)}
                </button>
              ))}
            </div>
          )}
          <footer>
            <button className="blue" onClick={wear}>
              {worn ? (
                <>
                  <Check />
                  착용 취소
                </>
              ) : (
                "오늘 입기"
              )}
            </button>
            <button
              className="gray"
              aria-pressed={saved}
              onClick={() =>
                persist({
                  ...records,
                  saved: saved
                    ? records.saved.filter((x) => !same(x))
                    : [...records.saved, look],
                })
              }
            >
              <Bookmark fill={saved ? "currentColor" : "none"} />
              {saved ? "저장됨" : "저장"}
            </button>
          </footer>
        </main>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
