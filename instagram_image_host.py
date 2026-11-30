
import os
import base64
import hashlib
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image, ImageOps


BRANCH = "instagram-media"


def host_image(image_path):

    image_path = Path(image_path)

    if not image_path.is_file():
        raise FileNotFoundError(image_path)

    token = os.environ["GH_TOKEN"]
    repo = os.environ["GH_REPOSITORY"]

    # Convert PNG to Instagram-compatible JPEG
    with Image.open(image_path) as image:

        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")

        image = ImageOps.fit(
            image,
            (1080, 1350),
            method=Image.Resampling.LANCZOS
        )

        buffer = BytesIO()

        image.save(
            buffer,
            format="JPEG",
            quality=92,
            optimize=True
        )

    image_bytes = buffer.getvalue()

    # Unique image filename
    image_hash = hashlib.sha256(
        image_bytes
    ).hexdigest()

    filename = f"photos/{image_hash}.jpg"

    api_url = (
        f"https://api.github.com/repos/{repo}"
        f"/contents/{filename}"
    )

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    # Check if image already exists
    response = requests.get(
        api_url,
        headers=headers,
        params={"ref": BRANCH},
        timeout=30
    )

    if response.status_code == 200:

        print("Image already hosted")

    elif response.status_code == 404:

        response = requests.put(
            api_url,
            headers=headers,
            json={
                "message": "Upload Instagram photo",
                "content": base64.b64encode(
                    image_bytes
                ).decode("ascii"),
                "branch": BRANCH
            },
            timeout=60
        )

        if response.status_code != 201:
            raise RuntimeError(
                f"Image upload failed: "
                f"HTTP {response.status_code}"
            )

        print("IMAGE HOSTING SUCCESS")

    else:

        raise RuntimeError(
            f"GitHub API error: "
            f"HTTP {response.status_code}"
        )

    image_url = (
        f"https://raw.githubusercontent.com/"
        f"{repo}/{BRANCH}/{filename}"
    )

    # Verify public image availability
    import time

    for attempt in range(10):

        check = requests.get(
            image_url,
            timeout=30
        )

        if (
            check.status_code == 200
            and check.content == image_bytes
        ):
            print("PUBLIC IMAGE URL VERIFIED")
            print("Image URL:", image_url)
            return image_url

        time.sleep(5)

    raise RuntimeError(
        "Public image URL not available"
    )


if __name__ == "__main__":

    print("=" * 50)
    print("RK GAUTAM INSTAGRAM IMAGE HOSTING")
    print("=" * 50)

    image_path = os.getenv(
        "INSTAGRAM_IMAGE_PATH",
        "output/post_1.png"
    )

    url = host_image(image_path)

    print("IMAGE HOSTING TEST SUCCESS")
    print(url)
