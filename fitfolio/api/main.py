import hashlib
import os
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from pydantic import BaseModel, StringConstraints

from weather import Weather, get_weather

PHOTO_DIR = Path("/photos")
MAX_PHOTO_BYTES = 5 * 1024 * 1024

app = FastAPI(title="FITFOLIO API")
app.mount("/api/photos", StaticFiles(directory=PHOTO_DIR, check_dir=False))

ClothesType = Literal["아우터", "상의", "하의", "신발", "잡화"]
Sleeve = Literal["민소매", "반팔", "긴팔"]
ShortName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
CLOTHES_COLUMNS = """
    id, type, category, fit, color, name, short_name, code, brand, size, price,
    photo, sleeve, cutout, use_cutout, retired_on
"""


class Clothes(BaseModel):
    id: int
    type: ClothesType
    category: str
    fit: str | None
    color: str
    name: str
    short_name: str | None
    code: str | None
    brand: str | None
    size: str | None
    price: int | None
    photo: str | None
    sleeve: Sleeve | None
    cutout: str | None
    use_cutout: bool
    retired_on: date | None


class ClothesChange(BaseModel):
    """보낸 항목만 고친다."""

    sleeve: Sleeve | None = None
    use_cutout: bool = True
    short_name: ShortName | None = None
    retired_on: date | None = None


class Look(BaseModel):
    """각 자리의 clothes.id. 아우터는 비울 수 있고, 한 벌 더 입으면 inner_id에 넣는다."""

    outer_id: int | None = None
    inner_id: int | None = None
    top_id: int
    bottom_id: int
    shoes_id: int


class Outfit(Look):
    id: int


class Wear(Look):
    worn_on: date


SLOTS = {
    "outer_id": "아우터",
    "inner_id": "아우터",
    "top_id": "상의",
    "bottom_id": "하의",
    "shoes_id": "신발",
}


def connect():
    # 'db'는 compose.yaml의 서비스 이름이다. 같은 Compose 네트워크에서만 접속된다
    return psycopg.connect(
        host="db",
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=os.environ["POSTGRES_DB"],
        connect_timeout=5,
        row_factory=dict_row,
    )


def save_photo(photo: bytes) -> str:
    """사진을 저장하고 파일 이름을 돌려준다. JPG나 PNG가 아니면 ValueError."""
    if photo.startswith(b"\xff\xd8\xff"):
        extension = "jpg"
    elif photo.startswith(b"\x89PNG\r\n\x1a\n"):
        extension = "png"
    else:
        raise ValueError("JPG나 PNG 사진만 올릴 수 있어요.")
    # 내용으로 이름을 지어 같은 사진은 한 번만 저장한다
    name = f"{hashlib.sha256(photo).hexdigest()[:16]}.{extension}"
    (PHOTO_DIR / name).write_bytes(photo)
    return name


async def read_photo(request: Request) -> bytes:
    """요청 본문을 읽는다. 너무 큰 파일은 다 받기 전에 멈춘다."""
    photo = bytearray()
    async for chunk in request.stream():
        photo += chunk
        if len(photo) > MAX_PHOTO_BYTES:
            raise HTTPException(413, "사진이 너무 커요. 5MB까지 올릴 수 있어요.")
    return bytes(photo)


@app.get("/api/clothes")
def list_clothes(type: ClothesType | None = None) -> list[Clothes]:
    """보유한 옷 목록. type을 주면 그 종류만 돌려준다.

    사진은 /api/photos/{photo}에서 받는다.
    """
    with connect() as db:
        # 값을 SQL 문장에 직접 붙이지 않고 따로 넘겨 SQL 삽입 공격을 막는다
        return db.execute(
            f"""
            SELECT {CLOTHES_COLUMNS}
            FROM clothes
            WHERE %(type)s::text IS NULL OR type = %(type)s
            ORDER BY type, category, name, id
            """,
            {"type": type},
        ).fetchall()


@app.patch("/api/clothes/{clothes_id}")
def change_clothes(clothes_id: int, change: ClothesChange) -> Clothes:
    """소매, 배경 제거 여부, 화면에 보이는 이름, 정리한 날을 고친다.

    옷을 정리하면 지우지 않고 날짜만 적는다. null을 보내면 옷장으로 되돌린다.
    """
    values = change.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(422, "바꿀 내용이 없어요.")
    # 열 이름은 ClothesChange에 정해 둔 것만 들어온다
    columns = ", ".join(f"{name} = %({name})s" for name in values)
    with connect() as db:
        clothes = db.execute(
            f"UPDATE clothes SET {columns} WHERE id = %(id)s RETURNING {CLOTHES_COLUMNS}",
            values | {"id": clothes_id},
        ).fetchone()
    if not clothes:
        raise HTTPException(404, "옷을 찾을 수 없어요.")
    return clothes


@app.put("/api/clothes/{clothes_id}/photo")
def change_photo(clothes_id: int, photo: Annotated[bytes, Depends(read_photo)]) -> Clothes:
    """옷 사진을 바꾼다. 본문에 사진 파일을 그대로 보낸다. 이전 파일은 지우지 않는다.

    배경을 뺀 사진은 이전 사진의 것이므로 연결을 끊는다.
    """
    with connect() as db:
        if not db.execute("SELECT 1 FROM clothes WHERE id = %s", [clothes_id]).fetchone():
            raise HTTPException(404, "옷을 찾을 수 없어요.")
        try:
            name = save_photo(photo)
        except ValueError as error:
            raise HTTPException(415, str(error))
        return db.execute(
            f"""
            UPDATE clothes SET photo = %s, cutout = NULL, use_cutout = true
            WHERE id = %s RETURNING {CLOTHES_COLUMNS}
            """,
            [name, clothes_id],
        ).fetchone()


