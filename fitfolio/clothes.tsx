export const names = [
  "올리브 헌팅 재킷",
  "블랙 봄버",
  "카멜 셔켓",
  "크림 케이블 니트",
  "네이비 맨투맨",
  "옥스퍼드 셔츠",
  "워싱 블랙진",
  "블루 데님",
  "베이지 치노",
  "스웨이드 모카신",
  "화이트 스니커즈",
  "블랙 로퍼",
];
export const labels = ["아우터", "상의", "하의", "신발"];

export function photo(n: number) {
  return (
    <span
      role="img"
      aria-label={names[n]}
      className={n > 8 ? "shoe" : "item"}
      style={{
        backgroundPosition:
          (n % 3) * 50 + "% " + (n > 8 ? 50 : Math.floor(n / 3) * 50) + "%",
      }}
    />
  );
}

// 화면 확인용 가상 치수(cm)다. 실제 옷은 등록 기능이 생기면 실측값을 사용한다
export const outers = [
  { length: 76, chest: 59 },
  { length: 67, chest: 60 },
  { length: 75, chest: 58 },
]; // 총장, 가슴단면
export const pants = [
  { length: 103, rise: 30 },
  { length: 105, rise: 31 },
  { length: 102, rise: 30 },
]; // 총장, 밑위
