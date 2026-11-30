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

    data = response.json()

    if not response.ok or "error" in data:
        error = data.get("error", {})
        raise RuntimeError(
            f"Instagram API Error: {error.get('code')}"
        )

    return data


def main():

    print("=" * 50)
    print("RK GAUTAM INSTAGRAM REEL TEST")
    print("=" * 50)

    if not INSTAGRAM_ID or not TOKEN:
        raise RuntimeError("Instagram credentials missing")

    if not VIDEO.is_file():
        raise FileNotFoundError(VIDEO)

    if VIDEO.stat().st_size == 0:
        raise RuntimeError("Video file is empty")

    caption = CAPTION.read_text(
        encoding="utf-8"
    ).strip()

    # STEP 1: Create Reel container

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

    print("Reel container created:", container_id)

    # STEP 2: Upload local MP4

    with VIDEO.open("rb") as video:
        try:
            response = requests.post(
                upload_url,
                headers={
                    "Authorization": f"OAuth {TOKEN}",
                    "offset": "0",
                    "file_size": str(VIDEO.stat().st_size),
                    "Content-Type": "application/octet-stream"
                },
                data=video,
                timeout=600
            )
        except requests.RequestException:
            raise RuntimeError("Video upload failed") from None

    result = response.json()

   if not response.ok or "error" in result:
    error = result.get("error", {})

    print("Upload HTTP Status:", response.status_code)
    print("Instagram Error Code:", error.get("code"))
    print("Instagram Error Subcode:", error.get("error_subcode"))
    print("Instagram Error Message:", error.get("message"))
    print("Upload Error Type:", error.get("type"))
    print("Upload Error Title:", error.get("error_user_title"))

    raise RuntimeError("Instagram video upload failed")

    print("Reel upload completed")

    # STEP 3: Wait for processing

    for attempt in range(10):

        result = api_request(
            "GET",
            container_id,
            {
                "fields": "status_code",
                "access_token": TOKEN
            }
        )

        status = result.get("status_code")
        print("Reel status:", status)

        if status == "FINISHED":
            break

        if status in ("ERROR", "EXPIRED", "PUBLISHED"):
            raise RuntimeError(f"Reel status: {status}")

        time.sleep(60)

    else:
        raise RuntimeError("Reel processing timeout")

    # STEP 4: Publish Reel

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

    print("INSTAGRAM REEL PUBLISH SUCCESS")
    print("Media ID:", result["id"])
    print("=" * 50)


if __name__ == "__main__":
    main()
