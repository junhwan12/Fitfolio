"""API와 DB 규칙 시험. 빈 DB에 db/*.sql을 차례로 적용하고 시작한다.

옷이 있는 DB에서는 첫 CREATE TABLE이 실패해 아무것도 바꾸지 않고 멈춘다.
날씨 서비스에는 접속하지 않고 가짜 예보를 쓴다.
"""

import io
import json
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

import main
import weather

api = TestClient(main.app)
CLOTHES = {
    "padding": ("아우터", "패딩·다운"),
    "jacket": ("아우터", "재킷"),
    "shirt": ("상의", "셔츠"),
    "tee": ("상의", "티셔츠"),
    "pants": ("하의", "데님 팬츠"),
    "shoes": ("신발", "스니커즈"),
    "belt": ("잡화", "벨트"),
}


@pytest.fixture(scope="session")
def ids() -> dict[str, int]:
    with main.connect() as db:
        for file in sorted((Path(__file__).parent.parent / "db").glob("*.sql")):
            db.execute(file.read_text(encoding="utf-8"))
        return {
            name: db.execute(
                "INSERT INTO clothes (type, category, color, name) VALUES (%s, %s, '블랙', %s) RETURNING id",
                [type, category, name],
            ).fetchone()["id"]
            for name, (type, category) in CLOTHES.items()
        }


@pytest.fixture(autouse=True)
def clean(ids):
    """시험마다 코디와 착용 기록을 비운다."""
    with main.connect() as db:
        db.execute("DELETE FROM outfits")
        db.execute("DELETE FROM wear_items")
        db.execute("DELETE FROM tryons")


@pytest.fixture
def look(ids):
    """look(top="tee", inner="shirt")처럼 옷 이름으로 코디를 만든다."""

    def make(outer=None, inner=None, top="tee", bottom="pants", shoes="shoes"):
        names = {"outer": outer, "inner": inner, "top": top, "bottom": bottom, "shoes": shoes}
        return {f"{slot}_id": name and ids[name] for slot, name in names.items()}

    return make


# ---- 코디와 착용 기록


def test_save_same_outfit_once(look):
    first = api.post("/api/outfits", json=look(inner="shirt")).json()
    again = api.post("/api/outfits", json=look(inner="shirt")).json()
    other = api.post("/api/outfits", json=look()).json()
    assert first == again == {"id": first["id"], **look(inner="shirt")}
    assert [x["id"] for x in api.get("/api/outfits").json()] == [other["id"], first["id"]]


def test_change_and_delete_outfit(look):
    first = api.post("/api/outfits", json=look()).json()["id"]
    second = api.post("/api/outfits", json=look(outer="padding")).json()["id"]
    assert api.put(f"/api/outfits/{second}", json=look()).status_code == 409
    changed = api.put(f"/api/outfits/{second}", json=look(outer="padding", inner="jacket"))
    assert changed.json()["inner_id"] == look(inner="jacket")["inner_id"]
    assert api.put("/api/outfits/999999", json=look(outer="jacket")).status_code == 404
    assert api.delete(f"/api/outfits/{first}").status_code == 204
    assert [x["id"] for x in api.get("/api/outfits").json()] == [second]


def test_wear_replaces_whole_day(look):
    api.put("/api/wears/2027-01-02", json=look(outer="padding", inner="jacket"))
    api.put("/api/wears/2027-01-02", json=look())
    api.put("/api/wears/2027-01-01", json=look(inner="shirt"))
    assert api.get("/api/wears").json() == [
        {"worn_on": "2027-01-02", **look()},
        {"worn_on": "2027-01-01", **look(inner="shirt")},
    ]
    api.delete("/api/wears/2027-01-02")
    assert len(api.get("/api/wears").json()) == 1


def test_changing_outfit_keeps_wear(look):
    outfit = api.post("/api/outfits", json=look()).json()["id"]
    api.put("/api/wears/2027-01-02", json=look())
    api.put(f"/api/outfits/{outfit}", json=look(outer="padding"))
    api.delete(f"/api/outfits/{outfit}")
    assert api.get("/api/wears").json() == [{"worn_on": "2027-01-02", **look()}]


