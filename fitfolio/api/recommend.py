"""날씨에 맞는 코디를 추천한다. 점수가 높은 조합부터 서로 다른 코디를 고른다.

1. 기온과 상황에 맞지 않는 옷을 뺀다.
2. 남은 옷을 섞어 어울리지 않는 조합을 빼고, 색, 분위기, 최근 착용으로 점수를 매긴다.
3. 가장 높은 것을 고르고, 이미 고른 옷은 점수를 낮춰 다음 것을 고른다.
"""

import random
from datetime import date

from weather import Weather

COUNT = 10
SAMPLES = 3000  # 조합이 수십만 개까지 늘어나 일부만 뽑아 비교한다

# 이름에 든 낱말로 색을 묶는다. 앞에 있는 것부터 찾는다
COLORS = [
    ("red", ("버건디", "레드", "와인")),
    ("purple", ("바이올렛", "퍼플")),
    ("olive", ("카키", "올리브", "그린", "포레스트")),
    ("brown", ("브라운",)),
    ("navy", ("네이비", "인디고")),
    ("blue", ("블루",)),
    ("beige", ("베이지", "크림", "오트밀")),
    ("gray", ("그레이", "차콜", "멜란지")),
    ("black", ("블랙",)),
    ("white", ("화이트",)),
]
NEUTRAL = {"navy", "beige", "gray", "black", "white"}  # 어느 색과도 어울리는 색
EARTH = {"olive", "brown"}  # 함께 입어도 튀지 않아 한 가지 색으로 센다

# 좋아하는 색 조합으로 고를 수 있는 상의와 하의의 색. 위아래가 바뀌어도 같은 조합이다
PALETTES = [
    ("gray", "black"),
    ("white", "black"),
    ("black", "black"),
    ("navy", "gray"),
    ("navy", "beige"),
    ("white", "navy"),
    ("white", "beige"),
    ("black", "beige"),
    ("gray", "olive"),
    ("black", "olive"),
    ("brown", "beige"),
    ("white", "blue"),
]
MAX_LIKED = 5

# 0 편한 옷, 2 격식 있는 옷. 적지 않은 카테고리는 1
MOOD = {
    "맨투맨·후드": 0,
    "기능성": 0,
    "쇼츠": 0,
    "트레이닝 팬츠": 0,
    "운동화": 0,
    "샌들/슬리퍼": 0,
    "블레이저": 2,
    "슬랙스·포멀 팬츠": 2,
    "구두": 2,
}
# 트레이닝 바지와 함께 입을 수 있는 카테고리. 니트, 셔츠, 구두와는 짝짓지 않는다
WITH_TRAINING = {
    "아우터": {"패딩·다운", "캐주얼 / 라이트", "기능성", "재킷"},
    "상의": {"맨투맨·후드", "티셔츠"},
    "하의": {"트레이닝 팬츠"},
    "신발": {"운동화", "스니커즈", "샌들/슬리퍼"},
}
# 추천하는 자리와 옷의 종류
SLOTS = {"outer_id": "아우터", "top_id": "상의", "bottom_id": "하의", "shoes_id": "신발"}
# 상황마다 입는 카테고리
NEAT = {
    "아우터": {"패딩·다운", "재킷", "블레이저", "니트"},
    "상의": {"셔츠", "니트", "티셔츠"},
    "하의": {"슬랙스·포멀 팬츠", "코튼·치노 팬츠", "데님 팬츠"},
    "신발": {"구두", "스니커즈"},
}
OCCASIONS = {
    "출근": NEAT | {"상의": NEAT["상의"] | {"맨투맨·후드"}},
    "주말": {
        "아우터": {"패딩·다운", "재킷", "니트", "캐주얼 / 라이트", "기능성"},
        "상의": {"티셔츠", "맨투맨·후드", "니트"},
        "하의": {"코튼·치노 팬츠", "데님 팬츠", "트레이닝 팬츠", "쇼츠"},
        "신발": {"운동화", "스니커즈", "샌들/슬리퍼"},
    },
    "데이트": NEAT,
}
# 일주일 안에 입은 옷의 감점. 상의는 자주 갈아입고 아우터와 신발은 반복해도 괜찮다
RECENT = {"아우터": 1, "상의": 5, "하의": 2, "신발": 1}
# 앞에서 이미 추천한 옷의 감점
SHOWN = {"아우터": 1, "상의": 5, "하의": 3, "신발": 2}


def color_of(item: dict) -> str:
    main = item["color"].split(":")[0]  # '블랙:화이트'는 블랙이 바탕색
    return next((name for name, words in COLORS if any(w in main for w in words)), "other")


def palette_of(top: dict, bottom: dict) -> str | None:
    """상의와 하의의 색 조합. 목록에 없으면 None."""
    pair = {color_of(top), color_of(bottom)}
    return next(("+".join(p) for p in PALETTES if set(p) == pair), None)


