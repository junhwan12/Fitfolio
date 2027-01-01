"""서울 날씨를 가져와 나갈 때와 돌아올 때의 기온으로 옷차림을 안내한다.

날씨는 Open-Meteo에서 받는다. 밖으로 보내는 것은 서울의 위치뿐이다.
"""

import json
import time
from datetime import date, datetime, timedelta
from typing import Literal
from urllib.request import urlopen
from zoneinfo import ZoneInfo

from pydantic import BaseModel

URL = (
    "https://api.open-meteo.com/v1/forecast?latitude=37.5665&longitude=126.978"
    "&hourly=temperature_2m,precipitation_probability,weather_code"
    "&timezone=Asia%2FSeoul&forecast_days=2"
)
SEOUL = ZoneInfo("Asia/Seoul")
LEAVE = range(7, 10)  # 나가는 시간 7~9시
RETURN = range(19, 23)  # 돌아오는 시간 19~22시
DAY = range(7, 23)
SNOW_CODES = {71, 73, 75, 77, 85, 86}
KEEP = 30 * 60  # 받은 예보를 다시 쓰는 시간(초)

saved = {"at": 0.0, "hourly": None}


class Weather(BaseModel):
    date: date
    leave: int
    back: int
    high: int
    advice: str
    rain: int
    rain_type: Literal["비", "눈"] | None


def advise(cold: int, hot: int) -> str:
    """cold는 나갈 때와 돌아올 때 중 추운 쪽, hot은 낮 최고 기온."""
    if cold <= 0:
        return "패딩이 필요해요"
    if cold <= 10:
        return "패딩이나 두툼한 아우터가 좋아요"
    if cold < 17:
        if hot >= 25:
            return "낮에는 반팔, 아침저녁에는 가벼운 아우터가 좋아요"
        return "가벼운 아우터를 챙기세요"
    if hot < 25:
        return "긴팔이나 셔츠가 좋아요"
    return "반팔이 좋아요"


def summarize(hourly: dict, day: date) -> Weather:
    """그날의 시간별 예보를 한 줄로 줄인다. 예보가 없으면 KeyError나 ValueError."""
    hours = {
        datetime.fromisoformat(at): values
        for at, *values in zip(
            hourly["time"],
            hourly["temperature_2m"],
            hourly["precipitation_probability"],
            hourly["weather_code"],
            strict=True,
        )
    }

    def pick(hour_range):
        return [hours[datetime(day.year, day.month, day.day, hour)] for hour in hour_range]

    def temperatures(hour_range):
        return [round(t) for t, _, _ in pick(hour_range) if t is not None]

    leave, back = min(temperatures(LEAVE)), min(temperatures(RETURN))
    high = max(temperatures(DAY))
    rain = max((chance or 0 for _, chance, _ in pick(DAY)), default=0)
    rain_type = None
    if rain >= 50:
        snow = any((chance or 0) >= 50 and code in SNOW_CODES for _, chance, code in pick(DAY))
        rain_type = "눈" if snow else "비"
    return Weather(
        date=day,
        leave=leave,
        back=back,
        high=high,
        advice=advise(min(leave, back), high),
        rain=rain,
        rain_type=rain_type,
    )


def get_weather() -> Weather:
    """오늘 날씨. 돌아오는 시간이 지나면 내일 날씨. 받지 못하면 OSError나 ValueError, KeyError."""
    now = datetime.now(SEOUL)
    day = now.date() + timedelta(days=now.hour > RETURN[-1])
    if saved["hourly"] is None or time.monotonic() - saved["at"] > KEEP:
        try:
            with urlopen(URL, timeout=5) as response:
                saved["hourly"] = json.load(response)["hourly"]
            saved["at"] = time.monotonic()
        except (OSError, ValueError, KeyError):
            # 새로 받지 못하면 전에 받은 예보라도 쓴다
            if saved["hourly"] is None:
                raise
    return summarize(saved["hourly"], day)