@pytest.mark.parametrize(
    "wrong",
    [
        {"inner": "jacket"},  # 아우터가 한 벌이면 아우터 자리에 입는다
        {"outer": "padding", "inner": "padding"},
        {"inner": "tee"},
        {"outer": "shirt"},
        {"top": "pants", "bottom": "tee"},
        {"shoes": "belt"},
        {"top": None},
    ],
)
def test_reject_wrong_look(look, wrong):
    assert api.post("/api/outfits", json=look(**wrong)).status_code == 422
    assert api.put("/api/wears/2027-01-02", json=look(**wrong)).status_code == 422
    assert api.get("/api/wears").json() == []


# ---- DB가 직접 지키는 규칙


@pytest.mark.parametrize(
    "rows",
    [
        [("top", "tee"), ("top", "shirt")],  # 같은 자리를 두 번
        [("top", "tee"), ("inner", "tee")],  # 같은 옷을 두 자리에
        [("hat", "tee")],  # 없는 자리
    ],
)
def test_db_rejects_wrong_wear(ids, rows):
    with pytest.raises(psycopg.errors.IntegrityError), main.connect() as db:
        for slot, name in rows:
            db.execute("INSERT INTO wear_items VALUES ('2027-01-02', %s, %s)", [slot, ids[name]])


def test_db_keeps_worn_clothes(ids, look):
    api.put("/api/wears/2027-01-02", json=look())
    with pytest.raises(psycopg.errors.ForeignKeyViolation), main.connect() as db:
        db.execute("DELETE FROM clothes WHERE id = %s", [ids["tee"]])


# ---- 옷


def test_change_clothes(ids):
    path = f"/api/clothes/{ids['shirt']}"
    assert api.patch(path, json={"warmth": 2}).json()["warmth"] == 2
    changed = api.patch(path, json={"short_name": " 셔츠 ", "sleeve": "긴팔"}).json()
    assert (changed["short_name"], changed["sleeve"], changed["warmth"]) == ("셔츠", "긴팔", 2)
    assert api.patch(path, json={"retired_on": "2027-01-02"}).json()["retired_on"] == "2027-01-02"
    assert api.patch(path, json={"retired_on": None}).json()["retired_on"] is None
    for wrong in ({}, {"warmth": 0}, {"warmth": 4}, {"short_name": " "}, {"sleeve": "7부"}):
        assert api.patch(path, json=wrong).status_code == 422
    assert api.patch("/api/clothes/999999", json={"warmth": 1}).status_code == 404


def test_list_clothes_by_type():
    assert len(api.get("/api/clothes").json()) == len(CLOTHES)
    assert {x["name"] for x in api.get("/api/clothes?type=아우터").json()} == {"padding", "jacket"}


def test_photo(ids, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "PHOTO_DIR", tmp_path)
    path = f"/api/clothes/{ids['tee']}/photo"
    photo = b"\xff\xd8\xff" + b"0" * 10
    saved = api.put(path, content=photo).json()
    assert (tmp_path / saved["photo"]).read_bytes() == photo
    assert api.put(path, content=b"<svg/>").status_code == 415
    assert api.put(path, content=photo + b"0" * main.MAX_PHOTO_BYTES).status_code == 413
    assert len(list(tmp_path.iterdir())) == 1


# ---- 입어보기