def suits(item: dict, weather: Weather) -> bool:
    """이 기온에 입을 만한 옷인지. 두께를 모르면 보통으로 본다."""
    cold, hot = min(weather.leave, weather.back), weather.high
    warmth = item["warmth"] or 2
    match item["type"]:
        case "아우터":
            if cold <= 0:
                return warmth == 3
            if cold <= 10:
                return warmth == 2 or (warmth == 3 and cold <= 5)
            return cold < 17 and warmth == 1
        case "상의":
            if hot >= 25:
                return item["sleeve"] == "반팔" or (item["sleeve"] == "민소매" and hot >= 30)
            if item["sleeve"] != "긴팔":
                return False
            return {1: hot >= 20, 2: True, 3: hot < 18}[warmth]
        case "하의":
            if item["category"] == "쇼츠":
                return hot >= 25
            return {1: hot >= 20, 2: hot < 30, 3: cold <= 10}[warmth]
        case "신발":
            return item["category"] != "샌들/슬리퍼" or (cold >= 20 and not weather.rain_type)
    return False


def matches(items: list[dict]) -> bool:
    """함께 입어도 되는 조합인지. 점수를 깎는 것으로 부족한 조합을 막는다."""
    if all(x["category"] != "트레이닝 팬츠" for x in items):
        return True
    return all(x["category"] in WITH_TRAINING[x["type"]] for x in items)


def score(items: list[dict], weather: Weather, worn: dict[int, date], liked: bool) -> float:
    """조합의 점수. 높을수록 좋다."""
    points = 6.0 if liked else 0.0
    colors = {item["type"]: color_of(item) for item in items}
    # 튀는 색은 한 가지만
    strong = {"earth" if c in EARTH else c for c in colors.values() if c not in NEUTRAL}
    points -= 4 * max(0, len(strong) - 1)
    if colors["상의"] == colors["하의"] and not liked:
        points -= 2
    if colors.get("아우터") == colors["상의"]:
        points -= 1
    moods = [MOOD.get(item["category"], 1) for item in items]
    if max(moods) - min(moods) == 2:
        points -= 4
    cold = min(weather.leave, weather.back)
    for item in items:
        if item["id"] in worn:
            days = abs((weather.date - worn[item["id"]]).days)
            points -= RECENT[item["type"]] * max(0, 7 - days) / 7
        if item["type"] == "아우터" and cold <= 10 and item["category"] == "패딩·다운":
            points += 2
        if item["type"] == "상의" and cold <= 0 and item["warmth"] == 3:
            points += 1
        if item["type"] == "신발" and weather.rain_type:
            name = f"{item['name']} {item['short_name']}"
            points += 3 * ("고어텍스" in name) - 3 * ("스웨이드" in name)
    return points


def recommend(
    clothes: list[dict],
    worn: dict[int, date],
    weather: Weather,
    liked: set[str] = frozenset(),
    occasion: str | None = None,
    keep: dict[str, int] | None = None,
) -> list[dict]:
    """{자리_id: 옷 번호}의 목록. worn은 옷마다 마지막으로 입은 날, liked는 좋아하는 색 조합.

    keep은 그대로 둘 옷이다. 직접 고른 옷이므로 기온과 상황을 따지지 않는다.
    같은 날에는 순서가 같고, 날이 바뀌면 점수가 비슷한 조합의 순서가 바뀐다.
    """
    chance = random.Random(weather.date.isoformat())
    keep = keep or {}
    # 겹친 옷은 추천하지 않고, 고정했을 때만 그대로 둔다
    inner = next(
        (x for x in clothes if x["id"] == keep.get("inner_id") and not x["retired_on"]), None
    )
    if "inner_id" in keep and not inner:
        return []
    pools = []
    for slot, type in SLOTS.items():
        own = [x for x in clothes if x["type"] == type and not x["retired_on"] and x != inner]
        if slot in keep:
            pools.append([x for x in own if x["id"] == keep[slot]])
            continue
        fit = [x for x in own if suits(x, weather)]
        # 상황에 맞는 옷이 없으면 기온에 맞는 옷에서 고른다
        if occasion:
            fit = [x for x in fit if x["category"] in OCCASIONS[occasion][type]] or fit
        # 꼭 있어야 하는 자리는 맞는 것이 없으면 가진 것에서 고른다.
        # 아우터는 안에 겹친 아우터가 있을 때만 꼭 있어야 한다
        optional = type == "아우터" and not (inner and inner["type"] == "아우터")
        pools.append(fit or ([None] if optional else own))
    if not all(pools):
        return []
    looks = {
        tuple(x["id"] if x else None for x in items): items
        for items in ([chance.choice(pool) for pool in pools] for _ in range(SAMPLES))
    }
    # 모두 어울리지 않으면 그중에서라도 고른다
    looks = {
        key: items for key, items in looks.items() if matches([x for x in items if x])
    } or looks
    palettes = {key: palette_of(items[1], items[2]) for key, items in looks.items()}
    points = {
        key: score([x for x in items if x], weather, worn, palettes[key] in liked)
        + 2 * chance.random()
        for key, items in looks.items()
    }
    result = []
    while points and len(result) < COUNT:
        best = max(points, key=points.get)
        del points[best]
        result.append(keep | dict(zip(SLOTS, best, strict=True)))
        shown = {x["id"]: SHOWN[x["type"]] for x in looks[best] if x}
        for key in points:
            points[key] -= sum(shown.get(id, 0) for id in key)
            # 좋아하는 조합이 여럿이면 번갈아 나오게 한다
            if palettes[key] and palettes[key] == palettes[best]:
                points[key] -= 2
    return result
