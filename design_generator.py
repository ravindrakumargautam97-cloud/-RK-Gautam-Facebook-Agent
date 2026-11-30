
import random
import hashlib
import subprocess
import json
import math
import tempfile

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

from PIL import (
    Image,
    ImageDraw,
    ImageFont,
    ImageOps,
    features,
)


# ==========================================
# RK GAUTAM GROWTH DESIGN GENERATOR V2
# ==========================================

FONT = (
    "/usr/share/fonts/truetype/noto/"
    "NotoSansDevanagari-Regular.ttf"
)

FONT_BOLD = (
    "/usr/share/fonts/truetype/dejavu/"
    "DejaVuSans-Bold.ttf"
)

IST = ZoneInfo("Asia/Kolkata")

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 25

MIN_DURATION = 30.0

BRAND = "RK GAUTAM DIGITAL WORLD"

COLORS = {
    "morning": [
        "#FFD700", "#FFE4B5", "#FFFACD"
    ],
    "afternoon": [
        "#90EE90", "#87CEEB", "#FFFFFF"
    ],
    "evening": [
        "#FFA500", "#FFB6C1", "#FFDAB9"
    ],
    "night": [
        "#ADD8E6", "#E6E6FA", "#F0F8FF"
    ],
}


# ==========================================
# BASIC TOOLS
# ==========================================

def run(command):

    subprocess.run(command, check=True)


def get_duration(path):

    result = subprocess.check_output([
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path)
    ], text=True)

    duration = float(result.strip())

    if not math.isfinite(duration) or duration <= 0:

        raise RuntimeError(
            f"Invalid media duration: {path}"
        )

    return duration


def get_style(theme):

    today = datetime.now(IST).date().isoformat()

    seed = hashlib.sha256(
        f"{today}-{theme}".encode()
    ).hexdigest()

    rng = random.Random(seed)

    return {
        "color": rng.choice(COLORS[theme]),
        "opacity": 190,
        "radius": 35,
    }


# ==========================================
# FONT AND TEXT WRAPPING
# ==========================================

def load_font(path, size):

    if not Path(path).is_file():

        raise RuntimeError(
            f"Font not found: {path}"
        )

    return ImageFont.truetype(path, size)


def fit_font(
    draw,
    text,
    font_path,
    size,
    max_width
):

    while size >= 16:

        font = load_font(font_path, size)

        if draw.textlength(
            text, font=font
        ) <= max_width:

            return font

        size -= 2

    return load_font(font_path, 16)


def wrap_text(
    draw,
    text,
    font,
    max_width
):

    words = text.split()

    lines = []
    current = ""

    for word in words:

        candidate = (
            current + " " + word
        ).strip()

        if draw.textlength(
            candidate,
            font=font
        ) <= max_width:

            current = candidate

        else:

            if current:
                lines.append(current)

            current = word

    if current:
        lines.append(current)

    return lines


def draw_wrapped_text(
    draw,
    text,
    center_x,
    center_y,
    max_width,
    max_height,
    font_size=58,
    color="white"
):

    size = font_size

    while size >= 24:

        font = load_font(FONT, size)

        lines = wrap_text(
            draw,
            text,
            font,
            max_width
        )

        wrapped = "\n".join(lines)

        bbox = draw.multiline_textbbox(
            (0, 0),
            wrapped,
            font=font,
            spacing=12,
            align="center"
        )

        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]

        if (
            width <= max_width
            and height <= max_height
        ):
            break

        size -= 2

    else:

        raise RuntimeError(
            "Text too long for design"
        )

    x = center_x - width / 2 - bbox[0]
    y = center_y - height / 2 - bbox[1]

    draw.multiline_text(
        (x, y),
        wrapped,
        font=font,
        fill=color,
        spacing=12,
        align="center",
        stroke_width=1,
        stroke_fill="black"
    )


# ==========================================
# CREATE ATTRACTIVE PHOTO OVERLAY
# ==========================================

