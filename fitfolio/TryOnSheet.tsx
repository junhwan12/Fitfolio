import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import { request, slots, type Look, type TryOn } from "./api";

const notices = {
  waiting:
    "차례를 기다리고 있어요. 오래 걸리면 PC에서 입어보기 프로그램이 켜져 있는지 확인해 주세요.",
  working: "만들고 있어요. 창을 닫아도 계속 만들어요.",
  done: "AI가 만든 참고용 사진이에요. 실제 길이와 핏은 다를 수 있어요.",
  failed:
    "만들지 못했어요. PC의 입어보기 프로그램에 나온 내용을 확인해 주세요.",
};

// 지금 코디를 입은 사진. 눌렀을 때만 만든다. 열릴 때만 렌더링한다
export function TryOnSheet({
  look,
  onClose,
}: {
  look: Look;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null),
    // undefined는 아직 불러오지 않은 상태, null은 만든 적이 없는 코디
    [tryon, setTryon] = useState<TryOn | null>(),
    [busy, setBusy] = useState(false),
    [error, setError] = useState<string | null>(null);
  const making = tryon?.status === "waiting" || tryon?.status === "working";
  useEffect(() => {
    if (!ref.current!.open) ref.current!.showModal();
  }, []);
  // 만드는 동안에는 끝났는지 계속 확인한다
  useEffect(() => {
    const controller = new AbortController();
    const query = new URLSearchParams();
    for (const { key } of slots)
      if (look[key] !== null) query.set(key, String(look[key]));
    const load = () =>
      request<TryOn | null>(
        "tryons?" + query,
        "GET",
        undefined,
        controller.signal,
      )
        .then((next) => {
          setTryon(next);
          setError(null);
        })
        .catch(() => {
          if (!controller.signal.aborted)
            setError("불러오지 못했어요. 잠시 뒤 다시 열어 주세요.");
        });
    load();
    const timer = making ? setInterval(load, 3000) : undefined;
    return () => {
      controller.abort();
      clearInterval(timer);
    };
  }, [look, making]);
  async function ask() {
    setBusy(true);
    setError(null);
    try {
      setTryon(await request<TryOn>("tryons", "POST", look));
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
  const close = () => ref.current?.close();
  return (
    <dialog
      ref={ref}
      className="sheet"
      aria-labelledby="tryon-title"
      onClose={onClose}
      onClick={(e) => {
        if (e.target === e.currentTarget) close();
      }}
    >
      <div className="tryon">
        <div className="sheet-head">
          <h2 id="tryon-title">입어보기</h2>
          <button aria-label="닫기" onClick={close}>
            <X />
          </button>
        </div>
        {tryon?.photo && (
          <img
            src={"/api/photos/" + tryon.photo}
            alt="지금 코디를 입은 모델의 전신 사진"
          />
        )}
        {error && <p role="alert">{error}</p>}
        <p role="status">
          {tryon
            ? notices[tryon.status]
            : tryon === null
              ? "지금 코디를 입은 사진을 AI로 만들어요. 1~2분쯤 걸리고 ChatGPT 요금제의 사용 한도를 써요."
              : !error && "불러오는 중이에요."}
        </p>
        {tryon !== undefined && !making && (
          <button
            className={tryon ? "gray" : "blue"}
            disabled={busy}
            onClick={ask}
          >
            {tryon ? "다시 만들기" : "사진 만들기"}
          </button>
        )}
      </div>
    </dialog>
  );
}
