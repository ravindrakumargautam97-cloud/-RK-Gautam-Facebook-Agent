
import os
import json
import base64
from pathlib import Path

import requests

from daily_post import (
    SLOTS,
    now_ist,
    now_string,
    validate_time,
    github_headers,
)

from instagram_media_publisher import (
    post_photo,
    post_reel,
)


# ==========================================
# RK GAUTAM INSTAGRAM DAILY POSTING AGENT
# ==========================================

OUTPUT = Path("output")

BRANCH = "facebook-posting-history"

HISTORY_FILE = "instagram_posting_history.json"


# ==========================================
# PERMANENT INSTAGRAM HISTORY
# ==========================================

def history_url():

    repo = os.environ["GH_REPOSITORY"]

    return (
        f"https://api.github.com/repos/{repo}"
        f"/contents/{HISTORY_FILE}"
    )


def read_history():

    response = requests.get(
        history_url(),
        headers=github_headers(),
        params={"ref": BRANCH},
        timeout=30
    )

    response.raise_for_status()

    result = response.json()

    content = base64.b64decode(
        result["content"]
    ).decode("utf-8")

    history = json.loads(content)

    if not isinstance(history, dict):

        raise RuntimeError(
            "Invalid Instagram posting history"
        )

    return history, result["sha"]


def write_history(history, sha, message):

    content = json.dumps(
        history,
        ensure_ascii=False,
        indent=2
    ).encode("utf-8")

    response = requests.put(
        history_url(),
        headers=github_headers(),
        json={
            "message": message,
            "content": base64.b64encode(
                content
            ).decode("ascii"),
            "sha": sha,
            "branch": BRANCH
        },
        timeout=30
    )

    response.raise_for_status()


def update_status(post_id, status, result=None):

    history, sha = read_history()

    if post_id not in history:

        raise RuntimeError(
            "Instagram reservation missing"
        )

    record = history[post_id]

    record["status"] = status
    record["updated_at"] = now_string()

    if result:

        record["instagram_id"] = str(
            result["instagram_id"]
        )

        record["container_id"] = str(
            result["container_id"]
        )

    write_history(
        history,
        sha,
        f"Instagram post {post_id}: {status}"
    )

    print("Instagram history updated:", status)


# ==========================================
# MAIN DAILY POSTING AGENT
# ==========================================

def main():

    slot = os.getenv(
        "POST_SLOT", ""
    ).strip()

    dry_run = (
        os.getenv(
            "DRY_RUN", "true"
        ).strip().lower() != "false"
    )

    if slot not in SLOTS:

        raise RuntimeError(
            f"Invalid posting slot: {slot}"
        )

    kind, number = SLOTS[slot]

    filename = (
        f"post_{number}.png"
        if kind == "photo"
        else f"reel_{number}.mp4"
    )

    media = OUTPUT / filename

    caption_file = (
        OUTPUT / f"caption_{number}.txt"
    )

    # ======================================
    # VERIFY GENERATED CONTENT
    # ======================================

    for path in (media, caption_file):

        if not path.is_file():

            raise FileNotFoundError(path)

        if path.stat().st_size == 0:

            raise RuntimeError(
                f"Empty file: {path}"
            )

    caption = caption_file.read_text(
        encoding="utf-8"
    ).strip()

    if not caption:

        raise RuntimeError(
            "Instagram caption is empty"
        )

    print("=" * 50)
    print("RK GAUTAM INSTAGRAM DAILY AI AGENT")
    print("=" * 50)

    print("Slot:", slot)
    print("Content:", kind)
    print("Media:", media)
    print("DRY RUN:", dry_run)

    # ======================================
    # SAFE DRY RUN
    # ======================================

    if dry_run:

        print("DRY RUN SUCCESS")
        print("No Instagram post published")
        print("Posting history unchanged")

        return

    # ======================================
    # CHECK REQUIRED SECRETS
    # ======================================

    required = (
        "GH_TOKEN",
        "GH_REPOSITORY",
        "INSTAGRAM_ACCOUNT_ID",
        "INSTAGRAM_ACCESS_TOKEN"
    )

    for name in required:

        if not os.getenv(name):

            raise RuntimeError(
                f"Missing configuration: {name}"
            )

    # ======================================
    # VALIDATE POSTING TIME
    # ======================================

    validate_time(slot)

    current = now_ist()

    today = current.strftime("%Y-%m-%d")

    post_id = (
        f"{today}_{slot.replace(':', '-')}"
    )

    print("Instagram Post ID:", post_id)

    # ======================================
    # DUPLICATE PROTECTION
    # ======================================

    history, sha = read_history()

    if post_id in history:

        existing = history[post_id]

        print("INSTAGRAM DUPLICATE BLOCKED")

        print(
            "Existing status:",
            existing.get("status")
        )

        print(
            "Instagram ID:",
            existing.get("instagram_id")
        )

        return

    # ======================================
    # RESERVE POST BEFORE PUBLISHING
    # ======================================

    history[post_id] = {
        "platform": "instagram",
        "date": today,
        "slot": slot,
        "type": kind,
        "number": number,
        "status": "reserved",
        "github_run_id": os.getenv(
            "GITHUB_RUN_ID", ""
        ),
        "updated_at": now_string()
    }

    write_history(
        history,
        sha,
        f"Reserve Instagram post {post_id}"
    )

    print("INSTAGRAM RESERVATION SUCCESS")

    # ======================================
    # PUBLISH PHOTO OR REEL
    # ======================================

    try:

        if kind == "photo":

            result = post_photo(
                media,
                caption
            )

        else:

            result = post_reel(
                media,
                caption
            )

        if not isinstance(result, dict):

            raise RuntimeError(
                "Invalid Instagram result"
            )

        if not result.get("instagram_id"):

            raise RuntimeError(
                "Instagram Media ID missing"
            )

        if not result.get("container_id"):

            raise RuntimeError(
                "Instagram Container ID missing"
            )

        if result.get("status") != "published":

            raise RuntimeError(
                "Instagram publishing not confirmed"
            )

    except Exception as error:

        print(
            "Instagram publishing failed "
            "or outcome is uncertain"
        )

        print(
            "Error type:",
            type(error).__name__
        )

        try:

            update_status(
                post_id,
                "needs_review"
            )

        except Exception:

            print(
                "Could not save review status"
            )

        raise

    # ======================================
    # SAVE SUCCESSFUL PUBLISHING
    # ======================================

    update_status(
        post_id,
        "published",
        result
    )

    print("=" * 50)
    print("INSTAGRAM DAILY POST SUCCESS")
    print("Post ID:", post_id)
    print("Media ID:", result["instagram_id"])
    print("Status: published")
    print("=" * 50)


if __name__ == "__main__":

    main()
