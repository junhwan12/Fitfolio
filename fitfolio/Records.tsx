import { nameOf, slots, type Clothes, type Look, type Outfit, type Wear } from "./api";
import { Photo } from "./Photo";

function Row({
  title,
  look,
  clothes,
  onOpen,
}: {
  title?: string;
  look: Look;
  clothes: Clothes[];
  onOpen: () => void;
}) {
  const items = slots.flatMap(
    ({ key }) => clothes.find((x) => x.id === look[key]) ?? [],
  );
  const names = items.map(nameOf).join(" · ");
  return (
    <li>
      <button className="row" onClick={onOpen}>
        <span className="thumbs">
          {items.map((item) => (
            <Photo key={item.id} item={item} />
          ))}
        </span>
        {title && <b>{title}</b>}
        <span>{names}</span>
      </button>
    </li>
  );
}

// 누르면 홈에서 그 코디를 연다
export function Records({
  clothes,
  outfits,
  wears,
  onOpen,
}: {
  clothes: Clothes[];
  outfits: Outfit[];
  wears: Wear[];
  onOpen: (look: Look, outfitId: number | null) => void;
}) {
  return (
    <article className="records">
      <h1>기록</h1>
      <h2>착용 기록 {wears.length}</h2>
      {!wears.length && <p>홈에서 오늘 입기를 누르면 여기에 쌓여요.</p>}
      <ul>
        {wears.map((x) => (
          <Row
            key={x.worn_on}
            title={new Date(x.worn_on + "T00:00").toLocaleDateString("ko-KR", {
              year: "numeric",
              month: "long",
              day: "numeric",
              weekday: "short",
            })}
            look={x}
            clothes={clothes}
            onOpen={() => onOpen(x, null)}
          />
        ))}
      </ul>
      <h2>저장한 코디 {outfits.length}</h2>
      {!outfits.length && <p>홈에서 저장을 누르면 여기에 쌓여요.</p>}
      <ul>
        {outfits.map((x) => (
          <Row
            key={x.id}
            look={x}
            clothes={clothes}
            onOpen={() => onOpen(x, x.id)}
          />
        ))}
      </ul>
    </article>
  );
}
