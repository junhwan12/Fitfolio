# FITFOLIO ERD

지금 DB에 있는 테이블과 관계를 정리한다. `fitfolio/db/008_add_retired_on.sql`까지 적용한 상태를 기준으로 한다. 아직 만들지 않은 테이블은 [architecture.md](architecture.md)의 계획을 본다. `fitfolio/db`에 SQL을 추가하면 이 문서도 함께 고친다.

```mermaid
erDiagram
  clothes ||--o{ outfits : "자리마다 한 벌"
  clothes ||--o{ wears : "자리마다 한 벌"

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
    text photo "원본 사진 파일 이름"
    text cutout "배경을 뺀 사진 파일 이름"
    boolean use_cutout "배경을 뺀 사진을 쓸지"
    date retired_on "정리한 날. 입는 옷은 비어 있음"
    timestamptz created_at
  }
  outfits {
    integer id PK
    integer outer_id FK "비울 수 있음"
    integer inner_id FK "비울 수 있음"
    integer top_id FK
    integer bottom_id FK
    integer shoes_id FK
    timestamptz created_at
  }
  wears {
    date worn_on PK "하루 한 건"
    integer outer_id FK "비울 수 있음"
    integer inner_id FK "비울 수 있음"
    integer top_id FK
    integer bottom_id FK
    integer shoes_id FK
  }
```

## 테이블

| 테이블 | 한 줄의 뜻 | 기본 키 |
|---|---|---|
| clothes | 가진 옷 한 벌. 색상만 달라도 각각 한 줄 | id |
| outfits | 저장한 코디 하나. 같은 조합은 한 번만 저장 | id |
| wears | 하루에 입은 옷 | worn_on |

## 비울 수 없는 열

| 테이블 | 열 |
|---|---|
| clothes | id, type, category, name, color, use_cutout, created_at |
| outfits | id, top_id, bottom_id, shoes_id, created_at |
| wears | worn_on, top_id, bottom_id, shoes_id |

나머지는 모르거나 해당하지 않으면 비워 둔다.

## 관계

- `outfits`와 `wears`의 `_id` 열은 모두 `clothes.id`를 가리키는 외래 키다. 코디나 착용 기록에 쓰인 옷은 지울 수 없다.
- 입지 않는 옷은 지우지 않고 `retired_on`에 날짜를 적는다. 그래서 과거 기록이 그대로 남는다.
- `outfits`와 `wears`는 서로 연결하지 않는다. 저장한 코디를 고치거나 지워도 착용 기록은 바뀌지 않는다.
- 상의 자리에 상의를 넣었는지 같은 종류 확인은 DB가 아니라 API가 한다.

## 직접 확인하기

```sh
podman exec fitfolio_db_1 psql -U fitfolio -c "\dt"          # 테이블 목록
podman exec fitfolio_db_1 psql -U fitfolio -c "\d clothes"   # 한 테이블의 열과 제약
```
