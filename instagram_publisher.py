import os
import requests

API_VERSION = "v27.0"
GRAPH_URL = f"https://graph.facebook.com/{API_VERSION}"

INSTAGRAM_ID = os.getenv("INSTAGRAM_ACCOUNT_ID", "").strip()
ACCESS_TOKEN = os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip()


def check_instagram_connection():

    print("=" * 50)
    print("RK GAUTAM INSTAGRAM AI AGENT")
    print("=" * 50)

    if not INSTAGRAM_ID or not ACCESS_TOKEN:
        raise RuntimeError("Instagram Secrets Missing")

    response = requests.get(
        f"{GRAPH_URL}/{INSTAGRAM_ID}",
        params={
            "fields": "id,username,followers_count,follows_count,media_count",
            "access_token": ACCESS_TOKEN
        },
        timeout=30
    )

    data = response.json()

    if not response.ok or "error" in data:
        error = data.get("error", {})
        print("Instagram Connection FAILED")
        print("Error Code:", error.get("code"))
        raise SystemExit(1)

    print("Instagram Connection SUCCESS")
    print("Account ID:", data.get("id"))
    print("Username:", data.get("username"))
    print("Followers:", data.get("followers_count"))
    print("Following:", data.get("follows_count"))
    print("Total Posts:", data.get("media_count"))
    print("=" * 50)


if __name__ == "__main__":
    check_instagram_connection()
