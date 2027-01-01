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
  const choices = groups.map(({ name, of }) => ({
    name,
    values: [...new Set(items.map(of))]
      .filter((x) => x !== null)
      .sort((a, b) => rank(a) - rank(b) || a.localeCompare(b)),
  }));
  function change(next: (string | null)[], button: HTMLElement) {
    pick(next);
    // 고르기 창에서는 목록만 스크롤되므로 거른 결과를 처음부터 보여준다
    button.closest("dialog")?.querySelector(".items")?.scrollTo(0, 0);
  }
  return (
    <>
      {/* 한 줄로 두고 넘치면 옆으로 민다 */}
      <div className="chips">
        <button
          aria-pressed={picked.every((x) => x === null)}
          onClick={(e) => change([null, null], e.currentTarget)}
        >
          전체 {items.length}
        </button>
        {choices.map(
          ({ name, values }, g) =>
            // 고를 것이 하나뿐이면 거를 필요가 없다
            values.length > 1 && (
              <div key={name} role="group" aria-label={name}>
                {values.map((value) => {
                  const on = picked[g] === value;
                  const count = matching(
                    picked.map((x, i) => (i === g ? value : x)),
                  ).length;
                  return (
                    <button
                      key={value}
                      aria-pressed={on}
                      disabled={!on && count === 0}
                      onClick={(e) =>
                        // 켜진 단추를 다시 누르면 꺼진다
                        change(
                          picked.map((x, i) =>
                            i === g ? (on ? null : value) : x,
                          ),
                          e.currentTarget,
                        )
                      }
                    >
                      {value} {count}
                    </button>
                  );
                })}
              </div>
            ),
        )}
      </div>
      {shown.length === 0 && <p role="status">조건에 맞는 옷이 없어요.</p>}
      {children(shown)}
    </>
  );
}
