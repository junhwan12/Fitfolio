# FITFOLIO

가진 옷으로 매일 입을 코디를 정하고 기록하는 개인 옷장 서비스입니다. 서비스를 만들면서 컨테이너, Git, 배포와 운영을 직접 익히는 것도 목표입니다.

현재는 내 컴퓨터에서 혼자 쓰는 개발 단계입니다.

## 할 수 있는 일

- 옷장에서 보유한 옷을 종류별로 보기
- 홈에서 아우터, 상의, 하의, 신발을 골라 코디 만들기
- 코디 저장과 수정, 하루 한 건의 착용 기록
- 옷 사진을 올리면 배경을 자동으로 제거

## 구조

![브라우저, web, api, db, cutout 컨테이너와 볼륨의 연결](docs/fitfolio/images/architecture.svg)

동작 흐름과 지금까지의 과정은 [한눈에 보기](docs/fitfolio/overview.md)에 정리했습니다.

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
| 사진 배경 제거 | rembg, U²-Net |

## 문서

- [한눈에 보기: 현재 구조와 흐름](docs/fitfolio/overview.md)
- [DB 구조(ERD)](docs/fitfolio/erd.md)
- [앞으로의 설계 초안](docs/fitfolio/architecture.md)
- [변경 기록](fitfolio/CHANGELOG.md)
- [테스트 기록](docs/fitfolio/test-results.md)
- [기술 선택 기록](docs/fitfolio/decisions/)
- [장애 기록](docs/fitfolio/troubleshooting/)
- [DB와 사진 백업과 복구](docs/fitfolio/operations/backup-restore.md)

화면 코드와 문서 초안은 AI 도구의 도움을 받아 작성하고, 컨테이너 설정과 실행, Git 작업은 직접 합니다.

## 이전 프로젝트

이 저장소는 운동 설명 영상을 만드는 기술 학습 프로젝트 **AI Workout Coach**로 시작했습니다. 생성된 영상의 품질과 GPU 자원 문제로 개발을 중단했습니다. 당시 코드와 설명은 [`ai-workout-coach-final` 태그](../../tree/ai-workout-coach-final)에서 볼 수 있습니다.
