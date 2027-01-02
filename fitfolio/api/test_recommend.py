"""추천 규칙 시험. DB와 날씨 서비스 없이 실행한다."""

from datetime import date, timedelta

import pytest

from recommend import color_of, palette_of, recommend
from weather import Weather

DAY = date(2027, 1, 2)


def clothes(*rows) -> list[dict]:
    """(종류, 카테고리, 이름, 색, 두께, 소매) 묶음으로 옷장을 만든다. id는 1부터다."""
    keys = ("type", "category", "name", "color", "warmth", "sleeve")
    return [
        dict(zip(keys, row, strict=True), id=i, short_name=None, retired_on=None)
        for i, row in enumerate(rows, 1)
    ]


CLOSET = clothes(
    ("아우터", "패딩·다운", "파카", "블랙", 3, None),
    ("아우터", "패딩·다운", "경량 패딩", "블랙", 2, None),
    ("아우터", "재킷", "바람막이", "블랙", 1, None),
    ("상의", "니트", "니트", "그레이", 3, "긴팔"),
    ("상의", "셔츠", "셔츠", "화이트", 2, "긴팔"),
    ("상의", "셔츠", "리넨 셔츠", "화이트", 1, "긴팔"),
    ("상의", "티셔츠", "반팔", "화이트", 1, "반팔"),
    ("상의", "티셔츠", "민소매", "화이트", 1, "민소매"),
    ("하의", "데님 팬츠", "청바지", "블루", 2, None),
    ("하의", "쇼츠", "반바지", "블랙", 1, None),
    ("신발", "스니커즈", "스니커즈", "화이트", None, None),
    ("신발", "샌들/슬리퍼", "슬리퍼", "블랙", None, None),
)


def sky(leave, high, rain_type=None, day=DAY) -> Weather:
    rain = 80 if rain_type else 0
    return Weather(
        date=day,
        leave=leave,
        back=leave,
        low=leave,
        high=high,
        advice="",
        rain=rain,
        rain_type=rain_type,
    )


def names(closet, weather, worn=None) -> set[str]:
    """추천에 한 번이라도 나온 옷의 이름."""
    by_id = {x["id"]: x["name"] for x in closet}
    looks = recommend(closet, worn or {}, weather)
    return {by_id[id] for look in looks for id in look.values() if id}


@pytest.mark.parametrize(
    ("leave", "high", "expected"),
    [
        (0, 5, {"파카", "니트", "셔츠", "청바지", "스니커즈"}),
        (3, 9, {"파카", "경량 패딩", "니트", "셔츠", "청바지", "스니커즈"}),
        (10, 15, {"경량 패딩", "니트", "셔츠", "청바지", "스니커즈"}),
        (11, 19, {"바람막이", "셔츠", "청바지", "스니커즈"}),
        (17, 24, {"셔츠", "리넨 셔츠", "청바지", "스니커즈"}),
        (16, 25, {"바람막이", "반팔", "청바지", "반바지", "스니커즈"}),
        (24, 29, {"반팔", "청바지", "반바지", "스니커즈", "슬리퍼"}),
        (26, 33, {"반팔", "민소매", "반바지", "스니커즈", "슬리퍼"}),
    ],
)
def test_clothes_for_temperature(leave, high, expected):
    assert names(CLOSET, sky(leave, high)) == expected


def test_no_sandals_in_rain():
    assert "슬리퍼" not in names(CLOSET, sky(24, 29, "비"))


def test_skip_retired():
    closet = [x | {"retired_on": DAY} if x["name"] == "니트" else x for x in CLOSET]
    assert "니트" not in names(closet, sky(0, 5))


def test_recently_worn_comes_later():
    knit = CLOSET[3]["id"]

    def first_top(worn):
        return recommend(CLOSET, worn, sky(0, 5))[0]["top_id"]

    # 니트와 셔츠 중 어제 입은 것은 처음에 나오지 않는다
    assert first_top({knit: DAY - timedelta(days=1)}) != knit
    assert first_top({CLOSET[4]["id"]: DAY - timedelta(days=1)}) == knit


def test_next_look_changes_top():
    first, second, *_ = recommend(CLOSET, {}, sky(0, 5))
    assert first["top_id"] != second["top_id"]


def test_only_one_strong_color():
    closet = clothes(
        ("상의", "티셔츠", "보라", "바이올렛", 1, "반팔"),
        ("하의", "데님 팬츠", "파랑", "블루", 1, None),
        ("하의", "데님 팬츠", "검정", "블랙", 1, None),
        ("신발", "스니커즈", "신발", "화이트", None, None),
    )
    assert recommend(closet, {}, sky(24, 29))[0]["bottom_id"] == 3


def test_training_pants_only_with_casual_clothes():
    closet = clothes(
        ("아우터", "패딩·다운", "파카", "블랙", 3, None),
        ("상의", "니트", "니트", "그레이", 3, "긴팔"),
        ("상의", "맨투맨·후드", "후드티", "그레이", 3, "긴팔"),
        ("하의", "트레이닝 팬츠", "스웨트 팬츠", "블랙", 2, None),
        ("하의", "데님 팬츠", "청바지", "블랙", 2, None),
        ("신발", "구두", "구두", "블랙", None, None),
        ("신발", "운동화", "운동화", "블랙", None, None),
    )
    looks = recommend(closet, {}, sky(0, 5))
    with_training = [x for x in looks if x["bottom_id"] == 4]
    assert [(x["top_id"], x["shoes_id"]) for x in with_training] == [(3, 7)]
    # 다른 옷이 없으면 어울리지 않아도 하나는 추천한다
    assert len(recommend([x for x in closet if x["id"] in {1, 2, 4, 6}], {}, sky(0, 5))) == 1


