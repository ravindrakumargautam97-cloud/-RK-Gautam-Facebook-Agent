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

VIDEO = Path("output/instagram_diagnostic.mp4")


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


def create_test_video():

    print("STEP 1: Creating Diagnostic Video")

    if not shutil.which("ffmpeg"):
        raise RuntimeError("FFmpeg not installed")

    VIDEO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    command = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel", "error",

        "-f", "lavfi",
        "-i", "testsrc2=size=720x1280:rate=30",

        "-f", "lavfi",
        "-i", "sine=frequency=440:sample_rate=48000",

        "-t", "10",

        "-c:v", "libx264",
        "-profile:v", "main",
        "-level:v", "3.1",
        "-pix_fmt", "yuv420p",
        "-preset", "fast",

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
        "-shortest",

        str(VIDEO)
    ]

    subprocess.run(command, check=True)

    if not VIDEO.is_file():
        raise RuntimeError("Video creation failed")

    print("Test Video Created SUCCESS")
    print("Video File:", VIDEO)
    print("Video Size:", VIDEO.stat().st_size)

    if shutil.which("ffprobe"):
        subprocess.run([
            "ffprobe",
            "-v", "error",
            "-show_streams",
            "-show_format",
            str(VIDEO)
        ], check=True)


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
    print("RK GAUTAM INSTAGRAM DIAGNOSTIC")
    print("PUBLISHING DISABLED")
    print("=" * 50)

    if not INSTAGRAM_ID or not TOKEN:
        raise RuntimeError(
            "Instagram credentials missing"
        )

    create_test_video()

    video_bytes = VIDEO.read_bytes()
    file_size = len(video_bytes)

    if not file_size:
        raise RuntimeError("Empty video file")

    # STEP 2: Create Reel Container

    print("STEP 2: Creating Reel Container")

    result = api_request(
        "POST",
        f"{INSTAGRAM_ID}/media",
        {
            "media_type": "REELS",
            "upload_type": "resumable",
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

    print("STEP 3: Uploading Diagnostic Video")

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

    upload_ok = response.ok

    # STEP 4: Check Processing Status

    print("STEP 4: Checking Container Status")

    for attempt in range(10):

        result = check_container(container_id)

        status = result.get("status_code")

        print(
            f"Attempt {attempt + 1}/10:",
            safe_text(result)
        )

        if status == "FINISHED":

            print("=" * 50)
            print("INSTAGRAM DIAGNOSTIC SUCCESS")
            print("Video Processing SUCCESS")
            print("No Reel Published")
            print("=" * 50)

            return

        if status in ("ERROR", "EXPIRED"):

            raise RuntimeError(
                f"Instagram Processing Failed: "
                f"{safe_text(result)}"
            )

        if attempt < 9:
            time.sleep(30)

    if not upload_ok:
        raise RuntimeError(
            "Upload failed and processing not confirmed"
        )

    raise RuntimeError(
        "Instagram processing timeout"
    )


if __name__ == "__main__":
    main()
