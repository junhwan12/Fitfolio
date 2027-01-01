export const sleeves = ["민소매", "반팔", "긴팔"] as const;
export type Sleeve = (typeof sleeves)[number];
export type Clothes = {
  id: number;
  type: string;
  category: string;
  fit: string | null;
  color: string;
  /** 상품의 원래 이름 */
  name: string;
  /** 화면에 보이는 짧은 이름. 없으면 name을 쓴다 */
  short_name: string | null;
  /** 품번 */
  code: string | null;
  brand: string | null;
  size: string | null;
  price: number | null;
  photo: string | null;
  sleeve: Sleeve | null;
  /** 배경을 뺀 사진. 아직 만들지 않았으면 null */
  cutout: string | null;
  use_cutout: boolean;
  /** 더는 입지 않기로 한 날. 입는 옷은 null */
  retired_on: string | null;
};
export const nameOf = (item: Clothes) => item.short_name ?? item.name;
// 각 자리의 clothes.id. 아직 고르지 않은 자리는 null이다
export type Look = Record<(typeof slots)[number]["key"], number | null>;
export type Outfit = Look & { id: number };
export type Wear = Look & { worn_on: string };

export type Weather = {
  date: string;
  /** 나갈 때(7~9시)와 돌아올 때(19~22시)의 기온 */
  leave: number;
  back: number;
  advice: string;
  rain: number;
  rain_type: "비" | "눈" | null;
};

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
  body?: object | Blob,
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch("/api/" + path, {
    method,
    signal,
    headers: body && {
      "content-type": body instanceof Blob ? body.type : "application/json",
    },
    body: body instanceof Blob ? body : body && JSON.stringify(body),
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

// 사진을 긴 변 1200px 이하의 JPG로 바꾼다. 다시 그리면서 촬영 위치 같은 숨은 정보도 빠진다
export async function shrinkPhoto(file: File): Promise<Blob> {
  const image = await createImageBitmap(file).catch(() => {
    throw new Error("이 사진은 열 수 없어요. JPG나 PNG로 바꿔서 올려 주세요.");
  });
  const scale = Math.min(1, 1200 / Math.max(image.width, image.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(image.width * scale));
  canvas.height = Math.max(1, Math.round(image.height * scale));
  const draw = canvas.getContext("2d")!;
  draw.fillStyle = "white"; // JPG에는 투명이 없어 그대로 두면 검게 나온다
  draw.fillRect(0, 0, canvas.width, canvas.height);
  draw.drawImage(image, 0, 0, canvas.width, canvas.height);
  image.close();
  return new Promise((resolve, reject) =>
    canvas.toBlob(
      (blob) =>
        blob ? resolve(blob) : reject(new Error("사진을 바꾸지 못했어요.")),
      "image/jpeg",
      0.88,
    ),
  );
}