def create_overlay(
    destination,
    size,
    theme,
    title,
    lines
):

    w, h = size

    style = get_style(theme)

    overlay = Image.new(
        "RGBA",
        size,
        (0, 0, 0, 0)
    )

    draw = ImageDraw.Draw(overlay)

    draw.rounded_rectangle(
        (
            int(w * 0.07),
            int(h * 0.22),
            int(w * 0.93),
            int(h * 0.78)
        ),
        radius=35,
        fill=(0, 0, 0, 185)
    )

    title_font = fit_font(
        draw,
        title,
        FONT_BOLD,
        70,
        int(w * 0.80)
    )

    draw.text(
        (w // 2, int(h * 0.30)),
        title,
        font=title_font,
        anchor="mm",
        fill=style["color"]
    )

    draw_wrapped_text(
        draw,
        "\n\n".join(lines),
        w // 2,
        int(h * 0.53),
        int(w * 0.78),
        int(h * 0.30),
        font_size=60
    )

    brand_font = fit_font(
        draw,
        BRAND,
        FONT_BOLD,
        32,
        int(w * 0.85)
    )

    draw.text(
        (w // 2, int(h * 0.88)),
        BRAND,
        font=brand_font,
        anchor="mm",
        fill="white",
        stroke_width=2,
        stroke_fill="black"
    )

    destination = Path(destination)

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    overlay.save(destination)

    return destination


# ==========================================
# CREATE PHOTO
# ==========================================

def create_photo(
    background,
    destination,
    theme,
    title,
    lines
):

    size = (1080, 1080)

    destination = Path(destination)

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with tempfile.TemporaryDirectory() as temp:

        overlay_path = (
            Path(temp) / "photo_overlay.png"
        )

        create_overlay(
            overlay_path,
            size,
            theme,
            title,
            lines
        )

        with Image.open(background) as source:

            image = ImageOps.fit(
                source.convert("RGB"),
                size,
                method=Image.Resampling.LANCZOS
            ).convert("RGBA")

        with Image.open(overlay_path) as overlay:

            final = Image.alpha_composite(
                image,
                overlay.convert("RGBA")
            )

            final.convert("RGB").save(
                destination
            )

    print("GROWTH PHOTO CREATED:", destination)

    return destination


# ==========================================
# CREATE INDIVIDUAL REEL SLIDE
# ==========================================

def create_reel_slide(
    destination,
    theme,
    title,
    text,
    index,
    total
):

    w = VIDEO_WIDTH
    h = VIDEO_HEIGHT

    style = get_style(theme)

    image = Image.new(
        "RGBA",
        (w, h),
        (0, 0, 0, 0)
    )

    draw = ImageDraw.Draw(image)

    # TOP TITLE

    draw.rounded_rectangle(
        (75, 210, 1005, 340),
        radius=30,
        fill=(0, 0, 0, 190)
    )

    title_font = fit_font(
        draw,
        title,
        FONT_BOLD,
        60,
        850
    )

    draw.text(
        (540, 275),
        title,
        font=title_font,
        anchor="mm",
        fill=style["color"]
    )

    # MAIN TEXT

    draw.rounded_rectangle(
        (75, 620, 1005, 1260),
        radius=45,
        fill=(0, 0, 0, 190)
    )

    draw_wrapped_text(
        draw,
        text,
        540,
        940,
        840,
        540,
        font_size=68 if index == 0 else 58,
        color=(
            style["color"]
            if index == 0
            else "white"
        )
    )

    # BRAND

    brand_font = fit_font(
        draw,
        BRAND,
        FONT_BOLD,
        32,
        850
    )

    draw.text(
        (540, 1430),
        BRAND,
        font=brand_font,
        anchor="mm",
        fill="white",
        stroke_width=2,
        stroke_fill="black"
    )

    # FOLLOW MESSAGE

    if index == total - 1:

        draw.rounded_rectangle(
            (190, 1320, 890, 1400),
            radius=25,
            fill=(15, 110, 220, 235)
        )

        follow_font = load_font(
            FONT_BOLD, 35
        )

        draw.text(
            (540, 1360),
            "FOLLOW FOR MORE",
            font=follow_font,
            anchor="mm",
            fill="white"
        )

    image.save(destination)

    return destination


# ==========================================
# VIDEO QUALITY VALIDATION
# ==========================================

def validate_reel(path):

    result = subprocess.check_output([
        "ffprobe",
        "-v", "error",
        "-show_streams",
        "-show_format",
        "-of", "json",
        str(path)
    ], text=True)

    data = json.loads(result)

    video = next(
        (
            s for s in data["streams"]
            if s["codec_type"] == "video"
        ),
        None
    )

    audio = next(
        (
            s for s in data["streams"]
            if s["codec_type"] == "audio"
        ),
        None
    )

    if video is None:

        raise RuntimeError(
            "Video stream missing"
        )

    if audio is None:

        raise RuntimeError(
            "Audio stream missing"
        )

    if (
        video["width"] != VIDEO_WIDTH
        or video["height"] != VIDEO_HEIGHT
    ):

        raise RuntimeError(
            "Invalid video resolution"
        )

    duration = get_duration(path)

    if duration < MIN_DURATION - 0.2:

        raise RuntimeError(
            "Reel duration too short"
        )

    print("VIDEO QUALITY CHECK PASSED")
    print("Resolution: 1080 x 1920")
    print("Audio: Available")
    print("Duration:", round(duration, 2))

    if duration > 45:

        print(
            "WARNING: Reel exceeds "
            "45 seconds"
        )

    return True


# ==========================================
# CREATE GROWTH REEL
# ==========================================

def create_reel(
    background_video,
    voice_file,
    music_file,
    destination,
    theme,
    title,
    lines
):

    if not lines:

        raise RuntimeError(
            "No reel script available"
        )

    destination = Path(destination)

    destination.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    voice_duration = get_duration(
        voice_file
    )

    duration = max(
        MIN_DURATION,
        voice_duration + 2.5
    )

    # Approximate subtitle timing based
    # on the number of words per line.

    weights = [
        max(1, len(line.split()))
        for line in lines
    ]

    total_weight = sum(weights)

    with tempfile.TemporaryDirectory() as temp:

        temp = Path(temp)

        slide_paths = []

        for index, line in enumerate(lines):

            slide = temp / f"slide_{index}.png"

            create_reel_slide(
                slide,
                theme,
                title,
                line,
                index,
                len(lines)
            )

            slide_paths.append(slide)

        # Create timed transparent overlays

        concat_file = temp / "slides.txt"

        entries = []

        for index, slide in enumerate(
            slide_paths
        ):

            seconds = (
                voice_duration
                * weights[index]
                / total_weight
            )

            if index == len(lines) - 1:

                seconds += (
                    duration - voice_duration
                )

            entries.append(
                f"file '{slide.as_posix()}'"
            )

            entries.append(
                f"duration {seconds:.6f}"
            )

        entries.append(
            f"file '{slide_paths[-1].as_posix()}'"
        )

        concat_file.write_text(
            "\n".join(entries),
            encoding="utf-8"
        )

        filters = (
            "[0:v]scale=1080:1920:"
            "force_original_aspect_ratio=increase,"
            "crop=1080:1920,"
            "setsar=1,fps=25[bg];"

            "[1:v]format=rgba,"
            "fps=25[slides];"

            "[bg][slides]"
            "overlay=0:0:eof_action=repeat,"
            "format=yuv420p[v];"

            "[2:a]volume=1.0[voice];"

            "[3:a]volume=0.10[music];"

            "[voice][music]"
            "amix=inputs=2:"
            "duration=longest:"
            "dropout_transition=0:"
            "normalize=0,"
            "alimiter=limit=0.95[a]"
        )

        run([
            "ffmpeg",
            "-y",

            "-stream_loop", "-1",
            "-i", str(background_video),

            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_file),

            "-i", str(voice_file),

            "-stream_loop", "-1",
            "-i", str(music_file),

            "-filter_complex_threads", "2",

            "-filter_complex", filters,

            "-map", "[v]",
            "-map", "[a]",

            "-t", f"{duration:.2f}",

            "-c:v", "libx264",
            "-preset", "veryfast",
            "-crf", "22",

            "-r", str(FPS),

            "-c:a", "aac",
            "-b:a", "160k",

            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",

            str(destination)
        ])

    validate_reel(destination)

    # Generate thumbnail outside output
    # folder to avoid posting it as a photo.

    thumbnail_dir = Path("work") / "thumbnails"

    thumbnail_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    thumbnail = (
        thumbnail_dir
        / f"{destination.stem}_thumbnail.jpg"
    )

    run([
        "ffmpeg",
        "-y",
        "-ss", "0.5",
        "-i", str(destination),
        "-frames:v", "1",
        "-q:v", "2",
        str(thumbnail)
    ])

    print("THUMBNAIL CREATED:", thumbnail)

    print(
        "GROWTH REEL CREATED:",
        destination
    )

    return destination


if __name__ == "__main__":

    print("=" * 45)
    print("RK GAUTAM GROWTH DESIGN V2")
    print("=" * 45)

    print("Hindi font:", Path(FONT).is_file())
    print("Bold font:", Path(FONT_BOLD).is_file())
    print("Hindi shaping support:", features.check("raqm"))

    print("Video resolution: 1080 x 1920")
    print("Minimum duration: 30 seconds")
    print("DESIGN MODULE LOADED")
