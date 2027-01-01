import { useState, type ReactNode } from "react";
import { sleeves, type Clothes } from "./api";

const groups = [
  { name: "소매", of: (x: Clothes) => x.sleeve },
  { name: "카테고리", of: (x: Clothes) => x.category },
];
const rank = (value: string) => (sleeves as readonly string[]).indexOf(value);

// 한 종류의 옷을 소매와 카테고리로 거른다. 종류가 바뀌면 key를 바꿔 초기화한다
export function ItemFilter({
  items,
  children,
}: {
  items: Clothes[];
  children: (shown: Clothes[]) => ReactNode;
}) {
  const [picked, pick] = useState<(string | null)[]>([null, null]);
  const matching = (values: (string | null)[]) =>
    items.filter((x) =>
      groups.every(({ of }, g) => !values[g] || of(x) === values[g]),
    );
  const shown = matching(picked);
  return (
    <>
      {groups.map(({ name, of }, g) => {
        const values = [...new Set(items.map(of))]
          .filter((x) => x !== null)
          .sort((a, b) => rank(a) - rank(b) || a.localeCompare(b));
        // 고를 것이 하나뿐이면 거를 필요가 없다
        if (values.length < 2) return null;
        return (
          <div key={name} className="filters sub" role="group" aria-label={name}>
            {[null, ...values].map((value) => {
              const next = picked.map((x, i) => (i === g ? value : x));
              return (
                <button
                  key={value}
                  aria-pressed={picked[g] === value}
                  onClick={() => pick(next)}
                >
                  {value ?? name + " 전체"} {matching(next).length}
                </button>
              );
            })}
          </div>
        );
      })}
      {shown.length === 0 && <p role="status">조건에 맞는 옷이 없어요.</p>}
      {children(shown)}
    </>
  );
}
