import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { History, House, Shirt } from "lucide-react";
import {
  emptyLook,
  fits,
  occasions,
  request,
  sameLook,
  shrinkPhoto,
  slots,
  wearItem,
  type Clothes,
  type Look,
  type Occasion,
  type Outfit,
  type Wear,
} from "./api";
import { Closet } from "./Closet";
import { Home } from "./Home";
import { Records } from "./Records";

const draftKey = "fitfolio.look.v1";
const occasionKey = "fitfolio.occasion";
const day = () => new Date().toLocaleDateString("sv-SE");
const pages = [
  { key: "home", name: "홈", Icon: House },
  { key: "closet", name: "옷장", Icon: Shirt },
  { key: "records", name: "기록", Icon: History },
] as const;
type Page = (typeof pages)[number]["key"];

// 브라우저가 저장소를 막으면 기억하지 못할 뿐 나머지 기능은 그대로 쓴다
function recall(key: string) {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}
function remember(key: string, value: string | null) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    // 새로고침하면 고르던 코디나 상황이 사라진다
  }
}

// 고르던 코디를 불러온다. 손상됐거나 옷장에 없는 옷이 있는 자리는 비운다
function loadDraft(clothes: Clothes[]): Look | null {
  try {
    const data = JSON.parse(recall(draftKey) ?? "null");
    if (!data) return null;
    let look = emptyLook;
    for (const slot of slots)
      if (clothes.some((x) => x.id === data[slot.key] && fits(slot, x)))
        look = wearItem(look, slot.key, data[slot.key], clothes);
    return look;
  } catch {
    return null;
  }
}

