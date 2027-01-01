"""Lightweight Telegram channel to Bale relay. Python 3.10+."""
import json
import logging
import os
import re
import tempfile
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
CONFIG = Path(os.getenv("CONFIG_PATH", ROOT / "config.json"))
STATE = Path(os.getenv("STATE_PATH", ROOT / "data" / "state.json"))
FAILED = STATE.with_name("failed_updates.jsonl")
LOG = logging.getLogger("telegram_bale")
TG = "https://api.telegram.org/bot"
BALE = "https://tapi.bale.ai/bot"
MAX_RETRIES = 5

def settings():
    obj = json.loads(CONFIG.read_text(encoding="utf-8"))
    for key in ("telegram_channel", "bale_channel"):
        if not obj.get(key):
            raise ValueError("Missing config: " + key)
    obj.setdefault("remove_phrases", [])
    obj.setdefault("footer", "")
    if not isinstance(obj["remove_phrases"], list) or not all(isinstance(x, str) for x in obj["remove_phrases"]):
        raise ValueError("remove_phrases must contain strings")
    return obj

def transform(s, cfg):
    for phrase in cfg["remove_phrases"]:
        if phrase:
            s = s.replace(phrase, "")
    s = re.sub(r"[ \t]+\n", "\n", s)
    s = re.sub(r"\n(?:[ \t]*\n){2,}", "\n\n", s).strip()
    return "\n\n".join(x for x in (s, cfg["footer"].strip()) if x)

def chunk_text(s, limit=4000):
    while s:
        if len(s) <= limit:
            yield s
            break
        cut = s.rfind("\n", 0, limit + 1)
        if cut < limit // 3:
            cut = s.rfind(" ", 0, limit + 1)
        if cut < limit // 3:
            cut = limit
        yield s[:cut].strip()
        s = s[cut:].strip()

def load_offset():
    if STATE.exists():
        return int(json.loads(STATE.read_text(encoding="utf-8"))["offset"])
    return None

def save_offset(offset):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=STATE.parent, delete=False) as f:
        json.dump({"offset": offset}, f)
        tmp = f.name
    os.replace(tmp, STATE)

class APIError(RuntimeError):
    pass

class Relay:
    def __init__(self, tg_token, bale_token):
        self.tg = TG + tg_token
        self.bale = BALE + bale_token
        self.tg_token = tg_token
        self.http = requests.Session()

    def call(self, base, method, data=None, files=None, timeout=90):
        response = self.http.post(base + "/" + method, data=data, files=files, timeout=(15, timeout))
        try:
            result = response.json()
        except ValueError:
            raise APIError(f"{method}: HTTP {response.status_code}, invalid JSON") from None
        if not response.ok or not result.get("ok"):
            raise APIError(f"{method}: HTTP {response.status_code}, {result.get('description', 'API error')}")
        return result.get("result")

    def send_text(self, dest, s):
        for part in chunk_text(s):
            self.call(self.bale, "sendMessage", {"chat_id": dest, "text": part})

    @staticmethod
    def is_source(message, source):
        chat = message.get("chat", {})
        return str(source).casefold() in (str(chat.get("id", "")).casefold(), ("@" + str(chat.get("username", ""))).casefold())

    @staticmethod
    def media(message):
        options = (
            ("photo", "sendPhoto"), ("video", "sendVideo"),
            ("document", "sendDocument"), ("audio", "sendAudio"),
            ("voice", "sendVoice"), ("animation", "sendAnimation"),
            ("video_note", "sendVideoNote"), ("sticker", "sendSticker"),
        )
        for kind, method in options:
            if kind in message:
                entry = message[kind][-1] if kind == "photo" else message[kind]
                return kind, method, entry
        return None

    def fetch_media(self, item):
        info = self.call(self.tg, "getFile", {"file_id": item["file_id"]})
        if info.get("file_size", 0) > 20 * 1024 * 1024:
            raise ValueError("Telegram cloud Bot API file download limit exceeded (20MB)")
        filepath = info["file_path"]
        filename = Path(item.get("file_name") or ("media" + Path(filepath).suffix)).name
        handle = tempfile.SpooledTemporaryFile(max_size=5 * 1024 * 1024)
        try:
            url = f"https://api.telegram.org/file/bot{self.tg_token}/{filepath}"
            with self.http.get(url, stream=True, timeout=(15, 180)) as resp:
                resp.raise_for_status()
                size = 0
                for buf in resp.iter_content(65536):
                    size += len(buf)
                    if size > 20 * 1024 * 1024:
                        raise ValueError("Telegram cloud download limit exceeded")
                    handle.write(buf)
            handle.seek(0)
            return filename, handle
        except Exception:
            handle.close()
            raise

    def send_one(self, dest, message, cfg):
        caption = transform(message.get("text") or message.get("caption") or "", cfg)
        info = self.media(message)
        if info:
            kind, method, item = info
            filename, handle = self.fetch_media(item)
            try:
                data = {"chat_id": dest}
                captionable = kind not in ("video_note", "sticker")
                if captionable and 0 < len(caption) <= 1024:
                    data["caption"] = caption
                self.call(self.bale, method, data, {kind: (filename, handle)}, timeout=240)
            finally:
                handle.close()
            if caption and (len(caption) > 1024 or not captionable):
                self.send_text(dest, caption)
        elif "location" in message:
            loc = message["location"]
            self.call(self.bale, "sendLocation", {"chat_id": dest, "latitude": loc["latitude"], "longitude": loc["longitude"]})
            if caption: self.send_text(dest, caption)
        elif "contact" in message:
            c = message["contact"]
            self.call(self.bale, "sendContact", {"chat_id": dest, "phone_number": c["phone_number"], "first_name": c["first_name"], "last_name": c.get("last_name", "")})
            if caption: self.send_text(dest, caption)
        elif caption:
            self.send_text(dest, caption)
        else:
            LOG.warning("Unsupported message: %s", message.get("message_id"))

    def send_album(self, dest, posts, cfg):
        caption = transform(next((p.get("caption", "") for p in posts if p.get("caption")), ""), cfg)
        if not (2 <= len(posts) <= 10 and all("photo" in p or "video" in p for p in posts)):
            for i, p in enumerate(posts):
                self.send_one(dest, p, dict(cfg, footer=cfg["footer"] if i == 0 else ""))
            return
        entries, files, handles = [], {}, []
        try:
            for i, p in enumerate(posts):
                kind, _, item = self.media(p)
                name, handle = self.fetch_media(item)
                handles.append(handle)
                key = f"part{i}"
                files[key] = (name, handle)
                obj = {"type": kind, "media": "attach://" + key}
                if i == 0 and 0 < len(caption) <= 1024:
                    obj["caption"] = caption
                entries.append(obj)
            self.call(self.bale, "sendMediaGroup", {"chat_id": dest, "media": json.dumps(entries, ensure_ascii=False)}, files, timeout=240)
        finally:
            for handle in handles: handle.close()
        if len(caption) > 1024:
            self.send_text(dest, caption)

    def deliver(self, updates):
        cfg = settings()  # Hot reload text rules on each new post.
        posts = [u["channel_post"] for u in updates if "channel_post" in u and self.is_source(u["channel_post"], cfg["telegram_channel"])]
        if len(posts) > 1 and posts[0].get("media_group_id") and all(p.get("media_group_id") == posts[0]["media_group_id"] for p in posts):
            self.send_album(cfg["bale_channel"], posts, cfg)
        else:
            for p in posts:
                self.send_one(cfg["bale_channel"], p, cfg)

