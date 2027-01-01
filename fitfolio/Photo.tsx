import { useState } from "react";
import type { Clothes } from "./api";

// 이름은 사진을 감싼 버튼이나 제목이 알려 주므로 alt를 비운다
export function Photo({ item }: { item: Clothes }) {
  const [failed, fail] = useState<string | null>(null);
  const cutout = item.use_cutout ? item.cutout : null;
  const file = cutout ?? item.photo;
  const broken = file !== null && failed === file;
  return (
    <span className={cutout && !broken ? "photo cutout" : "photo"}>
      {file && !broken ? (
        <img
          src={"/api/photos/" + file}
          alt=""
          loading="lazy"
          onError={() => fail(file)}
        />
      ) : (
        <span>{broken ? "사진을 불러오지 못했어요" : "사진 없음"}</span>
      )}
    </span>
  );
}
