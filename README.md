# FITFOLIO

가진 옷으로 매일 입을 코디를 정하고 기록하는 개인 옷장 서비스입니다. 서비스를 만들면서 컨테이너, Git, 배포와 운영을 직접 익히는 것도 목표입니다.

현재는 프로토타입입니다. 옷장은 DB에 등록한 실제 옷을 보여주고, 코디는 예시 의류를 사용해 브라우저에만 저장합니다.

## 할 수 있는 일

- 옷장에서 보유한 옷을 종류별로 보기
- LOOK과 GRID에서 코디를 보고 품목별로 교체
- 코디 저장과 하루 한 건의 착용 기록
- 신체 치수를 입력해 기장과 가슴 여유를 근사값으로 확인

## 실행 방법

Podman과 podman-compose가 필요합니다.

```bash
cd fitfolio
cp .env.example .env           # 처음 한 번. POSTGRES_PASSWORD를 채운다
podman-compose up -d --build
```

http://localhost:5173 에서 확인합니다. 자세한 내용은 [`fitfolio/README.md`](fitfolio/README.md)에 있습니다.

## 사용 기술

| 구분 | 기술 |
|---|---|
| 화면 | React, TypeScript, Vite |
| 개발 환경 | WSL2 Ubuntu 24.04, rootless Podman, podman-compose |
| 백엔드 | Python, FastAPI |
| 데이터베이스 | PostgreSQL 18 |

## 문서

- [설계](docs/fitfolio/architecture.md)
- [변경 기록](fitfolio/CHANGELOG.md)
- [테스트 기록](docs/fitfolio/test-results.md)
- [장애 기록](docs/fitfolio/troubleshooting/)
- [DB와 사진 백업과 복구](docs/fitfolio/operations/backup-restore.md)

화면 코드와 문서 초안은 AI 도구의 도움을 받아 작성하고, 컨테이너 설정과 실행, Git 작업은 직접 합니다.

## 이전 프로젝트

이 저장소는 운동 설명 영상을 만드는 기술 학습 프로젝트 **AI Workout Coach**로 시작했습니다. 생성된 영상의 품질과 GPU 자원 문제로 개발을 중단했습니다. 당시 코드와 설명은 [`ai-workout-coach-final` 태그](../../tree/ai-workout-coach-final)에서 볼 수 있습니다.
