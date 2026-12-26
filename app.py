import os
import gc
import json
import subprocess

import torch
import gradio as gr
import edge_tts

from transformers import AutoTokenizer, AutoModelForCausalLM
from diffusers import DiffusionPipeline
from diffusers.utils import export_to_video


# =========================================================
# 1. 기본 설정
# =========================================================

QWEN_MODEL = "Qwen/Qwen2.5-3B-Instruct"
WAN_MODEL = "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"

OUTPUT_DIR = "outputs"

VIDEO_WIDTH = 256
VIDEO_HEIGHT = 256
VIDEO_FRAMES = 17
VIDEO_STEPS = 10
VIDEO_FPS = 8

TTS_VOICE = "ko-KR-SunHiNeural"

os.makedirs(OUTPUT_DIR, exist_ok=True)


# =========================================================
# 2. GPU 상태 확인
# =========================================================

def print_gpu_status():
    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        total_vram = torch.cuda.get_device_properties(0).total_memory / 1024**3

        print(f"GPU: {gpu_name}")
        print(f"VRAM: {total_vram:.2f} GB")
    else:
        print("CUDA GPU를 사용할 수 없습니다.")


# =========================================================
# 3. Qwen 로딩
# =========================================================

def load_qwen():
    print("\n[1/7] Qwen 모델 로딩 중...")

    tokenizer = AutoTokenizer.from_pretrained(
        QWEN_MODEL
    )

    model = AutoModelForCausalLM.from_pretrained(
        QWEN_MODEL,
        torch_dtype=torch.float16,
        device_map="auto"
    )

    print("Qwen 로딩 완료")

    return tokenizer, model


# =========================================================
# 4. Qwen으로 운동 정보 + 영상 콘티 생성
# =========================================================

def create_workout_plan(exercise, tokenizer, model):
    print("\n[2/7] 운동 정보 생성 중...")

    system_prompt = """
당신은 전문 운동 코치이자 AI 영상 기획자다.

사용자가 입력한 운동을 분석하여 반드시 JSON 형식으로만 답변하라.

운동 영상은 총 3개의 컷으로 구성한다.

cut1:
준비 자세

cut2:
핵심 운동 동작

cut3:
마무리 자세

각 컷에는 반드시 다음 두 항목이 있어야 한다.

prompt:
Wan2.1 Text-to-Video 모델에 사용할 영어 영상 생성 프롬프트

narration:
한국어 나레이션

영상 프롬프트는 실제 사람의 자연스러운 운동 동작을 표현해야 한다.

JSON 이외의 설명은 절대 출력하지 마라.

다음 형식을 정확하게 따른다.

{
    "exercise": "운동 이름",
    "purpose": "운동 목적",
    "method": "운동 방법",
    "caution": "주의사항",
    "cut1": {
        "prompt": "English video prompt",
        "narration": "한국어 나레이션"
    },
    "cut2": {
        "prompt": "English video prompt",
        "narration": "한국어 나레이션"
    },
    "cut3": {
        "prompt": "English video prompt",
        "narration": "한국어 나레이션"
    }
}
"""

    user_prompt = f"""
운동 이름:
{exercise}

이 운동을 초보자가 따라 할 수 있도록 분석하라.

나레이션은 각 컷마다 약 1~2문장으로 작성하고
전체 영상의 흐름이 자연스럽게 이어지도록 작성하라.
"""

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": user_prompt
        }
    ]

    inputs = tokenizer.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt"
    )

    inputs = {
        key: value.to(model.device)
        for key, value in inputs.items()
    }

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=1000,
            do_sample=False
        )

    generated_tokens = outputs[
        0
    ][
        inputs["input_ids"].shape[-1]:
    ]

    response = tokenizer.decode(
        generated_tokens,
        skip_special_tokens=True
    ).strip()

    print("\nQwen RAW 응답:")
    print(response)

    # -----------------------------------------------------
    # Markdown 코드 블록이 섞여 있어도 제거
    # -----------------------------------------------------

    response = response.replace(
        "```json",
        ""
    )

    response = response.replace(
        "```",
        ""
    )

    response = response.strip()

    try:
        workout = json.loads(response)

    except json.JSONDecodeError as e:

        print("\nJSON 파싱 실패")
        print(response)

        raise RuntimeError(
            f"Qwen JSON 파싱 실패: {e}"
        )

    print("\nJSON 생성 완료")

    return workout