def main():
    cfg = settings()
    tg_token = os.getenv("TELEGRAM_BOT_TOKEN") or cfg.get("telegram_token")
    bale_token = os.getenv("BALE_BOT_TOKEN") or cfg.get("bale_token")
    if not tg_token or not bale_token:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN and BALE_BOT_TOKEN in the private env file.")
    relay = Relay(tg_token, bale_token)
    offset = load_offset()
    if offset is None:
        relay.call(relay.tg, "deleteWebhook", {"drop_pending_updates": "true"})
        offset = 0
        save_offset(offset)
        LOG.info("First run: historical updates discarded")
    else:
        relay.call(relay.tg, "deleteWebhook", {"drop_pending_updates": "false"})
    pending = []
    fetched = offset
    album_since = None
    attempts = 0
    while True:
        try:
            updates = relay.call(relay.tg, "getUpdates", {
                "offset": fetched, "timeout": 2 if pending else 25,
                "allowed_updates": json.dumps(["channel_post"]), "limit": 100
            }, timeout=40)
            if updates:
                pending.extend(u for u in updates if u["update_id"] >= fetched)
                fetched = max(u["update_id"] for u in updates) + 1
            if not pending:
                continue
            first = pending[0].get("channel_post", {})
            group = first.get("media_group_id")
            end = 1
            if group:
                while end < len(pending) and pending[end].get("channel_post", {}).get("media_group_id") == group:
                    end += 1
                if album_since is None: album_since = time.monotonic()
                if end == len(pending) and time.monotonic() - album_since < 3:
                    continue
            batch = pending[:end]
            try:
                relay.deliver(batch)
            except Exception as error:
                attempts += 1
                LOG.exception("Delivery failed (%d/%d)", attempts, MAX_RETRIES)
                if attempts < MAX_RETRIES:
                    time.sleep(min(5 * attempts, 30))
                    continue
                FAILED.parent.mkdir(parents=True, exist_ok=True)
                with FAILED.open("a", encoding="utf-8") as f:
                    f.write(json.dumps({"updates": [u["update_id"] for u in batch], "error": str(error), "time": time.time()}, ensure_ascii=False) + "\n")
                LOG.error("Skipped failed update after %d attempts; check %s", attempts, FAILED)
            save_offset(batch[-1]["update_id"] + 1)
            pending = pending[end:]
            attempts = 0
            album_since = None
        except requests.RequestException:
            LOG.exception("Network error; retrying")
            time.sleep(5)
        except APIError:
            LOG.exception("Polling error; retrying")
            time.sleep(10)

if __name__ == "__main__":
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(message)s")
    main()
