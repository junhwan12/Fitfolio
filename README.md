# FITFOLIO · AI Workout Coach

이 저장소에는 두 프로젝트가 있습니다.

| 프로젝트 | 상태 | 위치 |
|---|---|---|
| **FITFOLIO**: 개인 옷장과 코디 서비스 | 개발 중 | [`fitfolio/`](fitfolio/README.md) |
| **AI Workout Coach**: 운동 설명 영상 생성 | 개발 중단 | [`app.py`](app.py) |

## FITFOLIO

가진 옷으로 매일 입을 코디를 정하고 기록하는 서비스입니다. 현재는 브라우저에서만 동작하는 프로토타입입니다.

- [실행 방법](fitfolio/README.md)
- [설계 문서](docs/fitfolio/architecture.md)
- [변경 기록](fitfolio/CHANGELOG.md)
- [테스트 기록](docs/fitfolio/test-results.md)

## AI Workout Coach

운동 이름을 입력하면 설명과 한국어 음성이 들어간 짧은 영상을 만드는 실험입니다.

```
운동 이름 → Qwen2.5 (대본) → Wan2.1 (영상) → Edge TTS (음성) → FFmpeg (합치기)
```

### 개발을 중단한 이유

- 생성된 영상의 품질이 운동 동작을 안내하기에 부족했습니다.
- 영상 생성에 필요한 GPU 자원을 감당하기 어려웠습니다.

### 진행 방식

생성형 AI 모델을 직접 실행해 보려고 혼자 진행한 기술 학습 프로젝트입니다. 클라우드 GPU 서버를 준비하고 필요한 패키지를 설치해 실행했으며, 코드는 AI 도구의 도움을 많이 받아 작성했습니다.

### 배운 점

동작하는 코드를 얻는 것과 원리를 이해하는 것은 다르다는 점을 배웠습니다. FITFOLIO에서는 환경 구성, Git, 컨테이너 작업을 직접 수행하고 기록합니다.

개발 중단 시점의 코드와 상세 설명은 [`ai-workout-coach-final`](https://github.com/junhwan12/ai-workout-coach/tree/ai-workout-coach-final) 태그에 있습니다.
