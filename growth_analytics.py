
import os
import csv
import json
import requests

from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


# ==========================================
# RK GAUTAM FACEBOOK GROWTH ANALYTICS V3
# ==========================================

API_VERSION = os.getenv(
    "FACEBOOK_API_VERSION", "v27.0"
)

GRAPH_URL = (
    f"https://graph.facebook.com/{API_VERSION}"
)

PAGE_ID = os.getenv("FACEBOOK_PAGE_ID")

PAGE_TOKEN = os.getenv(
    "FACEBOOK_PAGE_ACCESS_TOKEN"
)

IST = ZoneInfo("Asia/Kolkata")

REPORT_DIR = Path("analytics")

REPORT_DIR.mkdir(
    parents=True,
    exist_ok=True
)

HISTORY_FILE = REPORT_DIR / "growth_history.csv"

REPORT_FILE = REPORT_DIR / "growth_report.txt"

POST_FILE = REPORT_DIR / "post_performance.csv"


# ==========================================
# FACEBOOK API
# ==========================================

def facebook_get(endpoint, params=None):

    params = dict(params or {})
    params["access_token"] = PAGE_TOKEN.strip()

    try:

        response = requests.get(
            f"{GRAPH_URL}/{endpoint}",
            params=params,
            timeout=60
        )

        result = response.json()

    except (requests.RequestException, ValueError):

        raise RuntimeError(
            "Facebook API connection failed"
        ) from None

    if not response.ok or "error" in result:

        error = result.get("error", {})

        raise RuntimeError(
            f"Facebook API error: "
            f"{error.get('code', 'unknown')} - "
            "Request rejected; check permissions and metric availability"
        )

    return result


# ==========================================
# PAGE DETAILS
# ==========================================

def get_page_details():

    return facebook_get(
        PAGE_ID,
        {
            "fields": (
                "id,name,followers_count,fan_count"
            )
        }
    )


# ==========================================
# FACEBOOK POST PERFORMANCE
# ==========================================

def get_posts():

    since = datetime.now(IST) - timedelta(days=7)

    params = {
        "fields": (
            "id,message,created_time,"
            "permalink_url,attachments{media_type,type},"
            "reactions.limit(0).summary(true),"
            "comments.limit(0).summary(true),"
            "shares"
        ),
        "since": int(since.timestamp()),
        "limit": 5
    }

    posts = []
    seen = set()

    while True:

        result = facebook_get(
            f"{PAGE_ID}/posts",
            params
        )

        for post in result.get("data", []):

            post_id = post.get("id")

            if post_id and post_id not in seen:

                posts.append(post)
                seen.add(post_id)

        paging = result.get("paging", {})

        cursor = paging.get(
            "cursors", {}
        ).get("after")

        if not paging.get("next") or not cursor:

            break

        if params.get("after") == cursor:

            break

        params["after"] = cursor

    return posts


# ==========================================
# ANALYZE POSTS
# ==========================================

def content_type(post):
    if "/reel/" in post.get("permalink_url", ""):
        return "Reel"
    types = {a.get("media_type") for a in post.get("attachments", {}).get("data", [])}
    if "video" in types:
        return "Video"
    if "photo" in types:
        return "Photo"
    return "Other/Unknown"


def get_daily_insights(metric):
    now = datetime.now(IST)
    try:
        result = facebook_get(f"{PAGE_ID}/insights", {
            "metric": metric, "period": "day",
            "since": int((now - timedelta(days=7)).timestamp()),
            "until": int(now.timestamp())
        })
        return {v["end_time"]: v["value"]
                for item in result.get("data", [])
                for v in item.get("values", [])
                if isinstance(v.get("value"), (int, float)) and v.get("end_time")}
    except RuntimeError:
        print(f"Optional metric unavailable: {metric}")
        return {}