def test_clothes_for_occasion():
    closet = clothes(
        ("상의", "셔츠", "셔츠", "화이트", 1, "반팔"),
        ("상의", "티셔츠", "티셔츠", "화이트", 1, "반팔"),
        ("상의", "맨투맨·후드", "후드티", "화이트", 1, "반팔"),
        ("하의", "슬랙스·포멀 팬츠", "슬랙스", "블랙", 1, None),
        ("하의", "데님 팬츠", "청바지", "블랙", 1, None),
        ("하의", "쇼츠", "반바지", "블랙", 1, None),
        ("신발", "구두", "구두", "블랙", None, None),
        ("신발", "운동화", "운동화", "블랙", None, None),
    )

    def worn_for(occasion, closet=closet):
        by_id = {x["id"]: x["name"] for x in closet}
        looks = recommend(closet, {}, sky(24, 29), occasion=occasion)
        return {by_id[id] for look in looks for id in look.values() if id}

    assert worn_for("출근") == {"셔츠", "티셔츠", "후드티", "슬랙스", "청바지", "구두"}
    assert worn_for("데이트") == {"셔츠", "티셔츠", "슬랙스", "청바지", "구두"}
    assert worn_for("주말") == {"티셔츠", "후드티", "청바지", "반바지", "운동화"}
    # 맞는 신발이 없으면 가진 신발이라도 추천한다
    assert "운동화" in worn_for("출근", [x for x in closet if x["name"] != "구두"])


def test_keep_chosen_clothes():
    padding, light, _, knit, shirt, *_ = [x["id"] for x in CLOSET]
    short_sleeve, shorts = CLOSET[6]["id"], CLOSET[9]["id"]

    # 추운 날에도 고정한 옷은 그대로 두고 나머지는 날씨에 맞춘다
    looks = recommend(CLOSET, {}, sky(0, 5), occasion="출근", keep={"top_id": short_sleeve})
    assert {(x["outer_id"], x["top_id"]) for x in looks} == {(padding, short_sleeve)}
    looks = recommend(CLOSET, {}, sky(0, 5), keep={"top_id": knit, "bottom_id": shorts})
    assert {(x["top_id"], x["bottom_id"]) for x in looks} == {(knit, shorts)}

    # 겹친 옷은 다른 자리에 또 나오지 않는다
    looks = recommend(CLOSET, {}, sky(0, 5), keep={"inner_id": shirt})
    assert {(x["inner_id"], x["top_id"]) for x in looks} == {(shirt, knit)}
    # 아우터를 겹치면 더운 날에도 바깥 아우터가 있어야 한다
    looks = recommend(CLOSET, {}, sky(24, 29), keep={"inner_id": light})
    assert looks and all(x["outer_id"] not in (None, light) for x in looks)

    # 정리했거나 자리에 맞지 않는 옷
    assert recommend(CLOSET, {}, sky(0, 5), keep={"top_id": shorts}) == []
    closet = [x | {"retired_on": DAY} if x["id"] == shirt else x for x in CLOSET]
    for slot in ("inner_id", "top_id"):
        assert recommend(closet, {}, sky(0, 5), keep={slot: shirt}) == []


def test_liked_palette_comes_first():
    closet = clothes(
        *[("상의", "티셔츠", c, c, 1, "반팔") for c in ("화이트", "블랙", "그레이")],
        *[("하의", "데님 팬츠", c, c, 1, None) for c in ("블랙", "베이지", "네이비")],
        ("신발", "스니커즈", "신발", "화이트", None, None),
    )
    by_id = {x["id"]: x for x in closet}

    def palettes(liked):
        looks = recommend(closet, {}, sky(24, 29), liked)
        return [palette_of(by_id[x["top_id"]], by_id[x["bottom_id"]]) for x in looks]

    assert palettes({"black+beige"})[0] == "black+beige"
    assert palettes({"black+black"})[0] == "black+black"
    assert set(palettes({"navy+gray", "white+black"})[:2]) == {"navy+gray", "white+black"}


def test_palette_ignores_order():
    gray, black = {"color": "차콜"}, {"color": "블랙"}
    assert palette_of(gray, black) == palette_of(black, gray) == "gray+black"
    assert palette_of({"color": "버건디"}, black) is None


def test_same_day_same_order():
    assert recommend(CLOSET, {}, sky(0, 5)) == recommend(CLOSET, {}, sky(0, 5))


def test_closet_without_suitable_clothes():
    summer = [x for x in CLOSET if x["name"] in {"반팔", "반바지", "슬리퍼"}]
    assert recommend(summer, {}, sky(-5, 0)) == [
        {"outer_id": None, "top_id": 7, "bottom_id": 10, "shoes_id": 12}
    ]
    assert recommend([x for x in CLOSET if x["type"] != "신발"], {}, sky(0, 5)) == []


@pytest.mark.parametrize(
    ("color", "group"),
    [("그레이 카키", "olive"), ("웜 애쉬 그레이", "gray"), ("블랙:레드", "black"), ("민트", "other")],
)
def test_color(color, group):
    assert color_of({"color": color}) == group
