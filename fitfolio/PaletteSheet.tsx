import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import { request, type Palette } from "./api";

const max = 5;
const colors: Record<string, { name: string; value: string }> = {
  black: { name: "블랙", value: "#1d1d1f" },
  white: { name: "화이트", value: "#ffffff" },
  gray: { name: "그레이", value: "#9a9da3" },
  navy: { name: "네이비", value: "#25304d" },
  beige: { name: "베이지", value: "#d9c7a5" },
  olive: { name: "올리브", value: "#6b6b47" },
  brown: { name: "브라운", value: "#7a543a" },
  blue: { name: "블루", value: "#5b7fb0" },
};
const nameOf = ([a, b]: Palette["colors"]) =>
  a === b ? "올" + colors[a].name : `${colors[a].name} + ${colors[b].name}`;

// 좋아하는 색 조합 고르기. 누를 때마다 저장한다. 열릴 때만 렌더링한다
export function PaletteSheet({
  onChange,
  onClose,
}: {
  onChange: () => void;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null),
    [palettes, setPalettes] = useState<Palette[] | null>(null),
    [busy, setBusy] = useState(false),
    [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (!ref.current!.open) ref.current!.showModal();
    const controller = new AbortController();
    request<Palette[]>("palettes", "GET", undefined, controller.signal)
      .then(setPalettes)
      .catch(() => {
        if (!controller.signal.aborted)
          setError("색 조합을 불러오지 못했어요. 잠시 뒤 다시 열어 주세요.");
      });
    return () => controller.abort();
  }, []);
  const close = () => ref.current?.close();
  const count = palettes?.filter((x) => x.liked).length ?? 0;
  async function toggle(picked: Palette) {
    if (busy) return;
    const next = palettes!.map((x) =>
      x === picked ? { ...x, liked: !x.liked } : x,
    );
    setBusy(true);
    setError(null);
    try {
      await request("palettes", "PUT", {
        palettes: next.filter((x) => x.liked).map((x) => x.colors.join("+")),
      });
      setPalettes(next);
      onChange();
    } catch {
      setError("저장하지 못했어요. 잠시 뒤 다시 시도해 주세요.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <dialog
      ref={ref}
      className="sheet"
      aria-labelledby="palette-title"
      onClose={onClose}
      onClick={(e) => {
        if (e.target === e.currentTarget) close();
      }}
    >
      <div>
        <div className="sheet-head">
          <h2 id="palette-title">
            좋아하는 색 조합 {count}/{max}
          </h2>
          <button aria-label="닫기" onClick={close}>
            <X />
          </button>
        </div>
        <p>
          상의와 하의의 색이에요. 고른 조합을 먼저 추천해요. 숫자는 내 옷으로
          만들 수 있는 가짓수예요.
        </p>
        {error && <p role="alert">{error}</p>}
        {!palettes && !error && <p role="status">불러오는 중이에요.</p>}
        <div className="palettes">
          {palettes?.map((x) => (
            <button
              key={x.colors.join()}
              aria-pressed={x.liked}
              disabled={!x.liked && (count >= max || x.count === 0)}
              onClick={() => toggle(x)}
            >
              <span aria-hidden="true">
                {x.colors.map((color, i) => (
                  <i key={i} style={{ background: colors[color].value }} />
                ))}
              </span>
              {nameOf(x.colors)}
              <small>{x.count}</small>
            </button>
          ))}
        </div>
      </div>
    </dialog>
  );
}