def test_tryon(ids, look, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "PHOTO_DIR", tmp_path)
    with main.connect() as db:
        db.execute("UPDATE clothes SET photo = name || '.jpg', cutout = name || '-cut.webp'")
        db.execute("UPDATE clothes SET use_cutout = false WHERE name = 'pants'")
        db.execute("UPDATE clothes SET photo = NULL, cutout = NULL WHERE name = 'jacket'")

    def find():
        params = {key: id for key, id in look().items() if id}
        return api.get("/api/tryons", params=params).json()

    assert find() is None
    assert api.post("/api/tryons/next").json() is None
    assert "jacket" in api.post("/api/tryons", json=look(outer="jacket")).json()["detail"]

    asked = api.post("/api/tryons", json=look()).json()
    assert asked == {"id": asked["id"], "status": "waiting", "photo": None}
    job = api.post("/api/tryons/next").json()
    photos = {"top": "tee-cut.webp", "bottom": "pants.jpg", "shoes": "shoes-cut.webp"}
    assert job == {"id": asked["id"], "photos": photos}
    # 만드는 중에는 다시 부탁해도 한 번만 만든다
    assert api.post("/api/tryons", json=look()).json()["status"] == "working"
    assert api.post("/api/tryons/next").json() is None

    path = f"/api/tryons/{asked['id']}"
    assert api.put(f"{path}/photo", content=b"<svg/>").status_code == 415
    assert api.put(f"{path}/photo", content=b"\xff\xd8\xff0").status_code == 204
    done = find()
    assert done["status"] == "done" and (tmp_path / done["photo"]).exists()

    # 다시 만들다 실패해도 이전 사진은 남는다
    assert api.post("/api/tryons", json=look()).json() == done | {"status": "waiting"}
    api.post("/api/tryons/next")
    assert api.post(f"{path}/failed").status_code == 204
    assert find() == done | {"status": "failed"}


def test_stuck_tryon_starts_again(look):
    with main.connect() as db:
        db.execute("UPDATE clothes SET photo = 'a.jpg'")
    api.post("/api/tryons", json=look())
    first = api.post("/api/tryons/next").json()
    with main.connect() as db:
        db.execute("UPDATE tryons SET changed_at = now() - interval '11 minutes'")
    assert api.post("/api/tryons/next").json() == first


# ---- 색 조합


def test_palettes():
    def liked():
        return ["+".join(x["colors"]) for x in api.get("/api/palettes").json() if x["liked"]]

    # 시험용 옷은 모두 블랙이고 상의 두 벌, 하의 한 벌이다
    counts = {"+".join(x["colors"]): x["count"] for x in api.get("/api/palettes").json()}
    assert counts["black+black"] == 2 and sum(counts.values()) == 2
    path = "/api/palettes"
    assert api.put(path, json={"palettes": ["gray+black", "navy+gray"]}).status_code == 204
    assert liked() == ["gray+black", "navy+gray"]
    six = ["+".join(p) for p in main.PALETTES[:6]]
    for wrong in (six, ["pink+gold"]):
        assert api.put(path, json={"palettes": wrong}).status_code == 422
    assert liked() == ["gray+black", "navy+gray"]
    assert api.put(path, json={"palettes": []}).status_code == 204
    assert liked() == []


# ---- 날씨

DAY = date(2027, 1, 1)


def forecast(temperature, chance=0, code=0):
    """이틀치 시간별 예보. 값 대신 시각을 받는 함수를 넣을 수 있다."""
    hours = [datetime(2027, 1, 1) + timedelta(hours=i) for i in range(48)]

    def fill(value):
        return [value(hour) if callable(value) else value for hour in hours]

    return {
        "time": [hour.isoformat(timespec="minutes") for hour in hours],
        "temperature_2m": fill(temperature),
        "precipitation_probability": fill(chance),
        "weather_code": fill(code),
        "is_day": fill(lambda hour: int(7 <= hour.hour < 18)),
    }


@pytest.fixture
def clock(monkeypatch):
    """지금을 2027-01-01의 원하는 시각으로 바꾼다."""

    class Clock(datetime):
        hour_now = 12

        @classmethod
        def now(cls, tz=None):
            return datetime(2027, 1, 1, cls.hour_now, 59, tzinfo=tz)

    monkeypatch.setattr(weather, "datetime", Clock)
    monkeypatch.setattr(weather, "saved", {"at": 0.0, "hourly": None})
    return Clock


