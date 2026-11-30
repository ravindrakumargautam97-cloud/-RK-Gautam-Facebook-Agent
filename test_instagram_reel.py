import os
import time
import shutil
import subprocess
from pathlib import Path

import requests

API_VERSION = "v27.0"
GRAPH_URL = f"https://graph.facebook.com/{API_VERSION}"

INSTAGRAM_ID = os.getenv(
    "INSTAGRAM_ACCOUNT_ID", ""
).strip()

TOKEN = os.getenv(
    "INSTAGRAM_ACCESS_TOKEN", ""
).strip()

VIDEO = Path(os.getenv(
    "INSTAGRAM_TEST_VIDEO", "output/reel_1.mp4"
))

FIXED_VIDEO = Path("output/instagram_ready.mp4")
CAPTION = Path("output/caption_1.txt")


def safe_text(value):
    text = str(value)
    return text.replace(
        TOKEN, "[REDACTED]"
    ) if TOKEN else text


def api_request(method, endpoint, params):

    try:
        response = requests.request(
            method,
            f"{GRAPH_URL}/{endpoint}",
            params=params if method == "GET" else None,
            data=params if method == "POST" else None,
            timeout=60
        )

    except requests.RequestException:
        raise RuntimeError(
            "Instagram network error"
        ) from None

    try:
        result = response.json()
    except ValueError:
        raise RuntimeError(
            "Invalid API response"
        ) from None

    if not response.ok or "error" in result:
        print("HTTP Status:", response.status_code)
        print("API Error:", safe_text(result))
        raise RuntimeError("Instagram API failed")

    return result


def prepare_video():

    print("STEP 1: Preparing Original Reel")

    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg not installed")

    if not VIDEO.is_file():
        raise FileNotFoundError(VIDEO)

    FIXED_VIDEO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    command = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel", "error",

        "-i", str(VIDEO),

        "-map", "0:v:0",
        "-map", "0:a:0?",

        "-vf",
        "scale=720:1280:force_original_aspect_ratio=decrease,"
        "pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1",

        "-c:v", "libx264",
        "-profile:v", "main",
        "-level:v", "3.1",
        "-pix_fmt", "yuv420p",
        "-preset", "fast",

        "-r", "30",
        "-b:v", "1500k",
        "-maxrate", "2000k",
        "-bufsize", "4000k",

        "-g", "60",
        "-bf", "0",

        "-c:a", "aac",
        "-b:a", "128k",
        "-ar", "48000",
        "-ac", "2",

        "-movflags", "+faststart",

        str(FIXED_VIDEO)
    ]

    subprocess.run(command, check=True)

    if not FIXED_VIDEO.is_file():
        raise RuntimeError("Video conversion failed")

    print("Video Conversion SUCCESS")
    print("Video File:", FIXED_VIDEO)
    print("Video Size:", FIXED_VIDEO.stat().st_size)

    return FIXED_VIDEO


def check_container(container_id):

    return api_request(
        "GET",
        container_id,
        {
            "fields": "status_code,status",
            "access_token": TOKEN
        }
    )


def main():

    print("=" * 50)
    print("RK GAUTAM INSTAGRAM REEL PUBLISH")
    print("REAL PUBLISHING ENABLED")
    print("=" * 50)

    if not INSTAGRAM_ID or not TOKEN:
        raise RuntimeError(
            "Instagram credentials missing"
        )

    video = prepare_video()

    video_bytes = video.read_bytes()
    file_size = len(video_bytes)

    if not file_size:
        raise RuntimeError("Empty video file")

    caption = (
        CAPTION.read_text(
            encoding="utf-8"
        ).strip()
        if CAPTION.is_file()
        else (
            "Believe in yourself. "
            "Keep moving forward.\n\n"
            "#Motivation #PositiveThinking "
            "#RKGautam #DailyMotivation"
        )
    )

    # STEP 2: Create Reel Container

    print("STEP 2: Creating Reel Container")

    result = api_request(
        "POST",
        f"{INSTAGRAM_ID}/media",
        {
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": caption,
            "share_to_feed": "true",
            "access_token": TOKEN
        }
    )

    container_id = result["id"]
    upload_url = result.get("uri", "")

    if not upload_url.startswith(
        "https://rupload.facebook.com/"
    ):
        raise RuntimeError("Invalid Upload URL")

    print("Container ID:", container_id)
    print("Container Creation SUCCESS")

    # STEP 3: Upload Video

    print("STEP 3: Uploading Original Reel")

    headers = {
        "Authorization": f"OAuth {TOKEN}",
        "offset": "0",
        "file_size": str(file_size)
    }

    try:
        response = requests.post(
            upload_url,
            headers=headers,
            data=video_bytes,
            timeout=300,
            allow_redirects=False
        )

    except requests.RequestException:
        raise RuntimeError(
            "Upload network error"
        ) from None

    print("Upload HTTP Status:", response.status_code)
    print("Upload Response:", safe_text(response.text))

    # STEP 4: Check Processing Status

    print("STEP 4: Checking Reel Status")

    for attempt in range(20):

        result = check_container(container_id)

        status = result.get("status_code")

        print(
            f"Attempt {attempt + 1}/20:",
            safe_text(result)
        )

        if status == "FINISHED":
            print("Video Processing SUCCESS")
            break

        if status == "PUBLISHED":
            print("Reel Already Published")
            return

        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(
                f"Instagram Processing Failed: "
                f"{safe_text(result)}"
            )

        if attempt < 19:
            time.sleep(30)

    else:
        raise RuntimeError(
            "Instagram processing not confirmed"
        )

    # STEP 5: Publish Reel

    print("STEP 5: Publishing Instagram Reel")

    result = api_request(
        "POST",
        f"{INSTAGRAM_ID}/media_publish",
        {
            "creation_id": container_id,
            "access_token": TOKEN
        }
    )

    media_id = result.get("id")

    if not media_id:
        raise RuntimeError("Publishing ID missing")

    print("=" * 50)
    print("INSTAGRAM REEL PUBLISH SUCCESS")
    print("Media ID:", media_id)
    print("=" * 50)

    # STEP 6: Verify Published Reel

    result = api_request(
        "GET",
        media_id,
        {
            "fields": "id,media_type,permalink",
            "access_token": TOKEN
        }
    )

    print("Published Reel:", safe_text(result))
    print("Reel Link:", result.get("permalink"))


if __name__ == "__main__":
    main()
