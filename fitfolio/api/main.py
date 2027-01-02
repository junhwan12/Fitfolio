import hashlib
import os
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field, StringConstraints

from recommend import MAX_LIKED, OCCASIONS, PALETTES, palette_of, recommend
from weather import Weather, get_weather

PHOTO_DIR = Path("/photos")
MAX_PHOTO_BYTES = 5 * 1024 * 1024

app = FastAPI(title="FITFOLIO API")
app.mount("/api/photos", StaticFiles(directory=PHOTO_DIR, check_dir=False))

ClothesType = Literal["아우터", "상의", "하의", "신발", "잡화"]
Sleeve = Literal["민소매", "반팔", "긴팔"]
Warmth = Literal[1, 2, 3]  # 얇음, 보통, 두꺼움
Occasion = Literal[*OCCASIONS]
ShortName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
CLOTHES_COLUMNS = """
    id, type, category, fit, color, name, short_name, code, brand, size, price,
    photo, sleeve, warmth, cutout, use_cutout, retired_on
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
    warmth: Warmth | None
    cutout: str | None
    use_cutout: bool
    retired_on: date | None


class ClothesChange(BaseModel):
    """보낸 항목만 고친다."""

    sleeve: Sleeve | None = None
    warmth: Warmth | None = None
    use_cutout: bool = True
    short_name: ShortName | None = None
    retired_on: date | None = None


class Look(BaseModel):
    """각 자리의 clothes.id. outer_id는 아우터, inner_id는 그 안에 겹친 아우터나 상의다."""

    outer_id: int | None = None
    inner_id: int | None = None
    top_id: int
    bottom_id: int
    shoes_id: int


class Outfit(Look):
    id: int


class Wear(Look):
    worn_on: date


class Wish(BaseModel):
    """추천받을 조건. 자리에 옷을 적으면 그 옷은 그대로 두고 나머지를 추천한다."""

    occasion: Occasion | None = None
    outer_id: int | None = None
    inner_id: int | None = None
    top_id: int | None = None
    bottom_id: int | None = None
    shoes_id: int | None = None


class TryOn(BaseModel):
    """코디를 입은 사진. 다시 만드는 동안에도 photo에는 이전 사진이 남아 있다."""

    id: int
    status: Literal["waiting", "working", "done", "failed"]
    photo: str | None


class TryOnJob(BaseModel):
    id: int
    photos: dict[str, str]  # {"top": 사진 파일 이름}


class Palette(BaseModel):
    colors: tuple[str, str]
    count: int  # 가진 상의와 하의로 만들 수 있는 가짓수
    liked: bool


class LikedPalettes(BaseModel):
    palettes: set[Literal[*("+".join(p) for p in PALETTES)]] = Field(max_length=MAX_LIKED)


# 자리마다 입을 수 있는 종류. DB의 slot 값과 같고, 화면과는 outer_id처럼 주고받는다
SLOTS = {
    "outer": ("아우터",),
    "inner": ("상의", "아우터"),
    "top": ("상의",),
    "bottom": ("하의",),
    "shoes": ("신발",),
}
# 옷마다 한 줄인 기록을 {"top_id": 35, ...} 하나로 모은다
LOOK = "jsonb_object_agg(slot || '_id', clothes_id) AS look"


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
    """소매, 두께, 배경 제거 여부, 화면에 보이는 이름, 정리한 날을 고친다.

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


def check_look(db, look: Look) -> dict[str, int]:
    """각 자리에 맞는 옷인지 확인하고 {자리: clothes.id}로 돌려준다. 비운 자리는 뺀다."""
    items = {
        slot: value for slot in SLOTS if (value := getattr(look, f"{slot}_id")) is not None
    }
    if len(set(items.values())) < len(items):
        raise HTTPException(422, "같은 옷을 두 자리에 입을 수 없어요.")
    rows = db.execute(
        "SELECT id, type FROM clothes WHERE id = ANY(%s)", [list(items.values())]
    ).fetchall()
    types = {row["id"]: row["type"] for row in rows}
    for slot, value in items.items():
        if types.get(value) not in SLOTS[slot]:
            raise HTTPException(422, f"{'나 '.join(SLOTS[slot])} 자리에 맞는 옷이 아니에요.")
    if "outer" not in items and types.get(items.get("inner")) == "아우터":
        raise HTTPException(422, "아우터가 한 벌이면 아우터 자리에 입어야 해요.")
    return items


def put_items(db, table: str, key: str, value, items: dict[str, int]):
    """한 코디나 하루의 옷을 통째로 바꾼다. table과 key는 코드에서만 정한다."""
    db.execute(f"DELETE FROM {table} WHERE {key} = %s", [value])
    db.cursor().executemany(
        f"INSERT INTO {table} ({key}, slot, clothes_id) VALUES (%s, %s, %s)",
        [(value, slot, clothes_id) for slot, clothes_id in items.items()],
    )


