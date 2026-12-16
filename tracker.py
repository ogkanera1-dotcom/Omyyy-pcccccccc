
import os
import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta
from collections import Counter

USERNAME = "Unnkodayo810"
TOKEN = os.environ["SCRATCH_X_TOKEN"]

DATA_FILE = "data.json"
API = f"https://api.scratch.mit.edu/users/{USERNAME}/messages"

JST = timezone(timedelta(hours=9))
now = datetime.now(timezone.utc)

def load_data():
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {
            "started": now.isoformat(),
            "seen": [],
            "ranking": {},
            "total": 0,
            "history": []
        }

def fetch_messages(offset):
    params = urllib.parse.urlencode({
        "limit": 40,
        "offset": offset,
        "x-token": TOKEN
    })
    url = API + "?" + params

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "ScratchNotificationTracker/1.0"}
    )

    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))

data = load_data()
seen = set(str(x) for x in data["seen"])
new_messages = []

# 新着通知をページごとに取得
for offset in range(0, 400, 40):
    messages = fetch_messages(offset)

    if not messages:
        break

    found_old = False

    for message in messages:
        message_id = str(message.get("id", ""))

        if not message_id:
            continue

        if message_id in seen:
            found_old = True
            continue

        new_messages.append(message)

    if found_old or len(messages) < 40:
        break

# 古い順に集計
new_messages.reverse()

for message in new_messages:
    actor = message.get("actor_username") or "不明"
    data["ranking"][actor] = (
        data["ranking"].get(actor, 0) + 1
    )
    data["total"] += 1
    seen.add(str(message["id"]))

data["seen"] = list(seen)[-20000:]

# 48時間の計測
started = datetime.fromisoformat(data["started"])
elapsed = now - started
remaining = max(0, 48 * 3600 - elapsed.total_seconds())

data["updated"] = now.isoformat()
data["remaining_seconds"] = int(remaining)

# 通知数の記録
try:
    count_url = (
        f"https://api.scratch.mit.edu/users/{USERNAME}/messages/count"
    )
    req = urllib.request.Request(count_url)
    with urllib.request.urlopen(req, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))
        data["unread_count"] = result.get("count", 0)
except Exception as e:
    data["count_error"] = str(e)

# TOP5
data["top5"] = [
    {"name": name, "count": count}
    for name, count in sorted(
        data["ranking"].items(),
        key=lambda x: (-x[1], x[0].lower())
    )[:5]
]

# 履歴
data["history"].append({
    "time": now.isoformat(),
    "new": len(new_messages),
    "total": data["total"],
    "unread": data.get("unread_count")
})
data["history"] = data["history"][-600:]

with open(DATA_FILE, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("通知取得:", len(new_messages))
print("累計:", data["total"])
print("未読:", data.get("unread_count"))
print("残り秒数:", data["remaining_seconds"])

if remaining == 0:
    print("48時間の計測が終了しました！")