# =========================================================
# 5. GPU 메모리 반환
# =========================================================

# 호출하기 전에 모델을 가리키는 변수를 모두 지워야 한다.
# 참조가 하나라도 남아 있으면 GPU 메모리는 반환되지 않는다.
def release_gpu_memory():
    print("\n[3/7] Qwen 메모리 해제 중...")

    gc.collect()

    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.ipc_collect()

    print("Qwen 메모리 해제 완료")


# =========================================================
# 6. Wan2.1 Lazy Loading
# =========================================================

wan_pipe = None


def load_wan():
    global wan_pipe

    if wan_pipe is not None:
        return wan_pipe

    wan_pipe = DiffusionPipeline.from_pretrained(
        WAN_MODEL,
        torch_dtype=torch.float16
    )

    wan_pipe.enable_sequential_cpu_offload()

    return wan_pipe


# =========================================================
# 7. 영상 1개 생성
# =========================================================

def generate_video(prompt, output_path, seed=None):

    pipe = load_wan()

    print("\n영상 생성:")
    print(prompt)

    generator = None

    if seed is not None:
        generator = torch.Generator(
            device="cuda"
        ).manual_seed(seed)

    result = pipe(
    prompt=prompt,
    negative_prompt="blurry, low quality, distorted, deformed, bad anatomy, extra limbs, unnatural movement",
    width=VIDEO_WIDTH,
    height=VIDEO_HEIGHT,
    num_frames=VIDEO_FRAMES,
    num_inference_steps=VIDEO_STEPS,
    max_sequence_length=128,
    generator=generator
    )

    export_to_video(
        result.frames[0],
        output_path,
        fps=VIDEO_FPS
    )

    print(
        f"영상 저장 완료: {output_path}"
    )

    return output_path


# =========================================================
# 8. Edge TTS
# =========================================================

async def generate_tts(text, output_path):

    print("\nTTS 생성:")
    print(text)

    communicate = edge_tts.Communicate(
        text=text,
        voice=TTS_VOICE
    )

    await communicate.save(
        output_path
    )

    print(
        f"TTS 저장 완료: {output_path}"
    )

    return output_path


# =========================================================
# 9. FFmpeg 영상 + 음성 결합
# =========================================================

def merge_video_audio(
    video_path,
    audio_path,
    output_path
):

    command = [
        "ffmpeg",
        "-y",

        "-i",
        video_path,

        "-i",
        audio_path,

        "-c:v",
        "libx264",

        "-c:a",
        "aac",

        "-pix_fmt",
        "yuv420p",

        "-shortest",

        output_path
    ]

    subprocess.run(
        command,
        check=True
    )

    print(
        f"영상 + 음성 결합 완료: {output_path}"
    )

    return output_path


# =========================================================
# 10. 3개 영상 연결
# =========================================================

def concat_videos(
    video_paths,
    output_path
):

    concat_file = os.path.join(
        OUTPUT_DIR,
        "concat.txt"
    )

    with open(
        concat_file,
        "w",
        encoding="utf-8"
    ) as f:

        for video_path in video_paths:

            absolute_path = os.path.abspath(
                video_path
            )

            f.write(
                f"file '{absolute_path}'\n"
            )

    command = [
        "ffmpeg",
        "-y",

        "-f",
        "concat",

        "-safe",
        "0",

        "-i",
        concat_file,

        "-c",
        "copy",

        output_path
    ]

    subprocess.run(
        command,
        check=True
    )

    print(
        f"최종 영상 생성 완료: {output_path}"
    )

    return output_path


# =========================================================
# 11. 전체 Pipeline
# =========================================================