def find_same(db, name: Literal["outfit", "tryon"], items: dict[str, int]) -> int | None:
    """옷이 모두 같은 코디의 번호. 동시에 저장해도 겹치지 않게 끝날 때까지 표를 잠근다."""
    db.execute(f"LOCK TABLE {name}s IN SHARE ROW EXCLUSIVE MODE")
    row = db.execute(
        f"""
        SELECT {name}_id AS id FROM {name}_items
        GROUP BY {name}_id HAVING jsonb_object_agg(slot, clothes_id) = %s
        """,
        [Jsonb(items)],
    ).fetchone()
    return row and row["id"]


@app.get("/api/weather")
def weather() -> Weather:
    """서울 날씨와 옷차림 안내. 날씨 서비스가 멈춰도 나머지 기능은 동작한다."""
    try:
        return get_weather()
    except (OSError, ValueError, KeyError):
        raise HTTPException(503, "날씨를 불러오지 못했어요.")


@app.get("/api/recommendations")
def list_recommendations(wish: Annotated[Wish, Query()]) -> list[Look]:
    """날씨에 맞는 코디. 먼저 볼 것부터 돌려준다. 정리한 옷은 빼고 최근 입은 옷은 뒤로 미룬다."""
    forecast = weather()
    with connect() as db:
        clothes = db.execute(f"SELECT {CLOTHES_COLUMNS} FROM clothes ORDER BY id").fetchall()
        worn = db.execute(
            "SELECT clothes_id, max(worn_on) AS worn_on FROM wear_items GROUP BY clothes_id"
        ).fetchall()
        liked = read_liked(db)
    last = {row["clothes_id"]: row["worn_on"] for row in worn}
    keep = wish.model_dump(exclude={"occasion"}, exclude_none=True)
    looks = recommend(clothes, last, forecast, liked, wish.occasion, keep)
    return [Look(**look) for look in looks]


def read_liked(db) -> set[str]:
    return {row["palette"] for row in db.execute("SELECT palette FROM liked_palettes")}


@app.get("/api/palettes")
def list_palettes() -> list[Palette]:
    """고를 수 있는 색 조합."""
    with connect() as db:
        clothes = db.execute(
            "SELECT type, color FROM clothes WHERE type IN ('상의', '하의') AND retired_on IS NULL"
        ).fetchall()
        liked = read_liked(db)
    tops = [x for x in clothes if x["type"] == "상의"]
    bottoms = [x for x in clothes if x["type"] == "하의"]
    counts = Counter(palette_of(top, bottom) for top in tops for bottom in bottoms)
    return [
        Palette(colors=p, count=counts["+".join(p)], liked="+".join(p) in liked) for p in PALETTES
    ]


@app.put("/api/palettes", status_code=204)
def change_palettes(choice: LikedPalettes) -> None:
    """좋아하는 색 조합을 통째로 바꾼다. 추천에서 먼저 나온다."""
    with connect() as db:
        db.execute("LOCK TABLE liked_palettes IN SHARE ROW EXCLUSIVE MODE")
        db.execute("DELETE FROM liked_palettes")
        db.cursor().executemany(
            "INSERT INTO liked_palettes (palette) VALUES (%s)", [[x] for x in choice.palettes]
        )


@app.get("/api/outfits")
def list_outfits() -> list[Outfit]:
    """저장한 코디. 최근에 저장한 것부터 돌려준다."""
    with connect() as db:
        rows = db.execute(
            f"""
            SELECT outfit_id, {LOOK} FROM outfit_items
            GROUP BY outfit_id ORDER BY outfit_id DESC
            """
        ).fetchall()
    return [Outfit(id=row["outfit_id"], **row["look"]) for row in rows]


@app.post("/api/outfits")
def save_outfit(look: Look) -> Outfit:
    """코디를 저장한다. 이미 저장한 조합이면 기존 코디를 돌려준다."""
    with connect() as db:
        items = check_look(db, look)
        outfit_id = find_same(db, "outfit", items)
        if outfit_id is None:
            outfit_id = db.execute(
                "INSERT INTO outfits DEFAULT VALUES RETURNING id"
            ).fetchone()["id"]
            put_items(db, "outfit_items", "outfit_id", outfit_id, items)
    return Outfit(id=outfit_id, **look.model_dump())


@app.put("/api/outfits/{outfit_id}")
def change_outfit(outfit_id: int, look: Look) -> Outfit:
    """저장한 코디의 옷을 바꾼다. 착용 기록은 바뀌지 않는다."""
    with connect() as db:
        items = check_look(db, look)
        if find_same(db, "outfit", items) not in (None, outfit_id):
            raise HTTPException(409, "이미 저장한 코디예요.")
        if not db.execute("SELECT 1 FROM outfits WHERE id = %s", [outfit_id]).fetchone():
            raise HTTPException(404, "저장한 코디를 찾을 수 없어요.")
        put_items(db, "outfit_items", "outfit_id", outfit_id, items)
    return Outfit(id=outfit_id, **look.model_dump())


