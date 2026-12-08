import json, os, sys, time, urllib.parse, urllib.request

STATE_FILE = "state.json"
HANDLE = os.environ.get("CHANNEL_HANDLE", "@avikaaa_goell")
STEP = int(os.environ.get("STEP", "1000"))
HEARTBEAT_DAYS = 7


def get_json(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)


def fetch_channel(api_key):
    params = urllib.parse.urlencode({
        "part": "statistics,snippet", "forHandle": HANDLE, "key": api_key})
    data = get_json(f"https://www.googleapis.com/youtube/v3/channels?{params}")
    items = data.get("items") or []
    if not items:
        sys.exit(f"Channel {HANDLE} not found.")
    ch = items[0]
    stats = ch["statistics"]
    if stats.get("hiddenSubscriberCount"):
        sys.exit("This channel hides its subscriber count.")
    return ch["snippet"]["title"], int(stats["subscriberCount"])


def send_telegram(token, chat_id, text):
    body = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage", data=body)
    with urllib.request.urlopen(req, timeout=30) as r:
        r.read()


def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)
        f.write("\n")


def fmt(n):
    return f"{n:,}"


def main():
    api_key = os.environ["YT_API_KEY"]
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]

    title, subs = fetch_channel(api_key)
    milestone = (subs // STEP) * STEP
    state = load_state()
    now = int(time.time())
    print(f"{title}: {fmt(subs)} subscribers")

    if state.get("handle") != HANDLE or "best_milestone" not in state:
        send_telegram(token, chat_id,
            f"✅ Tracking started for {title} ({HANDLE}).\n"
            f"Currently at {fmt(subs)} subscribers.\n"
            f"Next alert at {fmt(milestone + STEP)}.")
        save_state({"handle": HANDLE, "best_milestone": milestone,
                    "last_subs": subs, "heartbeat": now})
        return

    changed = False
    if milestone > state["best_milestone"]:
        send_telegram(token, chat_id,
            f"🎉 {title} just hit {fmt(milestone)} subscribers!\n"
            f"(current count: {fmt(subs)})\n"
            f"https://www.youtube.com/{HANDLE}")
        state["best_milestone"] = milestone
        changed = True

    if changed or now - state.get("heartbeat", 0) > HEARTBEAT_DAYS * 86400:
        state["last_subs"] = subs
        state["heartbeat"] = now
        save_state(state)


if __name__ == "__main__":
    main()