def make_video(exercise):

    exercise = exercise.strip()

    if not exercise:
        raise gr.Error(
            "운동 이름을 입력하세요."
        )

    print("\n")
    print("=" * 60)
    print(
        f"AI Workout Coach 실행: {exercise}"
    )
    print("=" * 60)

    # -----------------------------------------------------
    # STEP 1
    # Qwen 로딩
    # -----------------------------------------------------

    tokenizer, model = load_qwen()

    # -----------------------------------------------------
    # STEP 2
    # 운동 정보 + 콘티 생성
    # -----------------------------------------------------

    workout = create_workout_plan(
        exercise,
        tokenizer,
        model
    )

    # -----------------------------------------------------
    # Qwen 결과 확인
    # -----------------------------------------------------

    print("\n==============================")
    print("운동 정보")
    print("==============================")

    print(
        "운동:",
        workout["exercise"]
    )

    print(
        "목적:",
        workout["purpose"]
    )

    print(
        "방법:",
        workout["method"]
    )

    print(
        "주의:",
        workout["caution"]
    )

    # -----------------------------------------------------
    # STEP 3
    # Qwen 완전 제거
    # -----------------------------------------------------

    del model, tokenizer

    release_gpu_memory()

    # -----------------------------------------------------
    # STEP 4
    # 3개 영상 생성
    # -----------------------------------------------------

    generated_videos = []

    for i in range(1, 4):

        cut = workout[f"cut{i}"]

        video_path = os.path.join(
            OUTPUT_DIR,
            f"cut{i}.mp4"
        )

        print(
            f"\nCUT {i} 생성"
        )

        generate_video(
            prompt=cut["prompt"],
            output_path=video_path,
            seed=42 + i
        )

        generated_videos.append(
            video_path
        )

    # -----------------------------------------------------
    # STEP 5
    # TTS 생성
    # -----------------------------------------------------

    print("\n[5/7] 한국어 TTS 생성 중...")

    voice_videos = []

    for i in range(1, 4):

        cut = workout[f"cut{i}"]

        audio_path = os.path.join(
            OUTPUT_DIR,
            f"cut{i}.mp3"
        )

        generate_tts_sync(
            cut["narration"],
            audio_path
        )

        video_path = os.path.join(
            OUTPUT_DIR,
            f"cut{i}.mp4"
        )

        merged_path = os.path.join(
            OUTPUT_DIR,
            f"cut{i}_voice.mp4"
        )

        merge_video_audio(
            video_path,
            audio_path,
            merged_path
        )

        voice_videos.append(
            merged_path
        )

    # -----------------------------------------------------
    # STEP 6
    # 3개 영상 연결
    # -----------------------------------------------------

    print("\n[6/7] 3개 영상 연결 중...")

    final_path = os.path.join(
        OUTPUT_DIR,
        "final.mp4"
    )

    concat_videos(
        voice_videos,
        final_path
    )

    print("\n[7/7] Pipeline 완료")

    print(
        f"\n최종 영상: {final_path}"
    )

    return (
        workout["purpose"],
        workout["method"],
        workout["caution"],
        final_path
    )


# =========================================================
# 12. Edge TTS 동기 실행용 함수
# =========================================================

def generate_tts_sync(
    text,
    output_path
):

    import asyncio

    return asyncio.run(
        generate_tts(
            text,
            output_path
        )
    )


# =========================================================
# 13. Gradio UI
# =========================================================

with gr.Blocks(
    title="AI Workout Coach"
) as demo:

    gr.Markdown(
        """
# AI Workout Coach

운동 이름을 입력하면

Qwen → 운동 분석 → 3컷 콘티 → Wan2.1 영상 생성
→ Edge TTS → FFmpeg → 최종 영상

Pipeline을 자동으로 실행합니다.
"""
    )

    exercise_input = gr.Textbox(
        label="운동 이름",
        placeholder="예: 스쿼트",
        value="스쿼트"
    )

    generate_button = gr.Button(
        "AI 운동 영상 생성"
    )

    purpose_output = gr.Textbox(
        label="운동 목적"
    )

    method_output = gr.Textbox(
        label="운동 방법"
    )

    caution_output = gr.Textbox(
        label="주의사항"
    )

    video_output = gr.Video(
        label="AI Workout Video"
    )

    generate_button.click(
        fn=make_video,
        inputs=exercise_input,
        outputs=[
            purpose_output,
            method_output,
            caution_output,
            video_output
        ]
    )


# =========================================================
# 14. 프로그램 시작
# =========================================================

if __name__ == "__main__":

    print_gpu_status()

    demo.queue(
        default_concurrency_limit=1
    )

    demo.launch(
        server_name="0.0.0.0",
        server_port=7860
    )