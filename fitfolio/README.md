# FITFOLIO · UI 01

WSL2 / Podman 개발용 화면이다. fitfolio 폴더에서 실행한다.

처음 한 번만 비밀번호 파일을 만든다. `.env`의 `POSTGRES_PASSWORD`에 `openssl rand -hex 16`으로 만든 값을 넣는다. `.env`는 커밋하지 않는다.

```sh
cp .env.example .env
chmod 600 .env
```

화면, API, DB를 함께 켜고 끈다.

```sh
podman-compose up -d --build   # 켜기
podman-compose logs web        # 로그 보기
podman-compose down            # 끄기
```

브라우저에서 http://localhost:5173 을 연다. 개발할 때 API만 시험하려면 http://localhost:8000/docs 를 쓴다. 코드를 고치면 바로 반영된다. `api/requirements.txt`를 바꾸면 다시 빌드한다.

`package.json`의 패키지를 바꿨다면 `node_modules` 볼륨만 지우고 다시 빌드한다.

```sh
podman-compose down
podman volume rm fitfolio_web_modules
podman-compose up -d --build
```

**`podman-compose down -v`는 쓰지 않는다.** DB 데이터가 있는 `fitfolio_db_data`와 사진이 있는 `fitfolio_photos` 볼륨까지 지운다.

DB에는 `podman exec -it fitfolio_db_1 psql -U fitfolio`로 접속한다. 노트북 밖은 물론 노트북에도 포트를 열지 않았다. `.env`의 비밀번호는 빈 볼륨으로 처음 켤 때만 적용되므로, 나중에 `.env`만 고쳐서는 바뀌지 않는다.

### 보유한 옷 가져오기

새 DB에는 테이블을 먼저 만든다. 시트의 `보유` 탭을 CSV로 받아 저장소 밖에 두고, 정리한 뒤 넣는다. 한 번 더 실행하면 옷이 중복되므로 빈 테이블에만 넣는다.

```sh
podman exec -i fitfolio_db_1 psql -U fitfolio < db/001_clothes.sql
podman exec -i fitfolio_db_1 psql -U fitfolio < db/002_add_photo.sql
podman exec -i fitfolio_db_1 psql -U fitfolio --single-transaction -v ON_ERROR_STOP=1 < db/003_outfits.sql
python3 api/clean_sheet.py ~/closet.csv > ~/closet-clean.csv
podman exec -i fitfolio_db_1 psql -U fitfolio -c "COPY clothes (type, category, fit, color, name, brand, size, price) FROM STDIN WITH (FORMAT csv, HEADER)" < ~/closet-clean.csv
```

사진은 시트를 xlsx로 받아 옷과 연결한다. 파일은 `photos` 볼륨에, 파일 이름은 DB에 저장한다. 여러 번 실행해도 된다.

```sh
podman exec -i fitfolio_api_1 python import_photos.py < ~/closet.xlsx
```

Node 24 환경에서는 npm ci 후 npm run build로 독립 실행형 dist/index.html을 만든다. 이 파일만 열면 API가 없어 옷장은 보이지 않는다.

- 옷장: DB의 보유 의류를 종류별로 보고, 누르면 상세 정보를 본다. 브라우저의 /api 요청은 Vite가 API로 전달한다.
- LOOK이나 GRID에서 제품을 눌러 교체 → 저장 → 오늘 입기 → 기록 확인. 저장과 착용은 독립이다.
- 홈과 기록은 아직 생성한 샘플 12개와 고정 조합 5개를 사용한다. 계정 인증 없이 브라우저 하나를 로컬 테스트 사용자로 간주한다. 코디와 착용 기록은 서버로 보내지 않는다.
- 편집 중인 5개 조합은 새로고침하면 초기화된다. 북마크와 하루 한 건의 착용 기록은 localStorage의 fitfolio.demo.v1에 남는다. 기록을 열면 현재 편집 슬롯에 복사한다.
- 다음 단계에서 품목 번호를 DB ID로 교체하고 저장과 착용을 별도 API에 연결한다. 드래그 이동과 추천 엔진은 아직 구현 전이다.
