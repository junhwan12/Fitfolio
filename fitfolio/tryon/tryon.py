"""홈의 "입어보기"가 남긴 요청을 하나씩 가져와 Codex로 착용 사진을 만든다.

컨테이너 밖에서 실행한다. ChatGPT 로그인 정보(~/.codex)를 컨테이너에 넣지 않기 위해서다.
API 키를 쓰지 않으므로 ChatGPT 요금제의 한도만 쓴다.
"""

import json
import os
import subprocess
import time
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from PIL import Image

API = os.environ.get("FITFOLIO_API", "http://127.0.0.1:8000") + "/api/"
# 체형은 개인정보라 저장소 밖에 둔다. 예: 성인 남성, 키 000cm, 보통 체격
BODY = Path.home() / ".config/fitfolio/body.txt"
WAIT = 3  # 새 요청을 확인하는 간격(초)
LIMIT = 480  # 이 시간(초) 안에 끝나지 않으면 멈춘다. API가 다시 맡기는 10분보다 짧아야 한다
SLOTS = {
    "outer": "아우터",
    "inner": "아우터 안이나 상의 위에 겹쳐 입은 옷",
    "top": "상의",
    "bottom": "하의",
    "shoes": "신발",
}
PROMPT = """$imagegen 첨부한 옷 사진을 참고해 착용 사진 한 장을 만들어 줘.

사진 순서: {order}

- 모델: {body}
- 얼굴은 나오지 않게 턱 아래부터 발끝까지 전신
- 사진의 옷을 모두 입고, 아우터가 있으면 앞을 열어 안의 옷이 보이게
- 옷의 색, 로고, 길이, 통, 질감은 사진 그대로. 없는 무늬나 글자를 더하지 않기
- 옷 사진에 함께 찍힌 사람, 다른 옷, 배경은 무시하기
- 밝은 회색 배경, 정면, 팔을 내리고 자연스럽게 선 자세
- 세로 사진

완성한 사진은 지금 폴더에 result.png로 복사해 줘. 다른 파일은 만들지 마.
"""


def call(path, method="GET", body=None):
    with urlopen(Request(API + path, body, method=method), timeout=30) as response:
        return response.read()


def make(photos: dict[str, str]) -> bytes:
    """옷 사진으로 착용 사진을 만들어 JPG로 돌려준다."""
    slots = [slot for slot in SLOTS if slot in photos]
    with TemporaryDirectory() as folder:
        for slot in slots:
            with Image.open(BytesIO(call("photos/" + photos[slot]))) as photo:
                photo = photo.convert("RGBA")
            # 배경을 뺀 사진은 투명해서 흰 바탕에 올린다
            white = Image.new("RGBA", photo.size, "white")
            white.alpha_composite(photo)
            white.convert("RGB").save(f"{folder}/{slot}.png")
        prompt = PROMPT.format(
            order=", ".join(f"{i} {SLOTS[slot]}" for i, slot in enumerate(slots, 1)),
            body=BODY.read_text("utf-8").strip() if BODY.exists() else "성인, 보통 체격",
        )
        command = ["codex", "exec", "--ephemeral", "--ignore-user-config", "--skip-git-repo-check"]
        command += ["--sandbox", "workspace-write", "-", "-i", ",".join(f"{x}.png" for x in slots)]
        # API 키가 있으면 요금이 따로 나오므로 넘기지 않는다
        env = {k: v for k, v in os.environ.items() if k not in ("OPENAI_API_KEY", "CODEX_API_KEY")}
        done = subprocess.run(
            command,
            input=prompt,
            cwd=folder,
            env=env,
            timeout=LIMIT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        result = Path(folder, "result.png")
        if not result.exists():
            raise RuntimeError(done.stdout[-1500:])
        with Image.open(result) as image:
            image = image.convert("RGB")
        image.thumbnail((1500, 1500))
        output = BytesIO()
        image.save(output, "JPEG", quality=88)
        return output.getvalue()


def main():
    print("입어보기 요청을 기다리는 중", flush=True)
    while True:
        try:
            job = json.loads(call("tryons/next", "POST"))
        except OSError as error:
            print(f"API를 기다리는 중: {error}", flush=True)
            job = None
        if not job:
            time.sleep(WAIT)
            continue
        path, start = f"tryons/{job['id']}/", time.monotonic()
        print(f"{job['id']}번 만드는 중", flush=True)
        try:
            call(path + "photo", "PUT", make(job["photos"]))
            print(f"{job['id']}번 완료, {time.monotonic() - start:.0f}초", flush=True)
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
            print(f"{job['id']}번 실패: {error}", flush=True)
            try:
                call(path + "failed", "POST")
            except OSError:
                pass  # 알리지 못해도 10분 뒤 다시 맡는다


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