def check_look(db, look: Look):
    """각 자리에 맞는 종류의 옷인지 확인한다. 외래 키는 옷이 있는지만 확인한다."""
    if look.inner_id is not None and look.outer_id in (None, look.inner_id):
        raise HTTPException(422, "안쪽 아우터는 다른 아우터와 함께 입어야 해요.")
    values = look.model_dump(include=set(SLOTS))
    rows = db.execute(
        "SELECT id, type FROM clothes WHERE id = ANY(%s)",
        [[value for value in values.values() if value is not None]],
    ).fetchall()
    types = {row["id"]: row["type"] for row in rows}
    for slot, value in values.items():
        if value is not None and types.get(value) != SLOTS[slot]:
            raise HTTPException(422, f"{SLOTS[slot]} 자리에 맞는 옷이 아니에요.")
    return values


@app.get("/api/weather")
def weather() -> Weather:
    """서울 날씨와 옷차림 안내. 날씨 서비스가 멈춰도 나머지 기능은 동작한다."""
    try:
        return get_weather()
    except (OSError, ValueError, KeyError):
        raise HTTPException(503, "날씨를 불러오지 못했어요.")


@app.get("/api/outfits")
def list_outfits() -> list[Outfit]:
    """저장한 코디. 최근에 저장한 것부터 돌려준다."""
    with connect() as db:
        return db.execute(
            "SELECT id, outer_id, inner_id, top_id, bottom_id, shoes_id FROM outfits ORDER BY id DESC"
        ).fetchall()


@app.post("/api/outfits")
def save_outfit(look: Look) -> Outfit:
    """코디를 저장한다. 이미 저장한 조합이면 기존 코디를 돌려준다."""
    with connect() as db:
        return db.execute(
            """
            INSERT INTO outfits (outer_id, inner_id, top_id, bottom_id, shoes_id)
            VALUES (%(outer_id)s, %(inner_id)s, %(top_id)s, %(bottom_id)s, %(shoes_id)s)
            ON CONFLICT (outer_id, inner_id, top_id, bottom_id, shoes_id)
            DO UPDATE SET top_id = excluded.top_id
            RETURNING id, outer_id, inner_id, top_id, bottom_id, shoes_id
            """,
            check_look(db, look),
        ).fetchone()


@app.put("/api/outfits/{outfit_id}")
def change_outfit(outfit_id: int, look: Look) -> Outfit:
    """저장한 코디의 옷을 바꾼다. 착용 기록은 바뀌지 않는다."""
    with connect() as db:
        try:
            outfit = db.execute(
                """
                UPDATE outfits SET outer_id = %(outer_id)s, inner_id = %(inner_id)s,
                    top_id = %(top_id)s, bottom_id = %(bottom_id)s, shoes_id = %(shoes_id)s
                WHERE id = %(id)s
                RETURNING id, outer_id, inner_id, top_id, bottom_id, shoes_id
                """,
                check_look(db, look) | {"id": outfit_id},
            ).fetchone()
        except psycopg.errors.UniqueViolation:
            raise HTTPException(409, "이미 저장한 코디예요.")
        if not outfit:
            raise HTTPException(404, "저장한 코디를 찾을 수 없어요.")
        return outfit


@app.delete("/api/outfits/{outfit_id}", status_code=204)
def delete_outfit(outfit_id: int) -> None:
    with connect() as db:
        db.execute("DELETE FROM outfits WHERE id = %s", [outfit_id])


@app.get("/api/wears")
def list_wears() -> list[Wear]:
    """착용 기록. 최근 날짜부터 돌려준다."""
    with connect() as db:
        return db.execute(
            """
            SELECT worn_on, outer_id, inner_id, top_id, bottom_id, shoes_id
            FROM wears ORDER BY worn_on DESC
            """
        ).fetchall()


@app.put("/api/wears/{worn_on}")
def wear(worn_on: date, look: Look) -> Wear:
    """그날 입은 옷을 기록한다. 하루에 하나이며 다시 기록하면 바뀐다."""
    with connect() as db:
        return db.execute(
            """
            INSERT INTO wears (worn_on, outer_id, inner_id, top_id, bottom_id, shoes_id)
            VALUES (%(worn_on)s, %(outer_id)s, %(inner_id)s,
                %(top_id)s, %(bottom_id)s, %(shoes_id)s)
            ON CONFLICT (worn_on) DO UPDATE SET
                outer_id = excluded.outer_id, inner_id = excluded.inner_id,
                top_id = excluded.top_id, bottom_id = excluded.bottom_id, shoes_id = excluded.shoes_id
            RETURNING worn_on, outer_id, inner_id, top_id, bottom_id, shoes_id
            """,
            check_look(db, look) | {"worn_on": worn_on},
        ).fetchone()


@app.delete("/api/wears/{worn_on}", status_code=204)
def cancel_wear(worn_on: date) -> None:
    with connect() as db:
        db.execute("DELETE FROM wears WHERE worn_on = %s", [worn_on])
