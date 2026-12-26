"""Optional Windsor.ai Instagram metrics snapshot exporter for @ai.to.1k.

Reads WINDSOR_API_KEY strictly from os.environ (never hardcoded).
When unset, prints `[skip] WINDSOR_API_KEY not set` and exits 0 cleanly.
When set, fetches the last 14 days of `media_insights` and `account_daily`
from https://connectors.windsor.ai/instagram and writes sanitized JSON to
`metrics-snapshot.json` (zero API keys or auth URLs ever written or logged).
"""

import datetime as dt
import json
import os
import sys
import requests

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAPSHOT_PATH = os.path.join(ROOT_DIR, "metrics-snapshot.json")
WINDSOR_ENDPOINT = "https://connectors.windsor.ai/instagram"

MEDIA_FIELDS_FULL = (
    "date,media_id,media_type,media_permalink,media_reach,media_views,"
    "media_saved,media_shares,media_total_like_count,media_total_comments_count,"
    "media_reel_avg_watch_time,media_reel_skip_rate,media_reel_total_watch_time,"
    "media_profile_visits"
)
MEDIA_FIELDS_MIN = (
    "date,media_type,media_reach,media_views,media_saved,media_shares,"
    "media_reel_avg_watch_time,media_reel_skip_rate"
)
ACCOUNT_FIELDS_FULL = "date,follower_count,reach,views,profile_views,total_interactions"
ACCOUNT_FIELDS_MIN = "date,follower_count"


def _fetch_windsor_rows(api_key, date_from, date_to, fields, fallback_fields=None, label="windsor"):
    """Query Windsor.ai Instagram connector safely without ever leaking api_key in logs."""
    candidates = [fields]
    if fallback_fields and fallback_fields != fields:
        candidates.append(fallback_fields)

    for idx, field_list in enumerate(candidates):
        try:
            resp = requests.get(
                WINDSOR_ENDPOINT,
                params={
                    "api_key": api_key,
                    "date_from": date_from,
                    "date_to": date_to,
                    "fields": field_list,
                },
                timeout=30,
            )
        except requests.RequestException as exc:
            print(f"[warn] Windsor {label} request failed ({type(exc).__name__}).")
            return None

        if resp.ok:
            try:
                payload = resp.json()
            except ValueError:
                print(f"[warn] Windsor {label} returned non-JSON response.")
                return None
            rows = payload.get("data", []) if isinstance(payload, dict) else []
            return rows if isinstance(rows, list) else []

        if idx + 1 < len(candidates) and resp.status_code == 400:
            print(f"[info] Windsor {label} returned HTTP 400 on full schema; retrying minimal fields.")
            continue

        print(f"[warn] Windsor {label} returned HTTP {resp.status_code}.")
        return None

    return None


def _sanitize_row(row):
    """Strip any unexpected credential-like keys and return clean JSON primitives."""
    if not isinstance(row, dict):
        return {}
    clean = {}
    for k, v in row.items():
        key = str(k)
        low = key.lower()
        if any(tok in low for tok in ("api_key", "token", "secret", "auth", "password")):
            continue
        clean[key] = v
    return clean


def _compute_summary(media_rows, account_rows):
    reels = [
        r for r in media_rows
        if str(r.get("media_type", "")).upper() == "REELS"
    ]
    active_reels = [
        r for r in reels
        if (r.get("media_reach") or 0) > 0 or (r.get("media_views") or 0) > 0
    ]

    skips = [
        float(r["media_reel_skip_rate"])
        for r in active_reels
        if r.get("media_reel_skip_rate") is not None
    ]
    watches_sec = [
        float(r["media_reel_avg_watch_time"]) / 1000.0
        for r in active_reels
        if r.get("media_reel_avg_watch_time") is not None
    ]

    followers_rows = [r for r in account_rows if r.get("follower_count") is not None]
    followers_rows.sort(key=lambda r: str(r.get("date", "")))
    latest_followers = int(followers_rows[-1]["follower_count"]) if followers_rows else None

    return {
        "latest_followers": latest_followers,
        "media_rows_count": len(media_rows),
        "active_reels_count": len(active_reels),
        "total_media_reach": sum(int(r.get("media_reach") or 0) for r in media_rows),
        "total_media_views": sum(int(r.get("media_views") or 0) for r in media_rows),
        "total_saves": sum(int(r.get("media_saved") or 0) for r in media_rows),
        "total_shares": sum(int(r.get("media_shares") or 0) for r in media_rows),
        "total_likes": sum(int(r.get("media_total_like_count") or 0) for r in media_rows),
        "total_comments": sum(int(r.get("media_total_comments_count") or 0) for r in media_rows),
        "avg_reel_3s_skip_rate_pct": round((sum(skips) / len(skips)) * 100.0, 2) if skips else None,
        "avg_reel_watch_time_sec": round(sum(watches_sec) / len(watches_sec), 2) if watches_sec else None,
    }


def main():
    api_key = os.environ.get("WINDSOR_API_KEY", "").strip()
    if not api_key:
        print("[skip] WINDSOR_API_KEY not set")
        return 0

    now_utc = dt.datetime.now(dt.timezone.utc)
    today = now_utc.date()
    date_from = (today - dt.timedelta(days=14)).isoformat()
    date_to = (today + dt.timedelta(days=1)).isoformat()

    media_raw = _fetch_windsor_rows(
        api_key,
        date_from,
        date_to,
        MEDIA_FIELDS_FULL,
        fallback_fields=MEDIA_FIELDS_MIN,
        label="media_insights",
    )
    account_raw = _fetch_windsor_rows(
        api_key,
        date_from,
        date_to,
        ACCOUNT_FIELDS_FULL,
        fallback_fields=ACCOUNT_FIELDS_MIN,
        label="account_daily",
    )

    if media_raw is None and account_raw is None:
        print("[warn] Windsor sync returned no data; leaving metrics-snapshot.json unchanged.")
        return 0

    media_rows = sorted(
        [_sanitize_row(r) for r in (media_raw or [])],
        key=lambda r: (str(r.get("date", "")), str(r.get("media_id", ""))),
    )
    account_rows = sorted(
        [_sanitize_row(r) for r in (account_raw or [])],
        key=lambda r: str(r.get("date", "")),
    )

    snapshot = {
        "source": "windsor.ai/instagram",
        "synced_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "window": {"date_from": date_from, "date_to": date_to, "days": 14},
        "summary": _compute_summary(media_rows, account_rows),
        "account_daily": account_rows,
        "media_insights": media_rows,
    }

    with open(SNAPSHOT_PATH, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2)
        f.write("\n")

    print(
        f"[sync] Wrote {SNAPSHOT_PATH} "
        f"({len(media_rows)} media rows, {len(account_rows)} account daily rows)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
