"""켜져 있는 동안 배경을 아직 빼지 않은 옷 사진을 찾아 배경을 빼고 clothes.cutout에 연결한다.

원본은 그대로 두고 새 파일을 만든다. 꺼져 있던 동안 올린 사진도 다시 켜면 처리한다.
"""

import os
import signal
import sys
import time
from pathlib import Path

import numpy
import psycopg
from PIL import Image
from rembg import new_session, remove
from scipy import ndimage

PHOTO_DIR = Path("/photos")
MODEL = "u2net"
WAIT = 3  # 새 사진을 확인하는 간격(초)


def drop_badges(alpha):
    """옷과 떨어져 있는 1+1 같은 배지를 지운다. 신발 두 짝은 크기가 비슷해 둘 다 남는다."""
    parts, count = ndimage.label(alpha > 40)
    sizes = ndimage.sum_labels(parts > 0, parts, range(count + 1)) / (parts > 0).sum()
    # 아주 작은 점은 옷의 흐린 부분일 수 있어 그대로 둔다
    badge = ((sizes > 0.005) & (sizes < 0.15))[parts]
    edge = ndimage.binary_dilation(badge, iterations=5) & (parts == 0)
    return numpy.where(badge | edge, 0, alpha).astype("uint8")


def find_box(alpha):
    rows, columns = numpy.where(alpha > 40)
    return int(columns.min()), int(rows.min()), int(columns.max()) + 1, int(rows.max()) + 1


def cut(photo, session):
    """배경을 빼고 옷만 남게 자른다. 옷까지 지워진 것 같으면 None."""
    with Image.open(photo) as image:
        image = image.convert("RGB")
    image.thumbnail((1200, 1200))
    result = remove(image, session=session)
    alpha = numpy.asarray(result.getchannel("A"))
    solid = (alpha > 40).sum()
    if not solid:
        return None
    left, top, right, bottom = find_box(alpha)
    filled = solid / ((right - left) * (bottom - top))
    visible = alpha > 10
    faded = (visible & (alpha < 200)).sum() / visible.sum()
    # 내 옷 사진 117장에서 정한 기준. 흰 옷은 흐려지거나 일부가 통째로 사라지기 쉽다
    if filled < 0.33 or faded > 0.3:
        return None
    alpha = drop_badges(alpha)
    result.putalpha(Image.fromarray(alpha))
    return result.crop(find_box(alpha))


def connect():
    return psycopg.connect(
        host="db",
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=os.environ["POSTGRES_DB"],
        connect_timeout=5,
        autocommit=True,  # 한 장씩 저장해 중간에 멈춰도 끝낸 것은 남는다
    )


def find_next(db, skipped):
    """배경을 빼지 않은 사진 하나. 없으면 None."""
    row = db.execute(
        """
        SELECT photo FROM clothes
        WHERE photo IS NOT NULL AND cutout IS NULL AND photo <> ALL(%s)
        ORDER BY id LIMIT 1
        """,
        [list(skipped)],
    ).fetchone()
    return row and row[0]


def work(db, session, skipped):
    while True:
        photo = find_next(db, skipped)
        if photo is None:
            time.sleep(WAIT)
            continue
        try:
            result = cut(PHOTO_DIR / photo, session)
        except OSError as error:
            print(f"{photo}: {error}", flush=True)
            result = None
        if result is None:
            skipped.add(photo)
            print(f"건너뜀 {photo}", flush=True)
            continue
        name = f"{Path(photo).stem}-cut.webp"
        result.save(PHOTO_DIR / name, quality=88)
        db.execute("UPDATE clothes SET cutout = %s WHERE photo = %s", [name, photo])
        print(f"완료 {photo}", flush=True)


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit())  # 끌 때 바로 멈춘다
    if not PHOTO_DIR.is_mount():
        raise SystemExit(f"{PHOTO_DIR}에 볼륨이 연결되지 않았습니다.")
    session = new_session(MODEL)
    skipped = set()  # 다시 켜기 전까지 같은 사진을 되풀이하지 않는다
    print("사진을 기다리는 중", flush=True)
    while True:
        try:
            with connect() as db:
                work(db, session, skipped)
        except psycopg.Error as error:
            # DB가 늦게 켜지거나 잠시 끊겨도 기다렸다가 이어서 한다
            print(f"DB를 기다리는 중: {error}", flush=True)
            time.sleep(WAIT)


if __name__ == "__main__":
    main()
