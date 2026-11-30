
import os
import asyncio
from pathlib import Path

from agent import create_voice

from media_downloader import download_media
from music_generator import generate_music
from quote_generator import generate_quote

from design_generator import (
    create_photo,
    create_reel,
    get_duration,
    MIN_DURATION,
)

from content_history import (
    load_history,
    save_history,
    get_used_ids,
    mark_used,
    file_hash,
    print_summary,
)


# ==========================================
# RK GAUTAM GROWTH AI AGENT V2
# ==========================================

AGENT_VERSION = "2.0"

PAGE_NAME = "RK Gautam Digital World"

OUTPUT = Path("output")
WORK = Path("work")

OUTPUT.mkdir(exist_ok=True)
WORK.mkdir(exist_ok=True)

MEDIA_SOURCE = os.getenv(
    "MEDIA_SOURCE", "local"
).strip().lower()


# ==========================================
# DAILY POSTING SCHEDULE
# ==========================================

SLOTS = {
    "08:00": ("morning", "photo", 1),
    "09:40": ("morning", "photo", 1),
    "10:00": ("morning", "reel", 1),

    "12:00": ("afternoon", "photo", 2),
    "14:00": ("afternoon", "reel", 2),

    "16:00": ("evening", "photo", 3),
    "18:00": ("evening", "reel", 3),

    "19:30": ("night", "photo", 4),
    "21:00": ("night", "reel", 4),
}


# ==========================================
# GROWTH CONTENT STRATEGY
# ==========================================

GROWTH_STRATEGY = {
    "morning": {
        "photo": "Morning positivity",
        "reel": "Motivational story",
    },

    "afternoon": {
        "photo": "Daily motivation",
        "reel": "Daily life comedy",
    },

    "evening": {
        "photo": "Evening positivity",
        "reel": "Life lessons",
    },

    "night": {
        "photo": "Peaceful night",
        "reel": "Emotional story",
    },
}


# ==========================================
# MEDIA CREDIT
# ==========================================

def generate_media_credit(media):

    provider = media.get(
        "provider", ""
    ).strip().lower()

    creator = media.get("creator", "")
    source = media.get("source", "")

    if provider == "pixabay":

        return (
            "\n\n"
            f"Background: {creator} / Pixabay"
            f"\n{source}"
        )

    if provider == "local":

        return (
            "\n\n"
            "Background: Local media collection"
        )

    raise RuntimeError(
        "Unknown media provider"
    )


# ==========================================
# FILE VALIDATION
# ==========================================

def validate_file(path):

    path = Path(path)

    if not path.is_file():

        raise RuntimeError(
            f"Missing file: {path}"
        )

    if path.stat().st_size == 0:

        raise RuntimeError(
            f"Empty file: {path}"
        )

    print(
        "Verified:",
        path,
        "Size:",
        path.stat().st_size,
        "bytes"
    )


# ==========================================
# GROWTH CAPTION
# ==========================================

def generate_growth_caption(quote, media):

    caption = quote["caption"].strip()

    if PAGE_NAME.lower() not in caption.lower():

        caption += (
            "\n\n"
            f"Follow: {PAGE_NAME}"
        )

    caption += generate_media_credit(media)

    return caption


# ==========================================
# MAIN GROWTH AGENT
# ==========================================

