# FITFOLIO ERD

지금 DB에 있는 테이블과 관계를 정리한다. `fitfolio/db/013_tryons.sql`까지 적용한 상태를 기준으로 한다. 아직 만들지 않은 테이블은 [architecture.md](architecture.md)의 계획을 본다. `fitfolio/db`에 SQL을 추가하면 이 문서도 함께 고친다.

```mermaid
erDiagram
  outfits ||--o{ outfit_items : "코디를 이루는 옷"
  clothes ||--o{ outfit_items : "저장한 코디에 쓰임"
  clothes ||--o{ wear_items : "입은 기록"
  tryons ||--o{ tryon_items : "입어본 옷"
  clothes ||--o{ tryon_items : "입어보기에 쓰임"

  clothes {
    integer id PK
    text type "아우터, 상의, 하의, 신발, 잡화"
    text category "니트, 셔츠, 데님 팬츠 등"
    text name "원래 상품명"
    text short_name "화면에 보이는 이름"
    text code "품번"
    text brand
    text color
    text fit
    text size
    integer price "0 이상"
    text sleeve "민소매, 반팔, 긴팔"
    integer warmth "1 얇음, 2 보통, 3 두꺼움"
    text photo "원본 사진 파일 이름"
    text cutout "배경을 뺀 사진 파일 이름"
    boolean use_cutout "배경을 뺀 사진을 쓸지"
    date retired_on "정리한 날. 입는 옷은 비어 있음"
    timestamptz created_at
  }
  outfits {
    integer id PK
    timestamptz created_at
  }
  outfit_items {
    integer outfit_id PK, FK
    text slot PK "outer, inner, top, bottom, shoes"
    integer clothes_id FK
  }
  liked_palettes {
    text palette PK "gray+black 같은 상의와 하의의 색"
  }
  tryons {
    integer id PK
    text status "waiting, working, done, failed"
    timestamptz changed_at "상태가 바뀐 때"
    text photo "AI가 만든 착용 사진 파일 이름"
  }
  tryon_items {
    integer tryon_id PK, FK
    text slot PK "outer, inner, top, bottom, shoes"
    integer clothes_id FK
  }
  wear_items {
    date worn_on PK "입은 날"
    text slot PK "outer, inner, top, bottom, shoes"
    integer clothes_id FK
  }
```

## 테이블

| 테이블 | 한 줄의 뜻 | 기본 키 |
|---|---|---|
| clothes | 가진 옷 한 벌. 색상만 달라도 각각 한 줄 | id |
| outfits | 저장한 코디 하나 | id |
| outfit_items | 저장한 코디에 들어간 옷 한 벌 | outfit_id + slot |
| wear_items | 어느 날 입은 옷 한 벌 | worn_on + slot |
| tryons | 착용 사진을 부탁한 코디 하나. 같은 코디는 한 줄만 둔다 | id |
| tryon_items | 입어본 코디에 들어간 옷 한 벌 | tryon_id + slot |
| liked_palettes | 좋아하는 색 조합 하나. 고를 수 있는 목록은 `api/recommend.py`에 있다 | palette |

## 비울 수 없는 열

| 테이블 | 열 |
|---|---|
| clothes | id, type, category, name, color, use_cutout, created_at |
| outfits | id, created_at |
| outfit_items | 모두 |
| wear_items | 모두 |
| tryons | id, status, changed_at |
| tryon_items | 모두 |
| liked_palettes | 모두 |

나머지는 모르거나 해당하지 않으면 비워 둔다.

## 관계

- `slot`은 입은 자리다. `inner`는 아우터 안에 겹친 아우터나, 상의 위에 걸친 상의다.
- 기본 키가 두 열이라 한 코디나 하루에 같은 자리는 한 번만 쓸 수 있다. 같은 옷을 두 자리에 넣는 것은 `UNIQUE`가 막는다.
- `clothes_id`는 `clothes.id`를 가리키는 외래 키다. 코디나 착용 기록에 쓰인 옷은 지울 수 없다.
- 입지 않는 옷은 지우지 않고 `retired_on`에 날짜를 적는다. 그래서 과거 기록이 그대로 남는다.
- `outfits`나 `tryons`의 줄을 지우면 딸린 `outfit_items`나 `tryon_items`의 줄도 함께 지워진다(`ON DELETE CASCADE`).
- 저장한 코디, 착용 기록, 입어보기는 서로 연결하지 않는다. 저장하지 않은 코디도 입어볼 수 있다. 저장한 코디를 고치거나 지워도 착용 기록은 바뀌지 않는다.
- 상의 자리에 상의를 넣었는지, 상의와 하의와 신발이 모두 있는지, 같은 조합을 이미 저장했는지는 DB가 아니라 API가 확인한다.

## 직접 확인하기

```sh
podman exec fitfolio_db_1 psql -U fitfolio -c "\dt"          # 테이블 목록
podman exec fitfolio_db_1 psql -U fitfolio -c "\d clothes"   # 한 테이블의 열과 제약
```
