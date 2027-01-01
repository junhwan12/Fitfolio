import os
from pathlib import Path
from typing import Literal

import psycopg
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from pydantic import BaseModel

PHOTO_DIR = Path("/photos")

app = FastAPI(title="FITFOLIO API")
app.mount("/api/photos", StaticFiles(directory=PHOTO_DIR, check_dir=False))

ClothesType = Literal["아우터", "상의", "하의", "신발", "잡화"]


class Clothes(BaseModel):
    id: int
    type: ClothesType
    category: str
    fit: str | None
    color: str
    name: str
    brand: str | None
    size: str | None
    price: int | None
    photo: str | None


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


@app.get("/api/clothes")
def list_clothes(type: ClothesType | None = None) -> list[Clothes]:
    """보유한 옷 목록. type을 주면 그 종류만 돌려준다.

    사진은 /api/photos/{photo}에서 받는다.
    """
    with connect() as db:
        # 값을 SQL 문장에 직접 붙이지 않고 따로 넘겨 SQL 삽입 공격을 막는다
        return db.execute(
            """
            SELECT id, type, category, fit, color, name, brand, size, price, photo
            FROM clothes
            WHERE %(type)s::text IS NULL OR type = %(type)s
            ORDER BY type, category, name, id
            """,
            {"type": type},
        ).fetchall()
