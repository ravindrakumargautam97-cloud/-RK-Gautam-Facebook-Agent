import os
import time
import requests

API_VERSION = "v27.0"
GRAPH_URL = f"https://graph.facebook.com/{API_VERSION}"

INSTAGRAM_ID = os.getenv("INSTAGRAM_ACCOUNT_ID", "").strip()
TOKEN = os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip()
IMAGE_URL = os.getenv("INSTAGRAM_TEST_IMAGE_URL", "").strip()

CAPTION = (
    "Believe in yourself. Every day is a new opportunity.\n\n"
    "#Motivation #PositiveVibes #RKGautam"
)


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
        raise RuntimeError("Instagram network request failed") from None

    data = response.json()

    if not response.ok or "error" in data:
        error = data.get("error", {})
        raise RuntimeError(
            f"Instagram API Error: {error.get('code')}"
        )

    return data


def main():
    print("=" * 50)
    print("RK GAUTAM INSTAGRAM PHOTO TEST")
    print("=" * 50)

    if not all([INSTAGRAM_ID, TOKEN, IMAGE_URL]):
        raise RuntimeError("Required configuration missing")

    # Create photo container
    result = api_request(
        "POST",
        f"{INSTAGRAM_ID}/media",
        {
            "image_url": IMAGE_URL,
            "caption": CAPTION,
            "access_token": TOKEN
        }
    )

    container_id = result["id"]
    print("Photo container created:", container_id)

    # Wait for processing
    for attempt in range(20):
        status = api_request(
            "GET",
            container_id,
            {
                "fields": "status_code",
                "access_token": TOKEN
            }
        ).get("status_code")

        print("Container status:", status)

        if status == "FINISHED":
            break

        if status in ("ERROR", "EXPIRED", "PUBLISHED"):
            raise RuntimeError(f"Container status: {status}")

        time.sleep(5)
    else:
        raise RuntimeError("Photo processing timeout")

    # Publish photo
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

    print("INSTAGRAM PHOTO PUBLISH SUCCESS")
    print("Media ID:", result["id"])
    print("=" * 50)


if __name__ == "__main__":
    main()
