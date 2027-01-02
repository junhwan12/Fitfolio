# FITFOLIO · UI 01

WSL2 / Podman 개발용 화면이다. fitfolio 폴더에서 실행한다.

처음 한 번만 비밀번호 파일을 만든다. `.env`의 `POSTGRES_PASSWORD`에 `openssl rand -hex 16`으로 만든 값을 넣는다. `.env`는 커밋하지 않는다.

```sh
cp .env.example .env
chmod 600 .env
```

화면, API, DB, 배경 빼기를 함께 켜고 끈다.

```sh
podman-compose up -d --build   # 켜기
podman-compose logs web        # 로그 보기
podman-compose down            # 끄기
```

브라우저에서 http://localhost:5173 을 연다. 개발할 때 API만 시험하려면 http://localhost:8000/docs 를 쓴다. 화면과 API 코드는 고치면 바로 반영된다. `api/requirements.txt`나 `cutout` 폴더를 바꾸면 `podman-compose down`으로 끈 뒤 `podman-compose up -d --build`로 켠다. 끄지 않으면 이미지만 새로 만들고 기존 컨테이너를 그대로 쓴다.

`package.json`의 패키지를 바꿨다면 `node_modules` 볼륨만 지우고 다시 빌드한다.

```sh
podman-compose down
podman volume rm fitfolio_web_modules
podman-compose up -d --build
```

**`podman-compose down -v`는 쓰지 않는다.** DB 데이터가 있는 `fitfolio_db_data`와 사진이 있는 `fitfolio_photos` 볼륨까지 지운다.

DB에는 `podman exec -it fitfolio_db_1 psql -U fitfolio`로 접속한다. 노트북 밖은 물론 노트북에도 포트를 열지 않았다. `.env`의 비밀번호는 빈 볼륨으로 처음 켤 때만 적용되므로, 나중에 `.env`만 고쳐서는 바뀌지 않는다.

### 휴대폰에서 접속