@app.delete("/api/outfits/{outfit_id}", status_code=204)
def delete_outfit(outfit_id: int) -> None:
    with connect() as db:
        db.execute("DELETE FROM outfits WHERE id = %s", [outfit_id])


@app.get("/api/wears")
def list_wears() -> list[Wear]:
    """착용 기록. 최근 날짜부터 돌려준다."""
    with connect() as db:
        rows = db.execute(
            f"SELECT worn_on, {LOOK} FROM wear_items GROUP BY worn_on ORDER BY worn_on DESC"
        ).fetchall()
    return [Wear(worn_on=row["worn_on"], **row["look"]) for row in rows]


@app.put("/api/wears/{worn_on}")
def wear(worn_on: date, look: Look) -> Wear:
    """그날 입은 옷을 기록한다. 하루에 하나이며 다시 기록하면 바뀐다."""
    with connect() as db:
        items = check_look(db, look)
        db.execute("LOCK TABLE wear_items IN SHARE ROW EXCLUSIVE MODE")
        put_items(db, "wear_items", "worn_on", worn_on, items)
    return Wear(worn_on=worn_on, **look.model_dump())


@app.delete("/api/wears/{worn_on}", status_code=204)
def cancel_wear(worn_on: date) -> None:
    with connect() as db:
        db.execute("DELETE FROM wear_items WHERE worn_on = %s", [worn_on])


@app.get("/api/tryons")
def find_tryon(look: Annotated[Look, Query()]) -> TryOn | None:
    """이 코디로 만든 착용 사진. 만든 적이 없으면 null."""
    with connect() as db:
        tryon_id = find_same(db, "tryon", check_look(db, look))
        return db.execute("SELECT id, status, photo FROM tryons WHERE id = %s", [tryon_id]).fetchone()


@app.post("/api/tryons")
def ask_tryon(look: Look) -> TryOn:
    """착용 사진을 부탁한다. 이미 기다리거나 만드는 중이면 그대로 두고, 끝났으면 다시 만든다."""
    with connect() as db:
        items = check_look(db, look)
        missing = db.execute(
            """
            SELECT coalesce(short_name, name) AS name FROM clothes
            WHERE id = ANY(%s) AND photo IS NULL
            """,
            [list(items.values())],
        ).fetchall()
        if missing:
            names = ", ".join(row["name"] for row in missing)
            raise HTTPException(422, f"사진이 없는 옷은 입어볼 수 없어요: {names}")
        tryon_id = find_same(db, "tryon", items)
        if tryon_id is None:
            tryon_id = db.execute("INSERT INTO tryons DEFAULT VALUES RETURNING id").fetchone()["id"]
            put_items(db, "tryon_items", "tryon_id", tryon_id, items)
        db.execute(
            """
            UPDATE tryons SET status = 'waiting', changed_at = now()
            WHERE id = %s AND status IN ('done', 'failed')
            """,
            [tryon_id],
        )
        return db.execute("SELECT id, status, photo FROM tryons WHERE id = %s", [tryon_id]).fetchone()


# 아래 세 개는 tryon/tryon.py가 쓴다


@app.post("/api/tryons/next")
def take_tryon() -> TryOnJob | None:
    """가장 오래 기다린 요청 하나를 맡는다. 10분 넘게 끝나지 않은 것은 멈춘 것으로 보고 다시 맡는다."""
    with connect() as db:
        row = db.execute(
            """
            UPDATE tryons SET status = 'working', changed_at = now()
            WHERE id = (
                SELECT id FROM tryons
                WHERE status = 'waiting'
                   OR (status = 'working' AND changed_at < now() - interval '10 minutes')
                ORDER BY changed_at LIMIT 1
                FOR UPDATE SKIP LOCKED
            )
            RETURNING id
            """
        ).fetchone()
        if not row:
            return None
        photos = db.execute(
            """
            SELECT slot, CASE WHEN use_cutout THEN coalesce(cutout, photo) ELSE photo END AS photo
            FROM tryon_items JOIN clothes ON clothes.id = clothes_id
            WHERE tryon_id = %s
            """,
            [row["id"]],
        ).fetchall()
    return TryOnJob(id=row["id"], photos={x["slot"]: x["photo"] for x in photos})


@app.put("/api/tryons/{tryon_id}/photo", status_code=204)
def finish_tryon(tryon_id: int, photo: Annotated[bytes, Depends(read_photo)]) -> None:
    try:
        name = save_photo(photo)
    except ValueError as error:
        raise HTTPException(415, str(error))
    with connect() as db:
        db.execute(
            "UPDATE tryons SET status = 'done', photo = %s, changed_at = now() WHERE id = %s",
            [name, tryon_id],
        )


@app.post("/api/tryons/{tryon_id}/failed", status_code=204)
def fail_tryon(tryon_id: int) -> None:
    with connect() as db:
        db.execute(
            "UPDATE tryons SET status = 'failed', changed_at = now() WHERE id = %s", [tryon_id]
        )
