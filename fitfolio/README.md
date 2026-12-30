# FITFOLIO · UI 01

WSL2 / Podman 개발용 화면이다. 운동 앱의 Python 환경과 무관하다. fitfolio 폴더에서 실행한다.

```sh
podman run --rm -it -p 127.0.0.1:5173:5173 -v "$PWD:/app:Z" -v fitfolio_modules:/app/node_modules -w /app docker.io/library/node:24-bookworm-slim sh -c 'npm ci && npm run dev -- --host 0.0.0.0'
```

브라우저에서 http://localhost:5173 을 연다. Node 24 환경에서는 npm ci 후 npm run build로 독립 실행형 dist/index.html을 만든다.

- LOOK에서 제품 선택 → GRID에서 교체 → 저장 → 오늘 입기 → 기록 확인. 저장과 착용은 독립이다.
- 생성한 샘플 12개와 고정 조합 5개를 사용한다. 계정 인증 없이 브라우저 하나를 로컬 테스트 사용자로 간주한다. 서버 전송은 없다.
- 편집 중인 5개 조합은 새로고침하면 초기화된다. 북마크와 하루 한 건의 착용 기록은 localStorage의 fitfolio.demo.v1에 남는다. 기록을 열면 현재 편집 슬롯에 복사한다.
- 다음 단계에서 품목 번호를 DB ID로 교체하고 저장과 착용을 별도 API에 연결한다. 드래그 이동과 추천 엔진은 아직 구현 전이다.