def insights_report(records):
    views = get_daily_insights("page_media_view")
    unique = get_daily_insights("page_total_media_view_unique")
    lines = ["", "DAILY PAGE INSIGHTS (API period end)", "-" * 50]
    with (REPORT_DIR / "daily_insights.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["period_end", "views", "unique_viewers"])
        for day in sorted(views.keys() | unique.keys()):
            writer.writerow([day, views.get(day, ""), unique.get(day, "")])
            lines.append(f"{day}: Views {views.get(day, 'N/A')} | Unique viewers {unique.get(day, 'N/A')}")
    lines.append(f"Total views across returned days: {sum(views.values()) if views else 'N/A'}")
    lines.append("Daily unique viewers cannot be summed as distinct people.")
    lines.extend(["", "CONTENT TYPE PERFORMANCE", "-" * 50])
    for kind in ("Photo", "Reel", "Video", "Other/Unknown"):
        group = [r for r in records if r["content_type"] == kind]
        total = sum(r["engagement"] for r in group)
        average = f"{total / len(group):.2f}" if group else "N/A"
        lines.append(f"{kind}: {len(group)} posts | Engagement {total} | Average {average}")
    lines.append("Reel watch time: N/A (not verified as available).")
    lines.append("Page views are not attributed to individual posts.")
    return lines


def analyze_posts(posts):

    records = []

    for post in posts:

        reactions = post.get(
            "reactions", {}
        ).get(
            "summary", {}
        ).get("total_count", 0)

        comments = post.get(
            "comments", {}
        ).get(
            "summary", {}
        ).get("total_count", 0)

        shares = post.get(
            "shares", {}
        ).get("count", 0)

        engagement = (
            reactions + comments + shares
        )

        records.append({
            "post_id": post.get("id", ""),
            "content_type": content_type(post),
            "date": post.get("created_time", ""),
            "caption": post.get("message", ""),
            "reactions": reactions,
            "comments": comments,
            "shares": shares,
            "engagement": engagement,
            "url": post.get("permalink_url", "")
        })

    records.sort(
        key=lambda item: item["engagement"],
        reverse=True
    )

    return records


# ==========================================
# LOAD FOLLOWER HISTORY
# ==========================================

def load_history():

    if not HISTORY_FILE.exists():

        return []

    with HISTORY_FILE.open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


# ==========================================
# SAVE DAILY FOLLOWER HISTORY
# ==========================================

def save_daily_history(followers, likes):

    today = datetime.now(
        IST
    ).date().isoformat()

    history = load_history()

    previous = [
        row for row in history
        if row["date"] < today
    ]

    previous.sort(
        key=lambda row: row["date"]
    )

    growth = None

    if previous:

        growth = (
            followers
            - int(previous[-1]["followers"])
        )

    history = [
        row for row in history
        if row["date"] != today
    ]

    history.append({
        "date": today,
        "followers": followers,
        "page_likes": likes,
        "follower_growth": (
            growth if growth is not None else ""
        )
    })

    history.sort(
        key=lambda row: row["date"]
    )

    with HISTORY_FILE.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "date",
                "followers",
                "page_likes",
                "follower_growth"
            ]
        )

        writer.writeheader()
        writer.writerows(history)

    return growth


# ==========================================
# SAVE POST PERFORMANCE CSV
# ==========================================

def save_post_report(records):

    columns = [
        "post_id",
        "content_type",
        "date",
        "caption",
        "reactions",
        "comments",
        "shares",
        "engagement",
        "url"
    ]

    with POST_FILE.open(
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns
        )

        writer.writeheader()
        writer.writerows(records)


# ==========================================
# GROWTH SUGGESTIONS
# ==========================================

def growth_suggestions(
    followers,
    growth,
    records
):

    suggestions = []

    total_engagement = sum(
        item["engagement"]
        for item in records
    )

    if growth is None:

        suggestions.append(
            "First follower snapshot saved. "
            "Collect more daily data."
        )

    elif growth <= 0:

        suggestions.append(
            "Test stronger opening hooks "
            "and clear follow messages."
        )

    else:

        suggestions.append(
            "Follower growth is positive. "
            "Compare recent content performance."
        )

    if total_engagement == 0:

        suggestions.append(
            "Test relatable comedy and "
            "original motivational stories."
        )

    if records and total_engagement > 0:

        suggestions.append(
            "Study the highest-engagement post "
            "and test similar original content."
        )

    suggestions.extend([
        "Test 30 to 45 second reels.",
        "Use clear Hindi subtitles.",
        "Avoid black opening frames.",
        "Use relevant background videos.",
        "Reply to genuine comments.",
        "Avoid repeating the same stories.",
        "Compare results every seven days."
    ])

    return suggestions


