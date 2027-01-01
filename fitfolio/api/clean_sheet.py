"""시트의 '보유' 탭 CSV를 clothes 테이블에 넣을 CSV로 바꾼다.

사용법: python3 api/clean_sheet.py 원본.csv > 결과.csv
"""

import csv
import re
import sys
from collections import Counter

# 시트에는 표 네 개가 이 순서로 옆으로 붙어 있다. 마지막 표는 카테고리로 나눈다
TABLES = ["하의", "상의", "아우터", None]
TYPES = {
    "구두": "신발",
    "샌들/슬리퍼": "신발",
    "스니커즈": "신발",
    "운동화": "신발",
    "가방": "잡화",
    "벨트": "잡화",
    "넥타이": "잡화",
}
# 같은 뜻이거나 오타인 표기만 통일한다
SAME = {
    "카테고리": {"블레이져": "블레이저"},
    "FIT_MASTER": {"레귤려": "레귤러"},
    "색상": {"검은색": "블랙", "회색": "그레이", "보라": "바이올렛"},
    "브랜드": {"폼햄": "폴햄"},
    "사이즈": {"F": "FREE"},
}
REQUIRED = ["카테고리", "색상", "제품명"]


def read_items(rows):
    header = [cell.strip() for cell in rows[1]]
    starts = [i for i, name in enumerate(header) if name == "카테고리"]
    if len(starts) != len(TABLES):
        sys.exit(f"표가 {len(TABLES)}개여야 하는데 {len(starts)}개입니다. 시트 구조를 확인하세요.")
    for table, start, end in zip(TABLES, starts, starts[1:] + [len(header)]):
        for line, row in enumerate(rows[2:], start=3):
            item = {header[i]: row[i].strip() for i in range(start, end) if header[i]}
            if any(item.values()):
                yield line, table, item


def clean(line, table, item):
    for column, names in SAME.items():
        if column in item:
            item[column] = names.get(item[column], item[column])
    missing = [column for column in REQUIRED if not item[column]]
    if missing:
        sys.exit(f"시트 {line}행: {', '.join(missing)} 값이 비어 있습니다.")
    kind = table or TYPES.get(item["카테고리"])
    if not kind:
        sys.exit(f"시트 {line}행: '{item['카테고리']}'의 종류를 알 수 없습니다.")
    price = re.sub(r"[₩,\s]", "", item["가격"])
    if price and not re.fullmatch(r"[0-9]+", price):
        sys.exit(f"시트 {line}행: 가격을 숫자로 바꿀 수 없습니다.")
    # '화이트, 블랙'은 색상별로 한 벌씩 나눈다. '블랙:화이트'는 한 켤레의 배색이라 그대로 둔다
    for color in item["색상"].split(","):
        yield [
            kind,
            item["카테고리"],
            item.get("FIT_MASTER", ""),
            color.strip(),
            item["제품명"],
            item["브랜드"],
            item["사이즈"],
            price,
        ]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file))
    if len(rows) < 3:
        sys.exit("CSV에 옷이 없습니다.")
    items = list(read_items(rows))
    result = [row for item in items for row in clean(*item)]

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["type", "category", "fit", "color", "name", "brand", "size", "price"])
    writer.writerows(result)

    # 결과 파일과 섞이지 않도록 요약은 표준 오류로 출력한다
    print(f"시트 {len(items)}줄 → 옷 {len(result)}벌", file=sys.stderr)
    for kind, count in Counter(row[0] for row in result).items():
        print(f"  {kind}: {count}", file=sys.stderr)


if __name__ == "__main__":
    main()
