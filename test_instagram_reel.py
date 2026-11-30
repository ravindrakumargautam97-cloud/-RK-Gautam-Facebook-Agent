
import os
import time
from pathlib import Path

import requests

API_VERSION = "v27.0"
GRAPH_URL = f"https://graph.facebook.com/{API_VERSION}"

INSTAGRAM_ID = os.getenv("INSTAGRAM_ACCOUNT_ID", "").strip()
TOKEN = os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip()

VIDEO = Path(os.getenv(
    "INSTAGRAM_TEST_VIDEO", "output/reel_1.mp4"
))

CAPTION = Path("output/caption_1.txt")

def safe_text(value):
    return str(value).replace(TOKEN, "[REDACTED]") if TOKEN else str(value)

def check_response(response):

    try:
        result = response.json()
    except ValueError:
        print("HTTP Status:", response.status_code)
        print("Response:", safe_text(response.text[:1500]))
        raise RuntimeError("Invalid API response") from None

    if not response.ok or "error" in result or result.get("success") is False:

        print("HTTP Status:", response.status_code)
        print("API Response:", safe_text(result))

        raise RuntimeError("Instagram API request failed")

    return result

def api_request(method, endpoint, params):

    try:
        response = requests.request(
            method,
            f"{GRAPH_URL}/{endpoint}",
            params=params if method == "GET" else None,
            data=params if method == "POST" else None,
            timeout=60
        )

    except requests.RequestException as error:
        print("Network Error Type:", type(error).__name__)
        raise RuntimeError("Instagram network error") from None

    return check_response(response)

def main():

    print("=" * 50)
    print("RK GAUTAM INSTAGRAM REEL TEST")
    print("=" * 50)

    if not INSTAGRAM_ID or not TOKEN:
        raise RuntimeError("Instagram credentials missing")

    if not VIDEO.is_file():
        raise FileNotFoundError(VIDEO)

    file_size = VIDEO.stat().st_size

    if file_size == 0:
        raise RuntimeError("Video file is empty")

    print("Video File:", VIDEO)
    print("Video Size:", file_size, "bytes")
    print("Video Size MB:", round(file_size / 1048576, 2))

    caption = (
        CAPTION.read_text(encoding="utf-8").strip()
        if CAPTION.is_file()
        else "Stay positive and keep moving forward."
    )

    # STEP 1: Create Reel Container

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
    upload_url = result.get("uri")

    if not upload_url:
        raise RuntimeError("Upload URL missing")

    if not upload_url.startswith(
        "https://rupload.facebook.com/"
    ):
        raise RuntimeError("Unexpected upload URL")

    print("Reel Container Created:", container_id)

    # STEP 2: Upload Local Video

    print("STEP 2: Uploading Video")

    with VIDEO.open("rb") as video:

        try:
            response = requests.post(
                upload_url,
                headers={
                    "Authorization": f"OAuth {TOKEN}",
                    "offset": "0",
                    "file_size": str(file_size),
                    "Content-Type": "application/octet-stream"
                },
                data=video,
                timeout=600,
                allow_redirects=False
            )

        except requests.RequestException as error:
            print("Upload Error Type:", type(error).__name__)
            raise RuntimeError("Video upload network error") from None

    print("Upload HTTP Status:", response.status_code)
    print("Upload Response:", safe_text(response.text[:2000]))

    if not 200 <= response.status_code < 300:
        raise RuntimeError("Instagram video upload failed")

    result = check_response(response)

    print("Reel Upload Completed")

    # STEP 3: Wait for Processing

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

        print(
            f"Attempt {attempt + 1}/20:",
            status
        )

        if status == "FINISHED":
            break

        if status == "PUBLISHED":
            print("Reel Already Published")
            return

        if status in ("ERROR", "EXPIRED"):
            print("Processing Response:", safe_text(result))
            raise RuntimeError(f"Reel status: {status}")

        time.sleep(30)

    else:
        raise RuntimeError("Reel processing timeout")

    # STEP 4: Publish Reel

    print("STEP 4: Publishing Instagram Reel")

    result = api_request(
        "POST",
        f"{INSTAGRAM_ID}/media_publish",
        {
            "creation_id": container_id,
            "access_token": TOKEN
        }
    )

    if not result.get("id"):
        raise RuntimeError("Publishing ID missing")

    print("=" * 50)
    print("INSTAGRAM REEL PUBLISH SUCCESS")
    print("Media ID:", result["id"])
    print("=" * 50)

if __name__ == "__main__":
    main()
