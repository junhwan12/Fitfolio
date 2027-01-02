export const sleeves = ["민소매", "반팔", "긴팔"] as const;
export type Sleeve = (typeof sleeves)[number];
// 두께는 DB에 1부터 3으로 저장한다
export const warmths = ["얇음", "보통", "두꺼움"] as const;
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
  /** 1 얇음, 2 보통, 3 두꺼움. 신발과 잡화는 null */
  warmth: number | null;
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

export type TryOn = {
  id: number;
  status: "waiting" | "working" | "done" | "failed";
  /** 다시 만드는 동안에는 이전 사진이 남아 있다 */
  photo: string | null;
};

export const occasions = ["출근", "주말", "데이트"] as const;
export type Occasion = (typeof occasions)[number];

export type Palette = {
  colors: [string, string];
  /** 가진 상의와 하의로 만들 수 있는 가짓수 */
  count: number;
  liked: boolean;
};

export type Weather = {
  date: string;
  low: number;
  high: number;
  advice: string;
  rain: number;
  rain_type: "비" | "눈" | null;
  /** 지금부터 24시간 */
  hours: {
    hour: number;
    temperature: number;
    sky: string;
    rain: number;
    is_day: boolean;
  }[];
};

export const slots = [
  { key: "outer_id", types: ["아우터"], name: "아우터", optional: true },
  // 아우터 안에 겹친 아우터나, 상의 위에 걸친 상의
  { key: "inner_id", types: ["상의", "아우터"], name: "겹친 옷", optional: true },
  { key: "top_id", types: ["상의"], name: "상의", optional: false },
  { key: "bottom_id", types: ["하의"], name: "하의", optional: false },
  { key: "shoes_id", types: ["신발"], name: "신발", optional: false },
] as const;
export const fits = (slot: (typeof slots)[number], item: Clothes) =>
  (slot.types as readonly string[]).includes(item.type);

export const emptyLook: Look = {
  outer_id: null,
  inner_id: null,
  top_id: null,
  bottom_id: null,
  shoes_id: null,
};
export const sameLook = (a: Look, b: Look) =>
  slots.every(({ key }) => a[key] === b[key]);
export const isComplete = (look: Look) =>
  slots.every(({ key, optional }) => optional || look[key] !== null);

// 한 자리의 옷을 바꾼다. 같은 옷을 두 번 입거나 겹친 아우터만 남지 않게 한다
export function wearItem(
  look: Look,
  key: keyof Look,
  id: number | null,
  clothes: Clothes[],
): Look {
  const next = { ...look, [key]: id };
  // 겹친 옷을 아우터나 상의 자리로 고르면 서로 바꾼다
  if (key !== "inner_id" && id !== null && id === look.inner_id)
    next.inner_id = look[key];
  const inner = clothes.find((x) => x.id === next.inner_id);
  if (next.outer_id === null && inner?.type === "아우터")
    return { ...next, outer_id: inner.id, inner_id: null };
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