@pytest.mark.parametrize(
    ("cold", "hot", "advice"),
    [
        (0, 5, "패딩이 필요"),
        (1, 8, "두툼한 아우터"),
        (10, 15, "두툼한 아우터"),
        (11, 18, "가벼운 아우터를"),
        (16, 25, "낮에는 반팔"),
        (17, 24, "긴팔이나 셔츠"),
        (17, 25, "반팔이 좋아요"),
    ],
)
def test_advice(cold, hot, advice):
    assert advice in weather.advise(cold, hot)


def test_weather_uses_colder_hour():
    result = weather.summarize(forecast(lambda hour: -0.4 if hour.hour == 8 else 3.6), DAY)
    assert (result.leave, result.back, result.advice) == (0, 4, "패딩이 필요해요")


def test_rain_only_while_outside():
    def at(hour, code):
        return weather.summarize(forecast(5, lambda x: 80 if x.hour == hour else 0, code), DAY)

    assert at(15, 73).rain_type == "눈"
    assert at(15, 61).rain_type == "비"
    assert at(3, 61).rain_type is None


def test_weather_changes_to_tomorrow_at_23(clock):
    weather.saved.update(hourly=forecast(5), at=time.monotonic())
    clock.hour_now = 22
    assert weather.get_weather().date == DAY
    clock.hour_now = 23
    assert weather.get_weather().date == DAY + timedelta(days=1)


def test_recommendations(ids, clock):
    weather.saved.update(hourly=forecast(5), at=time.monotonic())
    looks = api.get("/api/recommendations").json()
    assert {x["bottom_id"] for x in looks} == {ids["pants"]}
    assert api.get("/api/recommendations?occasion=출근").status_code == 200
    assert api.get("/api/recommendations?occasion=등산").status_code == 422
    # 추천한 코디는 그대로 저장할 수 있다
    assert api.post("/api/outfits", json=looks[0]).status_code == 200
    kept = {"inner_id": ids["jacket"], "top_id": ids["tee"]}
    looks = api.get("/api/recommendations", params={"occasion": "주말"} | kept).json()
    assert looks and all(x | kept == x for x in looks)
    assert api.post("/api/outfits", json=looks[0]).status_code == 200


def test_next_24_hours(clock):
    hourly = forecast(lambda hour: hour.day, 30, lambda hour: 73 if hour.day == 2 else 2)
    hourly["temperature_2m"][14] = None  # 값이 빠진 시간
    weather.saved.update(hourly=hourly, at=time.monotonic())
    clock.hour_now = 13
    result = api.get("/api/weather").json()
    hours = result["hours"]
    assert [x["hour"] for x in hours] == [13, *range(15, 24), *range(13)]
    assert hours[0] == {"hour": 13, "temperature": 1, "sky": "구름 조금", "rain": 30, "is_day": True}
    assert hours[-1] == {"hour": 12, "temperature": 2, "sky": "눈", "rain": 30, "is_day": True}
    clock.hour_now = 23
    assert len(api.get("/api/weather").json()["hours"]) == 24


@pytest.mark.parametrize(
    ("code", "sky"), [(0, "맑음"), (3, "흐림"), (48, "안개"), (61, "비"), (80, "비"), (86, "눈"), (95, "뇌우")]
)
def test_sky(code, sky):
    assert weather.sky_of(code) == sky


def test_weather_service_down(clock, monkeypatch):
    def down(*args, **kwargs):
        raise TimeoutError

    monkeypatch.setattr(weather, "urlopen", down)
    assert api.get("/api/weather").status_code == 503
    assert api.get("/api/recommendations").status_code == 503

    body = json.dumps({"hourly": forecast(5)}).encode()
    monkeypatch.setattr(weather, "urlopen", lambda *args, **kwargs: io.BytesIO(body))
    assert api.get("/api/weather").json()["leave"] == 5

    # 오래된 예보라도 새로 받지 못하면 그대로 쓴다
    weather.saved["at"] -= weather.KEEP + 1
    monkeypatch.setattr(weather, "urlopen", down)
    assert api.get("/api/weather").json()["leave"] == 5
