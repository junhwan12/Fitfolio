import { useEffect, useState } from "react";
import {
  Cloud,
  CloudFog,
  CloudLightning,
  CloudMoon,
  CloudRain,
  CloudSnow,
  CloudSun,
  Moon,
  Sun,
  type LucideIcon,
} from "lucide-react";
import { request, type Weather } from "./api";

// [낮, 밤]
const icons: Record<string, [LucideIcon, LucideIcon]> = {
  맑음: [Sun, Moon],
  "구름 조금": [CloudSun, CloudMoon],
  흐림: [Cloud, Cloud],
  안개: [CloudFog, CloudFog],
  비: [CloudRain, CloudRain],
  눈: [CloudSnow, CloudSnow],
  뇌우: [CloudLightning, CloudLightning],
};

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
      <div className={failed ? "" : "weather"}>
        <p>{failed ? "날씨를 불러오지 못했어요." : "날씨를 확인하는 중이에요."}</p>
      </div>
    );
  const { date, low, high, advice, rain, rain_type, hours } = weather;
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
        {date === today ? "오늘" : "내일"} 서울 · 최저 {low}° · 최고 {high}°
        {rain_type && ` · ${rain_type} 올 확률 ${rain}%`}
      </p>
      {/* 옆으로 밀어 본다. 키보드로도 밀 수 있게 포커스를 받는다 */}
      <ul className="hours" tabIndex={0} aria-label="24시간 날씨">
        {hours.map(({ hour, temperature, sky, rain, is_day }, i) => {
          const Icon = icons[sky][is_day ? 0 : 1];
          return (
            <li key={hour}>
              <span>{i === 0 ? "지금" : hour === 0 ? "내일" : hour + "시"}</span>
              <Icon role="img" aria-label={sky} />
              <b>{temperature}°</b>
              {/* 비나 눈이 올 만한 시간에만 적는다 */}
              {rain >= 30 && <small>{rain}%</small>}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
