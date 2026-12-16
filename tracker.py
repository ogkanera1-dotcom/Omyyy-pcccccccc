import json
import os
import sys
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone, timedelta

USERNAME = "Unnkodayo810"
TOKEN = os.environ.get("SCRATCH_X_TOKEN", "").strip()
DATA_FILE = "data.json"
API_BASE = f"https://api.scratch.mit.edu/users/{USERNAME}"
USER_AGENT = "Mozilla/5.0 (compatible; ScratchNotificationTracker/2.0)"
INTERVAL_SECONDS = 5 * 60
DURATION_SECONDS = 48 * 60 * 60
MAX_PAGES = 50
JST = timezone(timedelta(hours=9))


def now_utc():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def request_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_messages(offset):
    if not TOKEN:
        raise RuntimeError("GitHub Secrets に SCRATCH_X_TOKEN が設定されていません。")
    query = urllib.parse.urlencode({"limit": 40, "offset": offset, "x-token": TOKEN})
    result = request_json(f"{API_BASE}/messages?{query}")
    if not isinstance(result, list):
        raise RuntimeError(f"Scratchの通知APIから予期しない応答: {result}")
    return result


def fetch_unread_count():
    result = request_json(f"{API_BASE}/messages/count")
    return int(result.get("count", 0))


def load_data():
    if not os.path.exists(DATA_FILE):
        return None
    with open(DATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def main():
    now = now_utc()
    data = load_data()

    # 最初の実行は現在の通知を基準値として記録し、過去の通知を新着扱いしない
    if data is None:
        messages = []
        for offset in range(0, MAX_PAGES * 40, 40):
            page = fetch_messages(offset)
            if not page:
                break
            messages.extend(page)
            if len(page) < 40:
                break

        baseline_ids = [
            str(item.get("id")) for item in messages
            if item.get("id") is not None
        ]
        unread = fetch_unread_count()
        data = {
            "username": USERNAME,
            "started_at": iso(now),
            "ends_at": iso(now + timedelta(seconds=DURATION_SECONDS)),
            "status": "running",
            "baseline_unread": unread,
            "unread_count": unread,
            "total_new": 0,
            "seen": baseline_ids[-20000:],
            "ranking": {},
            "history": [{
                "time": iso(now),
                "new": 0,
                "total": 0,
                "unread": unread
            }],
            "last_updated": iso(now),
            "note": "初回実行時点の通知は基準値として扱い、48時間の新着数には含めません。"
        }
        save_data(data)
        print("計測開始:", data["started_at"])
        print("初期未読数:", unread)
        print("過去通知を基準値として登録:", len(baseline_ids))
        return

    if data.get("status") == "completed":
        print("48時間の計測はすでに終了しています。")
        return

    started = parse_time(data["started_at"])
    ends = started + timedelta(seconds=DURATION_SECONDS)
    if now >= ends:
        data["status"] = "completed"
        data["last_updated"] = iso(now)
        data["remaining_seconds"] = 0
        save_data(data)
        print("48時間の計測が終了しました。")
        return

    seen = set(str(value) for value in data.get("seen", []))
    new_messages = []

    # 最新ページから取得し、既知の通知が見つかった時点で終了
    for offset in range(0, MAX_PAGES * 40, 40):
        page = fetch_messages(offset)
        if not page:
            break

        found_seen = False
        for message in page:
            message_id = message.get("id")
            if message_id is None:
                continue
            message_id = str(message_id)
            if message_id in seen:
                found_seen = True
                continue
            new_messages.append(message)

        if found_seen or len(page) < 40:
            break

    # 古い通知から順番にランキングへ反映
    new_messages.reverse()
    ranking = data.setdefault("ranking", {})
    for message in new_messages:
        message_id = str(message.get("id"))
        actor = message.get("actor_username") or "不明"
        ranking[actor] = int(ranking.get(actor, 0)) + 1
        seen.add(message_id)

    unread = fetch_unread_count()
    data["seen"] = list(seen)[-20000:]
    data["total_new"] = int(data.get("total_new", 0)) + len(new_messages)
    data["unread_count"] = unread
    data["top5"] = [
        {"name": name, "count": count}
        for name, count in sorted(
            ranking.items(), key=lambda item: (-item[1], item[0].lower())
        )[:5]
    ]
    data["history"] = (data.get("history", []) + [{
        "time": iso(now),
        "new": len(new_messages),
        "total": data["total_new"],
        "unread": unread
    }])[-600:]
    data["last_updated"] = iso(now)
    data["remaining_seconds"] = max(0, int((ends - now).total_seconds()))
    data["status"] = "running"
    save_data(data)

    print("今回の新着:", len(new_messages))
    print("48時間の累計:", data["total_new"])
    print("現在の未読数:", unread)
    print("ランキング人数:", len(ranking))
    print("残り秒数:", data["remaining_seconds"])


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise
