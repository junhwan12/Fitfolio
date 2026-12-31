# Compose로 켠 개발 서버에 접속되지 않음

- 날짜: 2026-12-31
- 환경: WSL2 Ubuntu 24.04, rootless Podman 4.9.3, podman-compose 1.0.6

## 증상

`podman-compose up -d --build`가 `exit code: 0`으로 끝났지만 `http://localhost:5173`이 열리지 않았다.

## 확인한 내용

| 확인 | 결과 |
|---|---|
| `podman ps -a` | `Exited (127)`. 켜지자마자 종료됨 |
| `podman logs fitfolio_web_1` | `sh: 1: vite: not found` |
| `podman inspect`의 Mounts | 볼륨이 `/app/node_modules fitfolio-web`에 연결됨 |

## 원인

`podman run` 명령을 `compose.yaml`로 옮기면서 이미지 이름까지 볼륨 값에 적었다.

```yaml
- /app/node_modules fitfolio-web:dev   # 잘못된 값
- /app/node_modules                    # 올바른 값
```

볼륨이 엉뚱한 경로에 연결됐다. 노트북 폴더를 `/app`에 연결하면 이미지의 `node_modules`가 가려지는데, 이를 다시 보여줄 볼륨이 없어 vite를 찾지 못했다.

## 해결

볼륨 값에서 이미지 이름을 지우고 다시 실행했다. 컨테이너가 `Up` 상태가 됐고 브라우저에서 화면이 열렸다.

## 배운 점

- `up`의 성공은 컨테이너를 만들었다는 뜻이다. 서버 상태는 `podman ps -a`와 로그로 확인한다.
- 개발 서버의 포트는 `127.0.0.1`에만 연다. 카페 같은 공용 네트워크에서 다른 사람이 접속하지 못하게 하기 위해서다. 이번 장애의 원인은 아니다.

## 역할

- 직접 한 일: `compose.yaml` 작성과 수정, 실행, 접속 확인
- AI가 한 일: 로그와 연결 경로 조회, 원인 설명, 문서 정리
