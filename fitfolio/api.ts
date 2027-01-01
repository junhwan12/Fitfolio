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
// 네 자리의 clothes.id. 아직 고르지 않은 자리는 null이다
export type Look = Record<
  "outer_id" | "top_id" | "bottom_id" | "shoes_id",
  number | null
>;
export type Outfit = Look & { id: number };
export type Wear = Look & { worn_on: string };

export const slots = [
  { key: "outer_id", type: "아우터" },
  { key: "top_id", type: "상의" },
  { key: "bottom_id", type: "하의" },
  { key: "shoes_id", type: "신발" },
] as const;

export const emptyLook: Look = {
  outer_id: null,
  top_id: null,
  bottom_id: null,
  shoes_id: null,
};
export const sameLook = (a: Look, b: Look) =>
  slots.every(({ key }) => a[key] === b[key]);
// 아우터는 없어도 된다
export const isComplete = (look: Look) =>
  slots.every(({ key }) => key === "outer_id" || look[key] !== null);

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
