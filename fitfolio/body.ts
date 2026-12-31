// 신체 치수(cm). 이 브라우저의 localStorage에만 저장한다
export const fields = [
  { key: "height", label: "키", min: 140, max: 210 },
  { key: "shoulder", label: "어깨너비", min: 32, max: 60 },
  { key: "chest", label: "가슴둘레", min: 70, max: 140 },
  { key: "waist", label: "허리둘레", min: 55, max: 140 },
  { key: "hip", label: "엉덩이둘레", min: 70, max: 140 },
  { key: "inseam", label: "다리 안쪽 길이", min: 60, max: 100 },
] as const;
export type Body = Record<(typeof fields)[number]["key"], number>;

export const sampleBody: Body = {
  height: 175,
  shoulder: 45,
  chest: 96,
  waist: 82,
  hip: 96,
  inseam: 79,
};
const storageKey = "fitfolio.body.v1";

function isBody(x: unknown): x is Body {
  return (
    typeof x === "object" &&
    x !== null &&
    fields.every(({ key, min, max }) => {
      const v = (x as Record<string, unknown>)[key];
      return typeof v === "number" && v >= min && v <= max;
    })
  );
}
export function loadBody(): Body | null {
  try {
    const data: unknown = JSON.parse(localStorage.getItem(storageKey) ?? "null");
    return isBody(data) ? data : null;
  } catch {
    return null;
  }
}
// 저장하지 못하면 false. null은 저장된 치수를 지운다
export function saveBody(body: Body | null) {
  try {
    if (body) localStorage.setItem(storageKey, JSON.stringify(body));
    else localStorage.removeItem(storageKey);
    return true;
  } catch {
    return false;
  }
}
