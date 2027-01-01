"""시트를 내려받은 xlsx에서 옷 사진을 꺼내 저장하고 clothes.photo에 연결한다.

사용법: podman exec -i fitfolio_api_1 python import_photos.py < ~/closet.xlsx
여러 번 실행해도 결과가 같다.
"""

import hashlib
import io
import re
import sys
import zipfile
from pathlib import PurePosixPath
from xml.etree import ElementTree

from clean_sheet import TABLES, clean, read_items
from main import PHOTO_DIR, connect

SHEET = "보유"
MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
DRAWING = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
IMAGE = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def links(book, path):
    """path 파일이 가리키는 다른 파일의 경로를 ID별로 돌려준다."""
    path = PurePosixPath(path)
    root = ElementTree.fromstring(book.read(f"{path.parent}/_rels/{path.name}.rels"))
    result = {}
    for link in root:
        target = link.get("Target")
        if link.get("TargetMode") != "External":
            parts = [] if target.startswith("/") else list(path.parent.parts)
            for part in target.strip("/").split("/"):
                parts.pop() if part == ".." else parts.append(part)
            result[link.get("Id")] = "/".join(parts)
    return result


def position(cell):
    letters, number = re.fullmatch(r"([A-Z]+)(\d+)", cell).groups()
    column = 0
    for letter in letters:
        column = column * 26 + ord(letter) - ord("A") + 1
    return int(number) - 1, column - 1


def read_rows(book, sheet_path):
    """시트의 글자를 CSV와 같은 모양의 행 목록으로 바꾼다."""
    strings = [
        "".join(text.text or "" for text in item.iter(MAIN + "t"))
        for item in ElementTree.fromstring(book.read("xl/sharedStrings.xml"))
    ]
    cells = {}
    for cell in ElementTree.fromstring(book.read(sheet_path)).iter(MAIN + "c"):
        value = cell.findtext(MAIN + "v")
        if value is None:
            continue
        if cell.get("t") == "s":
            value = strings[int(value)]
        elif re.fullmatch(r"\d+\.0+", value):
            value = value.split(".")[0]
        cells[position(cell.get("r"))] = value
    height = max(row for row, _ in cells) + 1
    width = max(column for _, column in cells) + 1
    return [[cells.get((r, c), "") for c in range(width)] for r in range(height)]


def read_photos(book, sheet_path, starts):
    """사진이 놓인 (시트 행 번호, 표 이름)별로 사진 내용을 돌려준다."""
    photos = {}
    for drawing_path in links(book, sheet_path).values():
        if not drawing_path.startswith("xl/drawings/drawing"):
            continue
        files = links(book, drawing_path)
        for anchor in ElementTree.fromstring(book.read(drawing_path)):
            image = anchor.find(f".//{IMAGE}blip")
            corner = anchor.find(DRAWING + "from")
            if image is None or corner is None:
                continue
            row = int(corner.findtext(DRAWING + "row")) + 1
            column = int(corner.findtext(DRAWING + "col"))
            tables = [table for table, start in zip(TABLES, starts) if start <= column]
            if tables:
                photos[row, tables[-1]] = book.read(files[image.get(REL + "embed")])
    return photos


def save(photo):
    if photo.startswith(b"\xff\xd8\xff"):
        extension = "jpg"
    elif photo.startswith(b"\x89PNG\r\n\x1a\n"):
        extension = "png"
    else:
        sys.exit("JPG나 PNG가 아닌 사진이 있습니다.")
    # 내용으로 이름을 지어 같은 사진은 한 번만 저장한다
    name = f"{hashlib.sha256(photo).hexdigest()[:16]}.{extension}"
    (PHOTO_DIR / name).write_bytes(photo)
    return name


def main():
    if not PHOTO_DIR.is_mount():
        sys.exit(f"{PHOTO_DIR}에 볼륨이 연결되지 않았습니다. compose.yaml을 확인하세요.")
    try:
        book = zipfile.ZipFile(io.BytesIO(sys.stdin.buffer.read()))
    except zipfile.BadZipFile:
        sys.exit("xlsx 파일이 아닙니다. '< 파일 경로'가 맞는지 확인하세요.")

    sheets = ElementTree.fromstring(book.read("xl/workbook.xml")).iter(MAIN + "sheet")
    sheet_id = next((s.get(REL + "id") for s in sheets if s.get("name") == SHEET), None)
    if not sheet_id:
        sys.exit(f"'{SHEET}' 탭을 찾을 수 없습니다.")
    sheet_path = links(book, "xl/workbook.xml")[sheet_id]
    rows = read_rows(book, sheet_path)
    starts = [i for i, name in enumerate(rows[1]) if name.strip() == "카테고리"]
    items = list(read_items(rows))
    photos = read_photos(book, sheet_path, starts)

    linked, without, unknown = 0, [], []
    with connect() as db:
        for line, table, item in items:
            photo = photos.get((line, table))
            name = save(photo) if photo else None
            # xlsx의 가격은 반올림 전 값이라 CSV와 다를 수 있어 비교하지 않는다
            for clothes in clean(line, table, item | {"가격": ""}):
                label = f"{clothes[4]} ({clothes[3]})"
                if not name:
                    without.append(label)
                    continue
                found = db.execute(
                    """
                    UPDATE clothes SET photo = %s
                    WHERE type = %s AND category = %s AND color = %s AND name = %s
                      AND size IS NOT DISTINCT FROM %s
                    """,
                    [name, clothes[0], clothes[1], clothes[3], clothes[4], clothes[6] or None],
                ).rowcount
                linked += found
                if not found:
                    unknown.append(label)

    print(f"사진 {len(photos)}장 → 옷 {linked}벌에 연결")
    for title, labels in [("사진이 없는 옷", without), ("DB에서 찾지 못한 옷", unknown)]:
        if labels:
            print(f"{title} {len(labels)}벌:", *labels, sep="\n  ")


if __name__ == "__main__":
    main()
