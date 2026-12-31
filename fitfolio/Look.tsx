import type { Body } from "./body";
import { labels, names, outers, pants, photo } from "./clothes";

// 키에 대한 목 옆점 높이의 근사 비율. 상의 총장은 이 지점부터 잰다
const NECK = 0.845;
const cm = (v: number) => Math.abs(Math.round(v)) + "cm";

function fitNotes(look: number[], body: Body) {
  const outer = outers[look[0]],
    bottom = pants[look[2] - 6];
  // 바지의 안쪽 길이(총장 - 밑위)와 다리 안쪽 길이의 차이
  const gap = body.inseam - (bottom.length - bottom.rise),
    hem = body.height * NECK - outer.length - body.inseam,
    ease = outer.chest * 2 - body.chest;
  return [
    {
      name: "바지 기장",
      text:
        gap < 1
          ? `바닥에 닿고 약 ${cm(gap)} 남음`
          : `바닥에서 약 ${cm(gap)} 위`,
    },
    {
      name: "아우터 기장",
      text:
        Math.abs(hem) < 1
          ? "가랑이와 같은 높이"
          : `가랑이보다 약 ${cm(hem)} ${hem > 0 ? "위" : "아래"}`,
    },
    {
      name: "아우터 가슴",
      text:
        ease < 0 ? `가슴둘레보다 약 ${cm(ease)} 작음` : `둘레 여유 약 ${cm(ease)}`,
    },
  ];
}

export function Look({
  look,
  body,
  sample,
  onPick,
  onEdit,
}: {
  look: number[];
  body: Body;
  sample: boolean;
  onPick: (slot: number) => void;
  onEdit: () => void;
}) {
  return (
    <div>
      <div className="look">
        {look.map((n, slot) => (
          <button
            key={slot}
            id={"slot-" + slot}
            aria-haspopup="dialog"
            aria-label={`${labels[slot]} ${names[n]} 교체`}
            onClick={() => onPick(slot)}
          >
            {photo(n)}
          </button>
        ))}
      </div>
      <div className="fit">
        <dl>
          {fitNotes(look, body).map(({ name, text }) => (
            <div key={name}>
              <dt>{name}</dt>
              <dd>{text}</dd>
            </div>
          ))}
        </dl>
        <p>
          {sample ? "예시 체형과 " : "내 치수와 "}옷의 예시 치수로 계산한
          근사값이에요. 기장은 맨발 기준이에요.
        </p>
        <button
          id="edit-body"
          className="gray"
          aria-haspopup="dialog"
          onClick={onEdit}
        >
          {sample ? "내 치수 입력" : "내 치수 수정"}
        </button>
      </div>
    </div>
  );
}
