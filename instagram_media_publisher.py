
import os
import time
import subprocess
from pathlib import Path

import requests

from instagram_image_host import host_image


# ==========================================
# RK GAUTAM INSTAGRAM MEDIA PUBLISHER
# ==========================================

API_VERSION = "v27.0"
GRAPH_URL = f"https://graph.facebook.com/{API_VERSION}"


def get_config():

    account_id = os.getenv(
        "INSTAGRAM_ACCOUNT_ID", ""
    ).strip()

    token = os.getenv(
        "INSTAGRAM_ACCESS_TOKEN", ""
    ).strip()

    if not account_id or not token:
        raise RuntimeError(
            "Instagram configuration missing"
        )

    return account_id, token


# ==========================================
# INSTAGRAM API REQUEST
# ==========================================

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
            "Instagram network request failed"
        ) from None

    try:

        data = response.json()

    except ValueError:

        raise RuntimeError(
            f"Invalid API response: HTTP {response.status_code}"
        ) from None

    if not response.ok or "error" in data:

        error = data.get("error", {})

        raise RuntimeError(
            f"Instagram API error: {error.get('code')}, "
            f"Subcode: {error.get('error_subcode')}"
        )

    return data


# ==========================================
# WAIT FOR MEDIA PROCESSING
# ==========================================

def wait_for_media(container_id, token):

    for attempt in range(20):

        result = api_request(
            "GET",
            container_id,
            {
                "fields": "status_code",
                "access_token": token
            }
        )

        status = result.get("status_code")

        print(
            f"Attempt {attempt + 1}/20:",
            status
        )

        if status == "FINISHED":

            print("MEDIA PROCESSING SUCCESS")

            return

        if status in (
            "ERROR",
            "EXPIRED",
            "PUBLISHED"
        ):

            raise RuntimeError(
                f"Container status: {status}"
            )

        time.sleep(30)

    raise RuntimeError(
        "Instagram media processing timeout"
    )


# ==========================================
# PUBLISH MEDIA CONTAINER
# ==========================================

def publish_container(container_id):

    account_id, token = get_config()

    result = api_request(
        "POST",
        f"{account_id}/media_publish",
        {
            "creation_id": container_id,
            "access_token": token
        }
    )

    media_id = result.get("id")

    if not media_id:

        raise RuntimeError(
            "Instagram Media ID missing"
        )

    print("INSTAGRAM PUBLISH SUCCESS")
    print("Media ID:", media_id)

    return {
        "instagram_id": str(media_id),
        "container_id": str(container_id),
        "status": "published"
    }


# ==========================================
# INSTAGRAM PHOTO PUBLISHING
# ==========================================

def post_photo(image_path, caption):

    account_id, token = get_config()

    print("=" * 50)
    print("RK GAUTAM INSTAGRAM PHOTO PUBLISH")
    print("=" * 50)

    image_path = Path(image_path)

    if not image_path.is_file():

        raise FileNotFoundError(image_path)

    if not caption.strip():

        raise RuntimeError("Caption is empty")

    # Upload generated photo to GitHub

    image_url = host_image(image_path)

    print("Image hosting completed")

    # Create Instagram photo container

    result = api_request(
        "POST",
        f"{account_id}/media",
        {
            "image_url": image_url,
            "caption": caption,
            "access_token": token
        }
    )

    container_id = result["id"]

    print("Photo container:", container_id)

    wait_for_media(container_id, token)

    result = publish_container(container_id)

    print("INSTAGRAM PHOTO PUBLISH SUCCESS")

    return result


# ==========================================
# PREPARE INSTAGRAM REEL
# ==========================================

def prepare_reel(video_path):

    video_path = Path(video_path)

    if not video_path.is_file():

        raise FileNotFoundError(video_path)

    destination = (
        video_path.parent /
        f"{video_path.stem}_instagram_ready.mp4"
    )

    command = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),

        "-map", "0:v:0",
        "-map", "0:a:0?",

        "-vf",
        (
            "scale=720:1280:"
            "force_original_aspect_ratio=decrease,"
            "pad=720:1280:(ow-iw)/2:(oh-ih)/2,"
            "setsar=1"
        ),

        "-c:v", "libx264",
        "-profile:v", "main",
        "-level:v", "3.1",
        "-pix_fmt", "yuv420p",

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

        str(destination)
    ]

    try:

        subprocess.run(
            command,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE
        )

    except subprocess.CalledProcessError:

        raise RuntimeError(
            "Instagram video conversion failed"
        ) from None

    if not destination.is_file():

        raise RuntimeError(
            "Converted reel missing"
        )

    if destination.stat().st_size == 0:

        raise RuntimeError(
            "Converted reel is empty"
        )

    print("INSTAGRAM VIDEO CONVERSION SUCCESS")

    print(
        "Video size:",
        destination.stat().st_size
    )

    return destination


# ==========================================
# INSTAGRAM REEL PUBLISHING
# ==========================================

def post_reel(video_path, caption):

    account_id, token = get_config()

    print("=" * 50)
    print("RK GAUTAM INSTAGRAM REEL PUBLISH")
    print("=" * 50)

    if not caption.strip():

        raise RuntimeError("Caption is empty")

    video = prepare_reel(video_path)

    # Create resumable upload container

    result = api_request(
        "POST",
        f"{account_id}/media",
        {
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": caption,
            "share_to_feed": "true",
            "access_token": token
        }
    )

    container_id = result["id"]

    upload_url = result.get("uri")

    if not upload_url:

        upload_url = (
            "https://rupload.facebook.com/"
            f"ig-api-upload/{API_VERSION}/"
            f"{container_id}"
        )

    print("Reel container:", container_id)

    # Upload converted video

    video_bytes = video.read_bytes()

    try:

        response = requests.post(
            upload_url,
            headers={
                "Authorization": f"OAuth {token}",
                "offset": "0",
                "file_size": str(len(video_bytes))
            },
            data=video_bytes,
            timeout=300
        )

    except requests.RequestException:

        raise RuntimeError(
            "Instagram reel upload request failed"
        ) from None

    print(
        "Upload HTTP Status:",
        response.status_code
    )

    if not response.ok:

        raise RuntimeError(
            "Instagram reel upload failed"
        )

    try:

        upload_result = response.json()

    except ValueError:

        raise RuntimeError(
            "Invalid Instagram upload response"
        ) from None

    if not upload_result.get("success"):

        raise RuntimeError(
            "Instagram upload not confirmed"
        )

    print("INSTAGRAM VIDEO UPLOAD SUCCESS")

    # Wait until Instagram processing completes

    wait_for_media(container_id, token)

    # Publish reel

    result = publish_container(container_id)

    print("INSTAGRAM REEL PUBLISH SUCCESS")

    return result


# ==========================================
# SAFE MODULE CHECK
# ==========================================

if __name__ == "__main__":

    print("=" * 50)
    print("RK GAUTAM INSTAGRAM MEDIA PUBLISHER")
    print("=" * 50)

    print("Photo publishing module: READY")
    print("Reel publishing module: READY")
    print("Automatic image hosting: READY")
    print("No real post published")

    print("=" * 50)
