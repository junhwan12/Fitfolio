export const sleeves = ["민소매", "반팔", "긴팔"] as const;
export type Sleeve = (typeof sleeves)[number];
export type Clothes = {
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
  sleeve: Sleeve | null;
};
// 각 자리의 clothes.id. 아직 고르지 않은 자리는 null이다
export type Look = Record<(typeof slots)[number]["key"], number | null>;
export type Outfit = Look & { id: number };
export type Wear = Look & { worn_on: string };

export const slots = [
  { key: "outer_id", type: "아우터", name: "아우터" },
  { key: "inner_id", type: "아우터", name: "안쪽 아우터" },
  { key: "top_id", type: "상의", name: "상의" },
  { key: "bottom_id", type: "하의", name: "하의" },
  { key: "shoes_id", type: "신발", name: "신발" },
] as const;

export const emptyLook: Look = {
  outer_id: null,
  inner_id: null,
  top_id: null,
  bottom_id: null,
  shoes_id: null,
};
export const sameLook = (a: Look, b: Look) =>
  slots.every(({ key }) => a[key] === b[key]);
// 아우터는 없어도 된다
export const isComplete = (look: Look) =>
  slots.every(({ key, type }) => type === "아우터" || look[key] !== null);

// 한 자리의 옷을 바꾼다. 안쪽 아우터만 남거나 같은 옷을 두 번 입지 않게 한다
export function wearItem(look: Look, key: keyof Look, id: number | null): Look {
  const next = { ...look, [key]: id };
  // 안쪽에 입은 옷을 바깥 자리로 고르면 서로 바꾼다
  if (key === "outer_id" && id !== null && id === look.inner_id)
    next.inner_id = look.outer_id;
  if (next.outer_id === null)
    return { ...next, outer_id: next.inner_id, inner_id: null };
  return next;
}

export async function request<T>(
  path: string,
  method = "GET",
  body?: object,
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch("/api/" + path, {
    method,
    signal,
    headers: body && { "content-type": "application/json" },
    body: body && JSON.stringify(body),
  });
  if (!response.ok) {
    const detail = (await response.json().catch(() => null))?.detail;
    throw new Error(
      typeof detail === "string"
        ? detail
        : "처리하지 못했어요. API와 DB 컨테이너가 켜져 있는지 확인해 주세요.",
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
}