function App() {
  const [page, open] = useState<Page>("home"),
    [clothes, setClothes] = useState<Clothes[] | null>(null),
    [outfits, setOutfits] = useState<Outfit[]>([]),
    [wears, setWears] = useState<Wear[]>([]),
    [failed, fail] = useState(false),
    [attempt, retry] = useState(0),
    [look, setLook] = useState(emptyLook),
    // 불러온 저장 코디의 번호. 옷을 바꾼 뒤 그 코디를 수정할 때 쓴다
    [source, setSource] = useState<number | null>(null),
    // 아직 보여주지 않은 추천과 그 조건, 마지막으로 보여준 추천
    [tips, setTips] = useState<{ query: string; looks: Look[] } | null>(null),
    [tip, setTip] = useState<Look | null>(null),
    // 추천받을 상황. 고르지 않으면 모든 옷에서 추천한다
    [occasion, setOccasion] = useState<Occasion | null>(
      () => occasions.find((x) => x === recall(occasionKey)) ?? null,
    ),
    // 추천을 받아도 바꾸지 않을 옷의 번호
    [pins, setPins] = useState<number[]>([]),
    [today, setToday] = useState(day),
    [busy, setBusy] = useState(false),
    [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController(),
      get = <T,>(path: string) =>
        request<T>(path, "GET", undefined, controller.signal);
    fail(false);
    Promise.all([
      get<Clothes[]>("clothes"),
      get<Outfit[]>("outfits"),
      get<Wear[]>("wears"),
    ])
      .then(([clothes, outfits, wears]) => {
        setClothes(clothes);
        setOutfits(outfits);
        setWears(wears);
        setLook(
          loadDraft(clothes) ??
            wears.find((x) => x.worn_on === day()) ??
            emptyLook,
        );
      })
      .catch(() => {
        if (!controller.signal.aborted) fail(true);
      });
    return () => controller.abort();
  }, [attempt]);

  // 켜 둔 채 자정이 지나도 다시 볼 때 오늘 날짜로 바꾼다
  useEffect(() => {
    const refresh = () => setToday(day());
    document.addEventListener("visibilitychange", refresh);
    window.addEventListener("focus", refresh);
    return () => {
      document.removeEventListener("visibilitychange", refresh);
      window.removeEventListener("focus", refresh);
    };
  }, []);

  // 날짜, 옷, 착용 기록이 바뀌면 추천도 달라진다
  useEffect(() => setTips(null), [today, clothes, wears]);

  function change(next: Look) {
    setLook(next);
    // 코디에서 빠진 옷은 고정도 풀린다
    setPins((ids) => ids.filter((id) => Object.values(next).includes(id)));
    setError(null);
    remember(draftKey, JSON.stringify(next));
  }
  const replace = (next: Clothes) =>
    setClothes((all) => all!.map((x) => (x.id === next.id ? next : x)));
  // 배경은 올린 뒤에 따로 빠진다. 끝나면 바꿔 보여 주고, 안 되면 원본을 그대로 둔다
  async function waitForCutout({ id, photo }: Clothes) {
    for (let i = 0; i < 10; i++) {
      await new Promise((resolve) => setTimeout(resolve, 2000));
      const all = await request<Clothes[]>("clothes").catch(() => []);
      const cutout = all.find((x) => x.id === id && x.photo === photo)?.cutout;
      if (cutout)
        return setClothes((now) =>
          now!.map((x) =>
            x.id === id && x.photo === photo ? { ...x, cutout } : x,
          ),
        );
    }
  }
  // 서버가 성공이라고 답한 뒤에만 화면을 바꾼다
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

  const saved = outfits.find((x) => sameLook(x, look));
  const wornOn = (date: string) => wears.find((x) => x.worn_on === date);
  const wornToday = wornOn(today);

  function wear() {
    const date = day(),
      current = wornOn(date);
    setToday(date);
    const others = wears.filter((x) => x.worn_on !== date);
    if (current && sameLook(current, look))
      return run(async () => {
        await request("wears/" + date, "DELETE");
        setWears(others);
      });
    if (current && !confirm("오늘 기록한 코디를 교체할까요?")) return;
    return run(async () => {
      const next = await request<Wear>("wears/" + date, "PUT", look);
      setWears([next, ...others]);
    });
  }
  const suggest = (target = occasion) =>
    run(async () => {
      const params = new URLSearchParams(target ? { occasion: target } : {});
      for (const { key } of slots)
        if (pins.includes(look[key]!)) params.set(key, String(look[key]));
      const query = params.toString();
      const all =
        tips?.query === query && tips.looks.length
          ? tips.looks
          : await request<Look[]>("recommendations?" + query);
      const [next, ...looks] = all.filter((x) => !sameLook(x, look));
      if (!next)
        throw new Error(
          "추천할 수 있는 다른 코디가 없어요." +
            (pins.length ? " 고정한 옷을 풀어 보세요." : ""),
        );
      change(next);
      setTip(next);
      setTips({ query, looks });
      setSource(null);
    });
  // 상황을 고르면 바로 추천한다. 켜진 것을 다시 누르면 꺼지기만 한다
  function pickOccasion(next: Occasion | null) {
    setOccasion(next);
    remember(occasionKey, next);
    if (next) suggest(next);
  }
  const save = () =>
    run(async () => {
      const next = await request<Outfit>("outfits", "POST", look);
      setOutfits([next, ...outfits.filter((x) => x.id !== next.id)]);
      setSource(next.id);
    });
  const update = () =>
    run(async () => {
      const next = await request<Outfit>("outfits/" + source, "PUT", look);
      setOutfits(outfits.map((x) => (x.id === next.id ? next : x)));
    });
  const remove = () =>
    run(async () => {
      await request("outfits/" + saved!.id, "DELETE");
      setOutfits(outfits.filter((x) => x.id !== saved!.id));
      setSource(null);
    });

  return (
    <>
      <header>
        <button
          className="logo"
          aria-label="FITFOLIO 홈으로"
          onClick={() => open("home")}
        >
          <strong>FITFOLIO</strong>
        </button>
        <nav aria-label="주요 메뉴">
          {pages.map(({ key, name, Icon }) => (
            <button
              key={key}
              className={page === key ? "active" : ""}
              aria-current={page === key ? "page" : undefined}
              onClick={() => open(key)}
            >
              <Icon aria-hidden="true" />
              {name}
            </button>
          ))}
        </nav>
      </header>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {failed ? (
        <div className="error" role="alert">
          <p>
            옷을 불러오지 못했어요. API와 DB 컨테이너가 켜져 있는지 확인해
            주세요.
          </p>
          <button className="gray" onClick={() => retry(attempt + 1)}>
            다시 시도
          </button>
        </div>
      ) : !clothes ? (
        <p role="status">옷을 불러오는 중이에요.</p>
      ) : page === "closet" ? (
        <Closet
          clothes={clothes}
          onSleeve={async (id, sleeve) =>
            replace(
              await request<Clothes>("clothes/" + id, "PATCH", { sleeve }),
            )
          }
          onWarmth={async (id, warmth) =>
            replace(
              await request<Clothes>("clothes/" + id, "PATCH", { warmth }),
            )
          }
          onCutout={async (id, use_cutout) =>
            replace(
              await request<Clothes>("clothes/" + id, "PATCH", { use_cutout }),
            )
          }
          onRename={async (id, short_name) =>
            replace(
              await request<Clothes>("clothes/" + id, "PATCH", { short_name }),
            )
          }
          onRetire={async (id, retire) => {
            replace(
              await request<Clothes>("clothes/" + id, "PATCH", {
                retired_on: retire ? day() : null,
              }),
            );
            setPins((ids) => ids.filter((x) => x !== id));
          }}
          onPhoto={async (id, file) => {
            const next = await request<Clothes>(
              "clothes/" + id + "/photo",
              "PUT",
              await shrinkPhoto(file),
            );
            replace(next);
            waitForCutout(next);
          }}
        />
      ) : page === "records" ? (
        <Records
          clothes={clothes}
          outfits={outfits}
          wears={wears}
          onOpen={(next, id) => {
            const { outer_id, inner_id, top_id, bottom_id, shoes_id } = next;
            change({ outer_id, inner_id, top_id, bottom_id, shoes_id });
            setSource(id);
            setPins([]);
            open("home");
          }}
        />
      ) : (
        <Home
          clothes={clothes}
          look={look}
          today={today}
          worn={!!wornToday && sameLook(wornToday, look)}
          saved={!!saved}
          editing={!saved && outfits.some((x) => x.id === source)}
          suggested={!!tip && sameLook(tip, look)}
          busy={busy}
          occasion={occasion}
          onOccasion={pickOccasion}
          pins={pins}
          onPin={(id) =>
            setPins(
              pins.includes(id) ? pins.filter((x) => x !== id) : [...pins, id],
            )
          }
          onSuggest={() => suggest()}
          onPalettes={() => setTips(null)}
          onPick={(slot, id) =>
            change(wearItem(look, slots[slot].key, id, clothes))
          }
          onWear={wear}
          onSave={save}
          onChange={update}
          onRemove={remove}
        />
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
