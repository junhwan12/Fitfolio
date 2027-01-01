import { useState } from "react";
import type { Clothes } from "./api";

// 이름은 사진을 감싼 버튼이나 제목이 알려 주므로 alt를 비운다
export function Photo({ item }: { item: Clothes }) {
  const [failed, fail] = useState<string | null>(null);
  const broken = item.photo !== null && failed === item.photo;
  return (
    <span className="photo">
      {item.photo && !broken ? (
        <img
          src={"/api/photos/" + item.photo}
          alt=""
          loading="lazy"
          onError={() => fail(item.photo)}
        />
      ) : (
        <span>{broken ? "사진을 불러오지 못했어요" : "사진 없음"}</span>
      )}
    </span>
  );
}
