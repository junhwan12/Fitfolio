# AI Workout Coach

운동 이름을 입력하면 운동 목적·방법·주의사항과 한국어 내레이션이 포함된 3컷 영상을 만드는 Gradio 앱입니다.

## 실행 준비

CUDA 지원 NVIDIA GPU, GPU 환경에 맞는 PyTorch, FFmpeg가 필요합니다. 첫 모델 다운로드와 Edge TTS 사용에는 네트워크 연결이 필요합니다.

```bash
git clone https://github.com/junhwan12/ai-workout-coach.git
cd ai-workout-coach
python3 -m venv .venv
source .venv/bin/activate
```

가상환경에 [PyTorch](https://pytorch.org/get-started/locally/)의 CUDA 빌드를 설치한 후 아래 명령을 실행합니다.

```bash
python -m pip install -r requirements.txt
python -c "import torch; assert torch.cuda.is_available(), 'CUDA unavailable'"
ffmpeg -version
python app.py
```

[Gradio 열기](http://127.0.0.1:7860) → 운동 이름 입력 → 영상 생성 → 화면과 `outputs/final.mp4` 확인. 앱은 기본적으로 `0.0.0.0:7860`에서 수신합니다. 로컬에서만 사용할 때는 `app.py`의 `server_name`을 `127.0.0.1`로 변경하세요.

## 코드 구조와 처리 순서

[app.py](app.py)의 `make_video()`가 전체 과정을 제어합니다. [requirements.txt](requirements.txt)에 Python 의존성이 있고, 중간 파일과 결과물은 `outputs/`에 저장됩니다.

| 단계 | 함수 | 처리 |
|---|---|---|
| 대본 | `create_workout_plan` | Qwen이 운동 설명과 장면별 프롬프트 생성 |
| 영상 | `release_gpu_memory`, `generate_video` | Qwen 메모리 정리 후 Wan2.1로 세 컷 생성 |
| 음성 | `generate_tts_sync` | Edge TTS로 컷별 한국어 음성 생성 |
| 편집 | `merge_video_audio`, `concat_videos` | FFmpeg로 음성과 영상을 결합해 MP4 출력 |

같은 출력 파일명을 재사용하므로 보관할 영상은 다음 실행 전에 복사하세요.

## GPU 메모리 관리

영상 생성 전에 Qwen 모델과 토크나이저 참조가 남아 있었습니다. 호출 함수에서 두 참조를 직접 제거한 뒤 [할당 메모리가 942 MiB에서 0 MiB로 줄어든 것을 확인했습니다](https://github.com/junhwan12/ai-workout-coach/commit/7e3433af91a59a60f9b3bea27780627816ffbf2b).

RTX 5050과 Qwen2.5-0.5B로 측정했으며 영상·음성·편집 단계는 대체 코드로 실행했습니다. T4에서 3B 모델과 Wan2.1을 함께 사용하는 전체 과정은 추가 검증이 필요합니다.

## 상세 가이드

<details>
<summary>설치와 실행</summary>

## 9. Installation

### 1. Python 환경 확인

```bash
python --version
```

### 2. GPU 확인

```bash
nvidia-smi
```

### 3. PyTorch 설치

PyTorch는 서버의 CUDA 환경에 맞는 GPU 빌드를 설치합니다.

예:

```bash
python -m pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu130
```

PyTorch 설치 후 확인:

```bash
python -c "import torch; print(torch.__version__); print(torch.version.cuda); print(torch.cuda.is_available()); print(torch.cuda.device_count())"
```

### 4. 프로젝트 의존성 설치

```bash
python -m pip install -r requirements.txt
```

### 5. import 확인

```bash
python -c "import torch, transformers, diffusers, gradio, edge_tts; print('ALL IMPORT OK')"
```

### 6. FFmpeg 확인

```bash
ffmpeg -version
```

Ubuntu에서 FFmpeg가 없다면:

```bash
sudo apt update
sudo apt install ffmpeg -y
```

### 7. 실행

```bash
python app.py
```

---

## 10. Hugging Face Models

모델 가중치를 GitHub 저장소에 직접 포함하지 않고 Hugging Face Model ID를 코드에 기록합니다.

### Qwen

```text
Qwen/Qwen2.5-3B-Instruct
```

### Wan2.1

```text
Wan-AI/Wan2.1-T2V-1.3B-Diffusers
```

첫 실행 시 모델 파일이 Hugging Face에서 다운로드될 수 있습니다.

</details>

<details>
<summary>모델과 GPU 메모리 관리</summary>

## 1. Project Overview

```text
User Input
    ↓
Qwen2.5-3B-Instruct
    ↓
Structured JSON
    ↓
3-Cut Storyboard
    ↓
Qwen Memory Release
    ↓
Wan2.1 T2V 1.3B
    ↓
CUT 1 / CUT 2 / CUT 3
    ↓
Edge TTS
    ↓
FFmpeg
    ↓
final.mp4
    ↓
Gradio
```

사용자는 `스쿼트`, `푸쉬업`, `런지` 등의 운동명을 입력하고 하나의 웹 UI에서 전체 생성 과정을 실행할 수 있습니다.

---

## 2. Core Features

### Multimodal AI Pipeline

서로 다른 AI 모델과 미디어 처리 도구를 하나의 자동화 Pipeline으로 연결했습니다.

```text
Text Input
    ↓
LLM
    ↓
Structured Data
    ↓
Text-to-Video
    ↓
Text-to-Speech
    ↓
Video Composition
    ↓
Web UI
```

단일 LLM 애플리케이션이 아니라 LLM, T2V, TTS, FFmpeg, Gradio를 연결하는 멀티모달 생성 시스템을 구현하는 것을 목표로 합니다.

---

### Structured JSON Generation

Qwen의 자연어 응답을 그대로 사용하지 않고 후속 Pipeline에서 사용할 수 있는 JSON 구조로 강제합니다.

예시:

```json
{
  "exercise": "Squat",
  "purpose": "Lower body strength",
  "method": "...",
  "caution": "...",
  "cut1": {
    "prompt": "...",
    "narration": "..."
  },
  "cut2": {
    "prompt": "...",
    "narration": "..."
  },
  "cut3": {
    "prompt": "...",
    "narration": "..."
  }
}
```

이 구조를 통해 운동 설명, 영상 Prompt, TTS용 나레이션을 분리합니다.

---

### 3-Cut Storyboard

각 운동은 다음 3개 컷으로 자동 구성됩니다.

```text
CUT 1
준비 자세
    ↓
CUT 2
핵심 운동 동작
    ↓
CUT 3
마무리 자세
```

각 컷에는 다음 데이터가 포함됩니다.

- 영어 Text-to-Video Prompt
- 한국어 Narration

---

### Sequential Model Loading

GPU VRAM이 제한된 환경에서 Qwen과 Wan2.1을 동시에 GPU에 상주시켜 사용하지 않습니다.

```text
Load Qwen
    ↓
Generate Workout Plan
    ↓
Delete Qwen
    ↓
Garbage Collection
    ↓
CUDA Cache Clear
    ↓
Load Wan2.1
    ↓
Generate Videos
```

Qwen과 Wan2.1의 모델 생명주기를 분리하여 GPU 메모리 충돌 가능성을 줄였습니다.

---

### Explicit Memory Management

Qwen 사용 후 모델을 로딩한 `make_video()`에서 모델 객체와 tokenizer의 참조를 제거한 뒤 GPU 메모리를 반환합니다.

```python
del model, tokenizer

gc.collect()

torch.cuda.empty_cache()
torch.cuda.ipc_collect()
```

다른 함수에 모델을 넘겨 그 안에서 `del`을 실행하면 호출한 쪽의 참조가 남아 메모리가 반환되지 않습니다.

이를 통해 다음 단계에서 사용할 GPU 메모리를 확보합니다.

---

### Lazy Loading

프로그램 시작 시 모든 모델을 로딩하지 않고 실제 요청이 발생한 시점에 모델을 로딩합니다.

```text
Application Start
    ↓
Wait
    ↓
User Request
    ↓
Load Qwen
    ↓
Generate JSON
    ↓
Release Qwen
    ↓
Load Wan2.1
```

이 구조는 애플리케이션 초기 GPU 점유량을 줄이고 모델의 생명주기를 명확하게 관리합니다.

---

### CPU Offloading

Wan2.1에는 CPU Offloading을 적용합니다.

```python
pipe.enable_sequential_cpu_offload()
```

Diffusers는 모델 구성요소를 필요에 따라 CPU로 offload하여 GPU 메모리 사용량을 줄이는 방식을 지원합니다.

---

## 3. AI Models

### LLM

```text
Qwen/Qwen2.5-3B-Instruct
```

역할:

- 운동 정보 분석
- 운동 목적 생성
- 운동 방법 생성
- 주의사항 생성
- 3컷 콘티 생성
- 영어 영상 Prompt 생성
- 한국어 나레이션 생성

Qwen 공식 예제는 Transformers의 `AutoTokenizer`, `AutoModelForCausalLM`, `apply_chat_template()`를 이용한 직접 추론 방식을 제공합니다.

---

### Text-to-Video

```text
Wan-AI/Wan2.1-T2V-1.3B-Diffusers
```

역할:

- Qwen이 생성한 영어 Prompt를 입력으로 영상 생성
- 3개의 운동 컷 생성

---

### Text-to-Speech

```text
Edge TTS
ko-KR-SunHiNeural
```

역할:

- Qwen이 생성한 한국어 나레이션을 음성 파일로 변환

---

### Video Processing

```text
FFmpeg
```

역할:

- 영상과 음성 결합
- 영상 인코딩
- 3개 컷 연결
- 최종 MP4 생성

---

## 4. GPU Environment

현재 개발 환경:

```text
OS
Ubuntu

Python
3.13.x

GPU
NVIDIA Tesla T4 × 2

VRAM
15 GB × 2

Development
VS Code / Jupyter

Infrastructure
NHN Cloud
```

각 T4의 VRAM은 별도로 관리됩니다. 두 GPU의 VRAM을 단순히 하나의 30GB VRAM처럼 사용할 수 있는 것은 아닙니다.

---

## 5. GPU Memory Optimization

이 프로젝트의 주요 기술적 포인트 중 하나는 제한된 VRAM에서 서로 다른 생성형 AI 모델을 순차적으로 실행하는 것입니다.

적용 전략:

```text
FP16
+
Sequential Model Loading
+
Lazy Loading
+
Explicit Model Deletion
+
Garbage Collection
+
CUDA Cache Clearing
+
CPU Offloading
```

핵심 원칙:

```text
Qwen과 Wan2.1을 동시에 GPU에 상주시켜 사용하지 않는다.
```

---

## 6. Video Configuration

현재 설정은 고품질 상용 영상 제작이 아니라 전체 Pipeline의 안정적인 실행과 시연을 우선합니다.

```text
Resolution
256 × 256

Frames
17

FPS
8

Inference Steps
10
```

17 frames를 8 FPS로 저장하면 한 컷의 영상 길이는 약 2.1초입니다.

따라서 현재 MVP에서는 각 컷의 나레이션을 지나치게 길게 생성하지 않도록 제한합니다.

---

## 7. Web Interface

Gradio를 사용하여 웹 기반 UI를 구현했습니다.

```text
┌─────────────────────────────┐
│       AI Workout Coach      │
├─────────────────────────────┤
│ 운동 이름                   │
│ [ 스쿼트                  ]  │
│                             │
│ [ AI 운동 영상 생성 ]       │
├─────────────────────────────┤
│ 운동 목적                   │
│ 운동 방법                   │
│ 주의사항                    │
│                             │
│       Final Video           │
└─────────────────────────────┘
```

사용자는 운동 이름만 입력하여 전체 Pipeline을 실행할 수 있습니다.

---

## 8. Project Structure

```text
ai-workout-coach/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
│
└── outputs/
```

`outputs/`는 생성된 영상과 음성 파일을 저장하는 디렉터리이며 GitHub에는 업로드하지 않습니다.

</details>

<details>
<summary>오류 대응과 알려진 한계</summary>

## 11. Error Handling & Troubleshooting

### `ModuleNotFoundError: No module named 'torch'`

현재 Python 환경에 PyTorch가 설치되지 않은 경우입니다.

```bash
python -m pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu130
```

### `ModuleNotFoundError: No module named 'gradio'`

프로젝트 의존성이 설치되지 않은 경우입니다.

```bash
python -m pip install -r requirements.txt
```

### `NameError: name 'tokenizer' is not defined`

모델 객체를 전역 변수로 관리하거나 삭제한 뒤 다시 참조하면 발생할 수 있습니다.

현재 구조에서는 `make_video()` 내부에서 Qwen을 로딩하고 `create_workout_plan()`에 tokenizer와 model을 명시적으로 전달합니다.

```python
tokenizer, model = load_qwen()

workout = create_workout_plan(
    exercise,
    tokenizer,
    model
)
```

### CUDA Out Of Memory

다음 항목을 우선 확인합니다.

```text
1. Qwen이 완전히 삭제되었는가
2. torch.cuda.empty_cache()가 실행되었는가
3. Wan2.1 CPU Offloading이 활성화되었는가
4. width / height / num_frames가 과도하지 않은가
5. 다른 프로세스가 GPU를 사용하고 있지 않은가
```

확인:

```bash
nvidia-smi
```

### `ffmpeg` 관련 오류

FFmpeg 설치 및 PATH를 확인합니다.

```bash
ffmpeg -version
```

### TTS 관련 오류

Edge TTS는 네트워크 접근이 필요할 수 있습니다. 서버에서 외부 네트워크가 제한되어 있으면 음성 생성 단계에서 실패할 수 있습니다.


### FFmpeg 실행 파일 관련 오류
FileNotFoundError: [Errno 2] No such file or directory: 'ffmpeg'

원인:
Ubuntu 서버에 FFmpeg 실행 파일이 설치되어 있지 않음.

해결:
```
sudo apt update
sudo apt install ffmpeg -y

확인:
ffmpeg -version
```
---

## 12. GPU OOM Issue and Resolution

### 발생한 오류

Wan2.1의 Prompt Encoding 단계에서 다음과 같은 CUDA Out Of Memory 오류가 발생할 수 있습니다.

```text
torch.OutOfMemoryError: CUDA out of memory
GPU 0 total capacity: 14.56 GiB
GPU 0 free memory: approximately 100 MiB
additional allocation: 160 MiB
```

실패 지점은 영상 생성 자체가 아니라 Wan2.1의 T5 Text Encoder를 GPU로 이동하는 단계입니다.

```text
Wan Pipeline
    ↓
encode_prompt()
    ↓
T5 Text Encoder
    ↓
Move to GPU
    ↓
CUDA OOM
```

### 원인

현재 개발 환경은 NVIDIA Tesla T4 15GB × 2이며, 하나의 GPU가 약 14.56 GiB의 사용 가능한 VRAM을 제공합니다.

Wan2.1 T2V 1.3B는 제한된 VRAM 환경에서 실행할 경우 모델 로딩과 Text Encoder 활성화 시 GPU 메모리 피크가 발생할 수 있습니다.

또한 두 개의 T4 GPU가 있다고 해서 각 GPU의 VRAM이 자동으로 하나의 30GB 메모리 공간처럼 합쳐지는 것은 아닙니다.

### 해결

Wan2.1 로딩 시:

```python
pipe.enable_sequential_cpu_offload()
```

를 사용하여 필요한 모듈만 순차적으로 GPU에 올립니다.

추가로 Prompt Encoding 부담을 줄이기 위해:

```python
max_sequence_length=128
```

을 사용합니다.

예:

```python
result = pipe(
    prompt=prompt,
    negative_prompt="blurry, low quality, distorted, deformed, bad anatomy, extra limbs, unnatural movement",
    width=256,
    height=256,
    num_frames=17,
    num_inference_steps=10,
    max_sequence_length=128,
    generator=generator
)
```

### OOM 발생 시 확인 순서

```text
1. 기존 app.py 프로세스 종료
2. nvidia-smi로 GPU 메모리 확인
3. Qwen 모델이 완전히 삭제되었는지 확인
4. torch.cuda.empty_cache() 실행 확인
5. Wan2.1에 sequential_cpu_offload 적용 확인
6. max_sequence_length를 128로 제한
7. 필요하면 num_frames를 17 → 9로 감소
8. 필요하면 height / width를 추가로 낮춤
```

GPU 상태 확인:

```bash
nvidia-smi
```

현재 프로세스를 종료한 후 GPU 메모리가 정상적으로 반환된 상태에서 다시 실행합니다.

```bash
python app.py
```

## 12. Known Limitations

### 1. TTS 길이와 영상 길이

현재 1개 컷의 영상은 약 2.1초입니다. 나레이션이 이보다 길면 현재 MVP 구현에서는 `-shortest` 옵션에 의해 영상 또는 오디오가 잘릴 수 있습니다.

향후 개선:

```text
TTS 길이에 맞춰 영상 길이 자동 조절
또는
나레이션 길이에 맞게 영상 프레임 수 자동 계산
```

### 2. 3개 영상 연결

현재 각 컷의 영상과 음성 포맷이 완전히 동일하지 않은 경우 FFmpeg의 stream copy 방식으로 연결할 때 문제가 발생할 수 있습니다.

향후에는 최종 concat 단계에서 재인코딩 방식의 concat filter를 사용하여 안정성을 높일 수 있습니다.

### 3. 운동 동작 일관성

Text-to-Video 모델 특성상 사람의 관절, 손발, 반복 운동 동작의 시간적 일관성이 완벽하지 않을 수 있습니다.

### 4. 낮은 해상도

현재 `256 × 256`은 Pipeline 테스트용 설정입니다.

Wan2.1 공식 모델 설명에서는 1.3B 모델이 더 높은 해상도도 지원하지만, 본 프로젝트에서는 GPU 자원과 실행 시간을 고려하여 낮은 해상도와 적은 프레임 수를 사용합니다.

---

## 13. Engineering Challenges

### Global State Dependency

초기 구현에서는 `tokenizer`를 전역 변수로 사용하면서 모델을 삭제한 이후 Gradio 이벤트에서 해당 객체를 다시 참조하는 문제가 발생했습니다.

대표적인 오류:

```text
NameError: name 'tokenizer' is not defined
```

해결:

```text
Global Model
    ↓
X

Function-level Model Lifecycle
    ↓
O
```

현재는:

```python
def load_qwen():
    ...

def create_workout_plan(exercise, tokenizer, model):
    ...

def make_video(exercise):
    tokenizer, model = load_qwen()

    workout = create_workout_plan(
        exercise,
        tokenizer,
        model
    )

    del model, tokenizer

    release_gpu_memory()
```

처럼 함수 단위로 모델의 생명주기를 관리합니다.

</details>

<details>
<summary>자동화와 저장소 관리</summary>

## 14. Automation

사용자 입력 하나로 다음 모든 과정이 자동 실행됩니다.

```text
Exercise Name
    ↓
Workout Analysis
    ↓
JSON Generation
    ↓
Storyboard Generation
    ↓
3 Videos Generation
    ↓
3 TTS Files Generation
    ↓
Video + Audio Merge
    ↓
Final Video Concatenation
    ↓
Gradio Output
```

---

## 15. Security

GitHub 저장소에는 다음 파일을 올리지 않습니다.

```text
*.pt
*.pth
*.ckpt
*.safetensors
*.bin

*.mp4
*.webm
*.mov
*.avi

*.mp3
*.wav
*.m4a

*.pem
.env
API Key
Access Token
SSH Private Key
```

`.gitignore`로 생성 결과물과 인증 정보를 제외합니다.

---

## 16. GitHub Upload

Git 초기화:

```bash
git init -b main
```

상태 확인:

```bash
git status
```

파일 추가:

```bash
git add app.py requirements.txt README.md .gitignore
```

커밋:

```bash
git commit -m "Initial commit: AI Workout Coach"
```

GitHub Repository 연결:

```bash
git remote add origin https://github.com/USERNAME/ai-workout-coach.git
```

원격 저장소 확인:

```bash
git remote -v
```

업로드:

```bash
git push -u origin main
```

이후 수정:

```bash
git add .
git commit -m "Update workout generation pipeline"
git push
```

---

## 17. GitHub Repository Structure

GitHub에는 다음 형태로 유지합니다.

```text
ai-workout-coach/
│
├── app.py
├── requirements.txt
├── README.md
└── .gitignore
```

모델 가중치와 생성 결과는 저장소에서 제외합니다.

</details>

<details>
<summary>기술 스택과 참고 자료</summary>

## 18. Tech Stack

| Category | Technology |
|---|---|
| Language | Python |
| LLM | Qwen2.5-3B-Instruct |
| Text-to-Video | Wan2.1 T2V 1.3B |
| TTS | Edge TTS |
| Video Processing | FFmpeg |
| Web UI | Gradio |
| Deep Learning | PyTorch |
| LLM Framework | Hugging Face Transformers |
| Video Framework | Hugging Face Diffusers |
| Development | VS Code / Jupyter |
| Infrastructure | NHN Cloud GPU |
| GPU | NVIDIA Tesla T4 |

---

## 19. Project Goal

이 프로젝트의 목표는 단순한 운동 챗봇이 아닙니다.

사용자가 운동 이름 하나를 입력하면:

```text
Input
→ LLM Analysis
→ Structured JSON
→ Storyboard
→ Text-to-Video
→ Text-to-Speech
→ Video Composition
→ Web UI
```

전체 과정을 자동화하여 운동 교육용 멀티모달 콘텐츠를 생성하는 AI Pipeline을 구현하는 것입니다.

특히 제한된 GPU 환경에서 서로 다른 생성형 AI 모델의 실행 순서와 메모리 생명주기를 관리하는 구조를 적용했습니다.

---

## 20. References

- Qwen2.5-3B-Instruct: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct
- Wan2.1 T2V 1.3B Diffusers: https://huggingface.co/Wan-AI/Wan2.1-T2V-1.3B-Diffusers
- Hugging Face Diffusers: https://huggingface.co/docs/diffusers/
- Gradio: https://www.gradio.app/
- FFmpeg: https://ffmpeg.org/

---

## 21. Current MVP Scope

현재 목표:

```text
[1] 운동명 입력
 ↓
[2] Qwen JSON 생성
 ↓
[3] Qwen 메모리 해제
 ↓
[4] Wan2.1 3컷 생성
 ↓
[5] Edge TTS
 ↓
[6] FFmpeg
 ↓
[7] final.mp4
 ↓
[8] Gradio 출력
```

우선순위는 고품질 영상보다 전체 Pipeline을 실제 GPU 환경에서 안정적으로 한 번 완주하는 것입니다.

</details>
