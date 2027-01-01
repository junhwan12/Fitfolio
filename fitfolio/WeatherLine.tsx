import { useEffect, useState } from "react";
import { request, type Weather } from "./api";

// 서울 날씨와 옷차림 안내. 받지 못해도 코디를 고르는 데는 지장이 없다
export function WeatherLine({ today }: { today: string }) {
  const [weather, setWeather] = useState<Weather | null>(null),
    [failed, fail] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    const load = () => {
      if (document.visibilityState !== "visible") return;
      request<Weather>("weather", "GET", undefined, controller.signal)
        .then((next) => {
          setWeather(next);
          fail(false);
        })
        .catch(() => {
          if (!controller.signal.aborted) fail(true);
        });
    };
    load();
    // 켜 둔 채 시간이 지나도 다시 볼 때 새로 확인한다
    document.addEventListener("visibilitychange", load);
    return () => {
      controller.abort();
      document.removeEventListener("visibilitychange", load);
    };
  }, [today]);
  if (!weather)
    return (
      <div className="weather">
        <p>{failed ? "날씨를 불러오지 못했어요." : "날씨를 확인하는 중이에요."}</p>
      </div>
    );
  const { date, leave, back, advice, rain, rain_type } = weather;
  return (
    <div className="weather">
      <div>
        <b>{advice}</b>
        <small>
          날씨{" "}
          <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">
            Open-Meteo
          </a>
        </small>
      </div>
      <p>
        {date === today ? "오늘" : "내일"} 서울 · 나갈 때 {leave}° · 돌아올 때{" "}
        {back}°{rain_type && ` · ${rain_type} 올 확률 ${rain}%`}
      </p>
    </div>
  );
}