# ==========================================
# CREATE GROWTH REPORT
# ==========================================

def create_report(
    page,
    growth,
    records
):

    followers = page["followers_count"]

    total_reactions = sum(
        item["reactions"]
        for item in records
    )

    total_comments = sum(
        item["comments"]
        for item in records
    )

    total_shares = sum(
        item["shares"]
        for item in records
    )

    engagement = (
        total_reactions
        + total_comments
        + total_shares
    )

    average_engagement = (
        engagement / len(records)
        if records else 0
    )

    report = [
        "=" * 50,
        "RK GAUTAM FACEBOOK GROWTH REPORT",
        "=" * 50,
        "",
        f"Page: {page.get('name')}",
        f"Date: {datetime.now(IST):%Y-%m-%d}",
        "",
        f"Total Followers: {followers}",
        f"Page Likes: {page.get('fan_count', 'N/A')}",
        (
            f"Net Follower Growth: {growth:+d}"
            if growth is not None
            else "Net Follower Growth: Baseline pending"
        ),
        "",
        "LAST 7 DAYS POST PERFORMANCE",
        "-" * 50,
        f"Total Posts: {len(records)}",
        f"Total Reactions: {total_reactions}",
        f"Total Comments: {total_comments}",
        f"Total Shares: {total_shares}",
        f"Total Engagement: {engagement}",
        (
            f"Average Engagement Per Post: "
            f"{average_engagement:.2f}"
        ),
        "",
        "TOP 5 POSTS BY ENGAGEMENT",
        "-" * 50
    ]

    for index, post in enumerate(
        records[:5], 1
    ):

        report.extend([
            "",
            f"Rank: {index}",
            f"Caption: {post['caption'][:150]}",
            f"Engagement: {post['engagement']}",
            f"Reactions: {post['reactions']}",
            f"Comments: {post['comments']}",
            f"Shares: {post['shares']}",
            f"URL: {post['url']}"
        ])

    report.extend(insights_report(records))

    report.extend([
        "",
        "AI GROWTH SUGGESTIONS",
        "-" * 50
    ])

    suggestions = growth_suggestions(
        followers,
        growth,
        records
    )

    for index, suggestion in enumerate(
        suggestions, 1
    ):

        report.append(
            f"{index}. {suggestion}"
        )

    report.extend([
        "",
        "Note: Growth is net follower change.",
        "Watch time is not measured; missing share counts are treated as zero.",
        "Suggestions are rule-based.",
        "=" * 50
    ])

    final_report = "\n".join(report)

    REPORT_FILE.write_text(
        final_report,
        encoding="utf-8"
    )

    print(final_report)


# ==========================================
# MAIN ANALYTICS AGENT
# ==========================================

def main():

    print("=" * 50)
    print("RK GAUTAM GROWTH ANALYTICS V3")
    print("=" * 50)

    if not PAGE_ID:

        raise RuntimeError(
            "FACEBOOK_PAGE_ID missing"
        )

    if not PAGE_TOKEN:

        raise RuntimeError(
            "FACEBOOK_PAGE_ACCESS_TOKEN missing"
        )

    print("Connecting to Facebook...")

    page = get_page_details()

    if "followers_count" not in page:

        raise RuntimeError(
            "Follower count unavailable"
        )

    followers = page["followers_count"]

    likes = page.get("fan_count", "")

    print("Facebook connection SUCCESS")

    print("Page:", page.get("name"))

    print("Followers:", followers)

    posts = get_posts()

    records = analyze_posts(posts)

    growth = save_daily_history(
        followers,
        likes
    )

    save_post_report(records)

    create_report(
        page,
        growth,
        records
    )

    print("")
    print("ANALYTICS COMPLETED SUCCESSFULLY")
    print("History:", HISTORY_FILE)
    print("Post Report:", POST_FILE)
    print("Growth Report:", REPORT_FILE)


if __name__ == "__main__":

    main()
