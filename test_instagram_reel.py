import os
import time
import shutil
import subprocess
from pathlib import Path

import requests

API_VERSION = "v27.0"
GRAPH_URL = f"https://graph.facebook.com/{API_VERSION}"

INSTAGRAM_ID = os.getenv("INSTAGRAM_ACCOUNT_ID", "").strip()
TOKEN = os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip()

VIDEO = Path(os.getenv(
    "INSTAGRAM_TEST_VIDEO", "output/reel_1.mp4"
))

FIXED_VIDEO = Path("output/instagram_ready.mp4")
CAPTION = Path("output/caption_1.txt")


def safe_text(value):
    text = str(value)
    return text.replace(TOKEN, "[REDACTED]") if TOKEN else text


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
        raise RuntimeError("Instagram network error") from None

    try:
        result = response.json()
    except ValueError:
        raise RuntimeError("Invalid API response") from None

    if not response.ok or "error" in result:
        print("HTTP Status:", response.status_code)
        print("API Error:", safe_text(result))
        raise RuntimeError("Instagram API request failed")

    return result


def prepare_video():

    print("STEP 0: Preparing Instagram Video")

    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg is not installed")

    FIXED_VIDEO.parent.mkdir(parents=True, exist_ok=True)

    command = [
        "ffmpeg",
        "-y",
        "-i", str(VIDEO),
        "-map", "0:v:0",
        "-map", "0:a:0?",
        "-vf",
        "scale=1080:1920:force_original_aspect_ratio=decrease,"
        "pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1",
        "-c:v", "libx264",
        "-preset", "fast",
        "-profile:v", "high",
        "-level:v", "4.1",
        "-pix_fmt", "yuv420p",
        "-r", "30",
        "-crf", "23",
        "-maxrate", "8M",
        "-bufsize", "16M",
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

    return FIXED_VIDEO


def main():

    print("=" * 50)
    print("RK GAUTAM INSTAGRAM REEL TEST")
    print("=" * 50)

    if not INSTAGRAM_ID or not TOKEN:
        raise RuntimeError("Instagram credentials missing")

    if not VIDEO.is_file():
        raise FileNotFoundError(VIDEO)

    video = prepare_video()

    video_bytes = video.read_bytes()
    file_size = len(video_bytes)

    if not file_size:
        raise RuntimeError("Video file is empty")

    print("Video File:", video)
    print("Video Size:", file_size)
    print("Video Size MB:", round(file_size / 1048576, 2))

    caption = (
        CAPTION.read_text(encoding="utf-8").strip()
        if CAPTION.is_file()
        else "Stay positive and keep moving forward."
    )

    # STEP 1: Create Container

    print("STEP 1: Creating Reel Container")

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
        raise RuntimeError("Invalid Instagram upload URL")

    print("Reel Container Created:", container_id)

    # STEP 2: Upload Video

    print("STEP 2: Uploading Video")

    try:
        response = requests.post(
            upload_url,
            headers={
                "Authorization": f"OAuth {TOKEN}",
                "offset": "0",
                "file_size": str(file_size),
                "Content-Length": str(file_size),
                "Content-Type": "application/octet-stream"
            },
            data=video_bytes,
            timeout=600,
            allow_redirects=False
        )
    except requests.RequestException:
        raise RuntimeError("Video upload network error") from None

    print("Upload HTTP Status:", response.status_code)
    print("Upload Response:", safe_text(response.text[:2000]))

    if not response.ok:

        try:
            status = api_request(
                "GET",
                container_id,
                {
                    "fields": "status_code,status",
                    "access_token": TOKEN
                }
            )
            print("Container Details:", safe_text(status))
        except RuntimeError:
            print("Container details unavailable")

        raise RuntimeError("Instagram video upload failed")

    if response.json().get("success") is not True:
        raise RuntimeError("Upload not confirmed")

    print("Reel Upload SUCCESS")

    # STEP 3: Processing Status

    print("STEP 3: Checking Reel Status")

    for attempt in range(20):

        result = api_request(
            "GET",
            container_id,
            {
                "fields": "status_code,status",
                "access_token": TOKEN
            }
        )

        status = result.get("status_code")

        print(f"Attempt {attempt + 1}/20:", status)

        if status == "FINISHED":
            break

        if status == "PUBLISHED":
            print("Reel Already Published")
            return

        if status in ("ERROR", "EXPIRED"):
            print("Processing Details:", safe_text(result))
            raise RuntimeError(f"Reel status: {status}")

        time.sleep(30)

    else:
        raise RuntimeError("Reel processing timeout")

    # STEP 4: Publish Reel

    print("STEP 4: Publishing Reel")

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


if __name__ == "__main__":
    main()