같은 [Tailscale](https://tailscale.com/) 계정으로 로그인한 내 기기에서만 접속한다. 포트는 지금처럼 `127.0.0.1`에만 열고 공유기 설정도 바꾸지 않는다. 앱에 로그인이 없으므로 `tailscale funnel`로 인터넷에 공개하거나 다른 사람을 초대하지 않는다.

1. 노트북(Windows)과 휴대폰에 Tailscale을 설치하고 같은 계정으로 로그인한다. WSL에는 설치하지 않는다.
2. Windows PowerShell에서 `tailscale serve --bg 5173`을 실행한다. 나온 `https://` 주소가 접속 주소다.
3. 그 주소에서 `https://`와 끝의 `/`를 뺀 이름을 `.env`의 `APP_HOST`에 적고 `podman-compose down`, `podman-compose up -d`를 차례로 실행한다. 적지 않은 이름으로 온 요청은 Vite가 거부한다.

노트북이 켜져 있고 컨테이너가 실행 중이어야 한다. 그만 쓸 때는 `tailscale serve reset`을 실행한다.

### 보유한 옷 가져오기

새 DB에는 테이블을 먼저 만든다. 시트의 `보유` 탭을 CSV로 받아 저장소 밖에 두고, 정리한 뒤 넣는다. 한 번 더 실행하면 옷이 중복되므로 빈 테이블에만 넣는다.

```sh
podman exec -i fitfolio_db_1 psql -U fitfolio < db/001_clothes.sql
podman exec -i fitfolio_db_1 psql -U fitfolio < db/002_add_photo.sql
podman exec -i fitfolio_db_1 psql -U fitfolio --single-transaction -v ON_ERROR_STOP=1 < db/003_outfits.sql
podman exec -i fitfolio_db_1 psql -U fitfolio --single-transaction -v ON_ERROR_STOP=1 < db/004_add_sleeve.sql
podman exec -i fitfolio_db_1 psql -U fitfolio --single-transaction -v ON_ERROR_STOP=1 < db/005_add_inner.sql
podman exec -i fitfolio_db_1 psql -U fitfolio --single-transaction -v ON_ERROR_STOP=1 < db/006_add_cutout.sql
podman exec -i fitfolio_db_1 psql -U fitfolio --single-transaction -v ON_ERROR_STOP=1 < db/007_add_short_name.sql
podman exec -i fitfolio_db_1 psql -U fitfolio --single-transaction -v ON_ERROR_STOP=1 < db/008_add_retired_on.sql
podman exec -i fitfolio_db_1 psql -U fitfolio --single-transaction -v ON_ERROR_STOP=1 < db/009_wear_items.sql
podman exec -i fitfolio_db_1 psql -U fitfolio --single-transaction -v ON_ERROR_STOP=1 < db/010_slot_key.sql
podman exec -i fitfolio_db_1 psql -U fitfolio --single-transaction -v ON_ERROR_STOP=1 < db/011_add_warmth.sql
podman exec -i fitfolio_db_1 psql -U fitfolio --single-transaction -v ON_ERROR_STOP=1 < db/012_liked_palettes.sql
podman exec -i fitfolio_db_1 psql -U fitfolio --single-transaction -v ON_ERROR_STOP=1 < db/013_tryons.sql
python3 api/clean_sheet.py ~/closet.csv > ~/closet-clean.csv
podman exec -i fitfolio_db_1 psql -U fitfolio -c "COPY clothes (type, category, fit, color, name, brand, size, price) FROM STDIN WITH (FORMAT csv, HEADER)" < ~/closet-clean.csv
```

사진은 시트를 xlsx로 받아 옷과 연결한다. 파일은 `photos` 볼륨에, 파일 이름은 DB에 저장한다. 다시 실행하면 시트에 사진이 있는 옷은 앱에서 바꾼 사진도 시트 사진으로 되돌아간다.

```sh
podman exec -i fitfolio_api_1 python import_photos.py < ~/closet.xlsx
```

### 사진 배경 빼기

앱과 함께 켜지는 `cutout` 서비스가 새 사진을 찾아 몇 초 안에 배경을 뺀다. 따로 실행할 명령은 없다. 사진은 이 컴퓨터에서만 처리하고 밖으로 보내지 않는다. 처음 빌드할 때 모델까지 받아 이미지가 약 850MB다.

```sh
podman-compose logs cutout   # 처리 기록 보기
```

원본은 그대로 두고 배경을 뺀 파일을 따로 만든다. 흰 옷처럼 옷까지 지워질 것 같은 사진은 건너뛰고 원본을 쓴다. 결과가 어색한 옷은 옷장의 옷 상세에서 "원본 쓰기"를 누른다. 이 서비스가 꺼져 있어도 앱은 원본 사진으로 동작한다.

### 입어보기

홈의 "입어보기"는 지금 코디를 입은 사진을 AI로 만든다. 사진은 이 컴퓨터의 [Codex CLI](https://learn.chatgpt.com/docs/codex/cli)가 만들며, API 요금 대신 ChatGPT 요금제의 사용 한도를 쓴다. 로그인 정보를 컨테이너에 넣지 않으려고 컨테이너 밖에서 따로 실행한다.

```sh
sudo apt install bubblewrap python3-pil
codex login                       # API 키가 아니라 ChatGPT 계정으로 로그인한다
mkdir -p ~/.config/fitfolio
nano ~/.config/fitfolio/body.txt  # 체형. 예: 성인 남성, 키 000cm, 보통 체격
```

WSL을 켤 때 자동으로 실행되도록 systemd에 등록한다. 저장소는 `~/projects/fitfolio`에 있다고 가정한다. `codex`가 `~/.local/bin`이 아닌 곳에 설치됐으면(`command -v codex`로 확인) 파일의 `PATH`에 그 폴더를 더한다. `.service` 파일을 고치면 다시 복사하고 `daemon-reload`와 `restart`를 실행한다.

```sh
mkdir -p ~/.config/systemd/user
cp tryon/fitfolio-tryon.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now fitfolio-tryon
systemctl --user status fitfolio-tryon     # 상태
journalctl --user -u fitfolio-tryon -f     # 처리 기록. Ctrl+C로 나온다
systemctl --user restart fitfolio-tryon    # tryon.py를 고친 뒤
```

누를 때마다 그 코디의 옷 사진과 `body.txt`의 내용이 OpenAI로 전송된다. 얼굴 사진은 보내지 않는다. 체형은 저장소와 DB에 넣지 않는다. 같은 코디는 만든 사진을 다시 보여 준다. 혼자 쓰는 것을 전제로 한 방식이라 다른 사람에게 공개할 때는 API로 바꾼다.

`podman exec fitfolio_web_1 npm run build`로 배포용 파일을 `dist`에 만든다. 글꼴과 화면 코드를 나눠 두어 브라우저가 필요한 것만 받는다. 아직 배포에는 쓰지 않는다.

### 시험

PR을 올리면 GitHub Actions(`.github/workflows/ci.yml`)가 화면 빌드와 API 시험을 실행한다. API 시험은 빈 DB에 `db`의 SQL을 차례로 적용한 뒤 `api/test_api.py`를 실행한다. 옷이 있는 DB에서는 시작하자마자 멈추므로 기존 데이터를 바꾸지 않는다.

### 기능

- 옷장: DB의 보유 의류를 종류별로 보고, 누르면 상품명, 품번 같은 상세 정보를 보고 사진, 소매, 두께, 이름을 바꾼다. 사진을 바꿔도 이전 파일은 `photos` 볼륨에 남는다. 브라우저의 /api 요청은 Vite가 API로 전달한다.
- 홈: 자리를 눌러 옷을 고르고 저장하거나 오늘 입기로 기록한다. 저장과 착용은 독립이다.
- 기록: 착용 기록과 저장한 코디를 본다. 누르면 홈에서 열고, 저장한 코디는 옷을 바꿔 수정할 수 있다.
- 코디와 착용 기록은 DB에 저장한다. 로그인이 없어 한 사람만 쓰는 것을 가정한다.
- 고르던 코디만 브라우저(localStorage의 fitfolio.look.v1)에 남겨 새로고침해도 이어서 고를 수 있다.
- 날씨: 홈에 옷차림 안내, 최저와 최고 기온, 지금부터 24시간의 날씨를 보여준다. 안내와 추천은 나가는 시간(7~9시)과 돌아오는 시간(19~22시) 중 추운 쪽을 기준으로 한다. 23시부터는 내일을 기준으로 한다. 기준은 `api/weather.py`에 있다. 밖으로 보내는 것은 서울의 위치뿐이고, 날씨를 받지 못해도 나머지는 동작한다.
- 입어보기: 지금 코디를 입은 사진을 만든다. 실행 방법은 위의 "입어보기"에 있다.
- 날씨 자료: [Open-Meteo](https://open-meteo.com/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). 시간별 예보를 시간대별 기온으로 줄여 쓴다.
- 추천: 홈의 "추천 받기"를 누르면 날씨에 맞는 코디를 하나씩 보여준다. 기온에 맞는 두께와 소매를 고르고, 색과 분위기가 어울리는지 점수를 매긴다. 트레이닝 바지는 편한 옷과만 짝짓는다. 출근, 주말, 데이트를 누르면 그 상황에 맞는 카테고리에서만 고른다. 입고 싶은 옷은 눌러서 고정하면 그대로 두고 나머지만 추천한다. 좋아하는 색 조합을 다섯 개까지 고르면 그 조합을 먼저 보여준다. 최근 일주일 안에 입은 옷은 뒤로 미루고 정리한 옷은 뺀다. 외부 AI를 쓰지 않으며 기준은 `api/recommend.py`에 있다.