async def main():

    slot = os.getenv(
        "POST_SLOT", "08:00"
    ).strip()

    test_mode = (
        os.getenv(
            "TEST_MODE", "true"
        ).strip().lower() == "true"
    )

    if slot not in SLOTS:

        raise RuntimeError(
            f"Invalid slot: {slot}"
        )

    if MEDIA_SOURCE not in (
        "local", "pixabay"
    ):

        raise RuntimeError(
            f"Invalid media source: {MEDIA_SOURCE}"
        )

    theme, kind, number = SLOTS[slot]

    strategy = GROWTH_STRATEGY[theme][kind]

    print("=" * 50)
    print("RK GAUTAM GROWTH AI AGENT V2")
    print("=" * 50)

    print("Version:", AGENT_VERSION)
    print("Page:", PAGE_NAME)
    print("Slot:", slot)
    print("Theme:", theme)
    print("Content:", kind)
    print("Growth strategy:", strategy)
    print("Media source:", MEDIA_SOURCE)
    print("Test mode:", test_mode)


    # ======================================
    # LOAD PERMANENT HISTORY
    # ======================================

    history, sha = load_history()

    print_summary(history)


    # ======================================
    # GENERATE GROWTH CONTENT
    # ======================================

    quote = generate_quote(
        theme,
        kind,
        get_used_ids(history, "quotes")
    )

    title = quote["title"]
    lines = quote["lines"]

    if not lines:

        raise RuntimeError(
            "Generated content is empty"
        )

    print("Quote ID:", quote["id"])
    print("Content title:", title)
    print("Script lines:", len(lines))

    if kind == "reel":

        print("Reel hook:", lines[0])
        print("Reel CTA:", lines[-1])

    print("GROWTH CONTENT GENERATED")


    # ======================================
    # GENERATE PHOTO
    # ======================================

    if kind == "photo":

        print("Generating growth photo...")

        media = download_media(
            theme,
            "photo",
            WORK / "background.jpg",
            get_used_ids(history, "photos")
        )

        validate_file(media["path"])

        destination = (
            OUTPUT / f"post_{number}.png"
        )

        create_photo(
            media["path"],
            destination,
            theme,
            title,
            lines
        )

        validate_file(destination)

        mark_used(
            history,
            "photos",
            media["id"],
            theme,
            media["source"]
        )

        print("GROWTH PHOTO SUCCESS")


    # ======================================
    # GENERATE GROWTH REEL
    # ======================================

    else:

        print("Generating growth reel...")

        media = download_media(
            theme,
            "video",
            WORK / "background.mp4",
            get_used_ids(history, "videos")
        )

        validate_file(media["path"])


        # ==================================
        # GENERATE HINDI VOICEOVER
        # ==================================

        voice = WORK / "voice.mp3"

        voice.unlink(missing_ok=True)

        script = " ".join(lines)

        await create_voice(
            script,
            voice
        )

        validate_file(voice)

        print("HINDI VOICE SUCCESS")


        # ==================================
        # CALCULATE REEL DURATION
        # ==================================

        voice_duration = get_duration(voice)

        duration = max(
            MIN_DURATION,
            voice_duration + 2.5
        )

        print(
            "Voice duration:",
            round(voice_duration, 2)
        )

        print(
            "Growth reel duration:",
            round(duration, 2)
        )

        if duration > 45:

            print(
                "WARNING: Reel exceeds "
                "45 seconds"
            )


        # ==================================
        # GENERATE BACKGROUND MUSIC
        # ==================================

        music_path = WORK / "music.wav"

        music_path.unlink(missing_ok=True)

        music = generate_music(
            theme,
            music_path,
            duration
        )

        validate_file(music)

        music_id = file_hash(music)

        if music_id in get_used_ids(
            history, "music"
        ):

            raise RuntimeError(
                "Duplicate music detected"
            )

        print("BACKGROUND MUSIC SUCCESS")


        # ==================================
        # CREATE FINAL GROWTH REEL
        # ==================================

        destination = (
            OUTPUT / f"reel_{number}.mp4"
        )

        create_reel(
            media["path"],
            voice,
            music,
            destination,
            theme,
            title,
            lines
        )

        validate_file(destination)

        # Full video stream, audio stream,
        # resolution and duration validation
        # is performed inside create_reel().

        actual_duration = get_duration(
            destination
        )

        print(
            "Final reel duration:",
            round(actual_duration, 2)
        )


        # ==================================
        # UPDATE MEDIA HISTORY
        # ==================================

        mark_used(
            history,
            "videos",
            media["id"],
            theme,
            media["source"]
        )

        mark_used(
            history,
            "music",
            music_id,
            theme
        )

        print("GROWTH REEL SUCCESS")


    # ======================================
    # GENERATE GROWTH CAPTION
    # ======================================

    caption = generate_growth_caption(
        quote,
        media
    )

    caption_file = (
        OUTPUT / f"caption_{number}.txt"
    )

    caption_file.write_text(
        caption,
        encoding="utf-8"
    )

    mark_used(
        history,
        "quotes",
        quote["id"],
        theme
    )

    print("GROWTH CAPTION SUCCESS")


    # ======================================
    # FINAL FILE VALIDATION
    # ======================================

    validate_file(destination)
    validate_file(caption_file)

    print("ALL GENERATED FILES VERIFIED")


    # ======================================
    # SAVE CONTENT HISTORY
    # ======================================

    if test_mode:

        print("TEST MODE: History unchanged")
        print("TEST MODE: Content generation only")

    else:

        save_history(history, sha)

        print("CONTENT HISTORY SAVED")

    print_summary(history)


    # ======================================
    # FINAL GROWTH REPORT
    # ======================================

    print("=" * 50)
    print("GROWTH CONTENT GENERATED SUCCESSFULLY")
    print("=" * 50)

    print("Agent version:", AGENT_VERSION)
    print("Page:", PAGE_NAME)
    print("Slot:", slot)
    print("Theme:", theme)
    print("Content type:", kind)
    print("Content title:", title)
    print("Growth strategy:", strategy)
    print("Media source:", MEDIA_SOURCE)
    print("Provider:", media.get("provider"))
    print("File:", destination)
    print("Caption:", caption_file)
    print("Test mode:", test_mode)

    if kind == "reel":

        print("Resolution: 1080 x 1920")
        print("Hindi voiceover: Available")
        print("Background music: Available")
        print("Follow CTA: Available")
        print(
            "Duration:",
            round(actual_duration, 2)
        )

    if MEDIA_SOURCE == "local":

        print("Pixabay API not used")

    print("=" * 50)


if __name__ == "__main__":

    asyncio.run(main())
