import telebot
import json
import os
import math
import time
import hmac
import hashlib
import threading
import html
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl
import urllib.request
from telebot.types import LabeledPrice, InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = "9174710090:AAFr30dxf2YzMyVHy6yMvj0Msvzge-RGSl4"
ADMIN_ID = 8834515141
APP_SHORT_NAME = "app"
BOT_USERNAME = "MishkaRunGame_bot"

TOPUP_MIN = 10
TOPUP_MAX = 200
WD_MIN = 50
WD_MAX = 1000
SEASON_PRIZES = [50, 15, 10, 5, 5, 3, 3, 3, 3, 3]
LEVEL_GIFTS = {30: "tg15", 35: "tg15", 40: "tg15", 45: "tg15", 50: "tg100"}

ARENA_MIN = 10
ARENA_MAX = 500
ARENA_WAIT = 20
ARENA_SHOW = 7
ARENA_FEE = 0.05
ARENA_MAXP = 4

bot = telebot.TeleBot(BOT_TOKEN)

PLAYERS_FILE = "/data/players.json"
REQUESTS_FILE = "/data/requests.json"
SEASON_FILE = "/data/season.json"
PROMOS_FILE = "/data/promos.json"
RESET_FILE = "/data/reset_flag.json"

PLAYERS = {}
REQUESTS = []
SEASON = {"num": "", "paid": False}
PROMOS = {}
LOCK = threading.RLock()
ONLINE_SEC = 180

AVATAR_IDS = ["snow", "star", "bear", "gift", "rocket", "crown", "fire", "gem", "santa", "tree"]

CRASH_EPOCH = 1767225600000
CRASH_BET_MS = 10000
CRASH_K = 0.0099
CRASH_EDGE = 0.10
CRASH_A = 0.05
CRASH_B = 0.0049
CRASH_MAXX = 14.0
CRASH_AUTO_MAX = 13.99
CRASH_MIN_AMT = 1
CRASH_MAX_AMT = 500
CRASH_BETS = {}

MINES_CELL = 25
MINES_MIN = 1
MINES_MAX = 24
MINES_BET_MIN = 1
MINES_BET_MAX = 500
MINES_GRIDS = {"3": (9, 6), "5": (25, 24), "7": (49, 20)}
MINES_GAMES = {}

GIFT_CATALOG = {
    "tg15": {"name": "Мишка", "price": 15},
    "tg25": {"name": "Подарочек", "price": 25},
    "tg50": {"name": "Ёлочка", "price": 50},
    "tg75": {"name": "Снеговик", "price": 75},
    "tg100": {"name": "Мишка XL", "price": 100},
    "tg150": {"name": "Ракета", "price": 150},
    "tg250": {"name": "Корона зимы", "price": 250},
    "tg500": {"name": "Легенда трасс", "price": 500},
}

GIFT_MARKUP = 1.20
GIFT_MARKET = {"list": [], "ts": 0}
GIFT_MARKET_LOCK = threading.Lock()
GIFT_NAMES = {"m": {}, "ts": 0}


GIFT_NAME_MAP = {
    "5170145012310081615": "Сердечко 💝",
    "5170233102089322756": "Мишка 🧸",
    "5170250947678437525": "Подарок 🎁",
    "5168103777563050263": "Роза 🌹",
    "5170144170496491616": "Торт 🎂",
    "5170314324215857265": "Букет 💐",
    "5170564780938756245": "Ракета 🚀",
    "5168043875654172773": "Кубок 🏆",
    "5170690322832818290": "Кольцо 💍",
    "5170521118301225164": "Бриллиант 💎",
    "6028601630662853006": "Шампанское 🍾",
    "6046178578163303744": "Торт 🎂",
    "5992502615223568003": "Мишка 🧸",
}


def _gift_display_name(gid):
    gid = str(gid)
    info = _gift_names().get(gid)
    if info and info.get("name"):
        return info["name"]
    return GIFT_NAME_MAP.get(gid, "TG-подарок " + gid)


def _gift_names():
    now = time.time()
    if GIFT_NAMES["m"] and now - GIFT_NAMES["ts"] < 86400:
        return GIFT_NAMES["m"]
    m = {gid: {"name": nm, "sn": ""} for gid, nm in GIFT_NAME_MAP.items()}
    for url in ("https://cdn.jsdelivr.net/gh/ssamy2/TG_Photos@main/Gifts_Details.json",
                "https://cdn.jsdelivr.net/gh/ssamy2/TelegramGiftsAssests@main/Gifts_Details.json"):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            items = []
            if isinstance(data, dict):
                items = (data.get("unupgraded") or []) + (data.get("upgraded") or [])
            elif isinstance(data, list):
                items = data
            for it in items:
                try:
                    full = it.get("full_name") or ""
                    sn = it.get("short_name") or ""
                    for gid in (it.get("id"), it.get("regular_id")):
                        gid = str(gid or "").strip()
                        if gid and gid not in GIFT_NAME_MAP and gid not in m:
                            m[gid] = {"name": full or "Подарок", "sn": sn}
                except Exception:
                    continue
        except Exception as e:
            print("gift names error:", url, e)
    GIFT_NAMES["m"] = m
    GIFT_NAMES["ts"] = now
    return m


def _tg_api(method, payload=None):
    url = "https://api.telegram.org/bot" + BOT_TOKEN + "/" + method
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))

GIFT_IMG_DIR = "/data/gift_imgs"
try:
    os.makedirs(GIFT_IMG_DIR, exist_ok=True)
except Exception:
    pass


def _gift_img_url(fuid, fid):
    if not fuid or not fid:
        return ""
    fn = "".join(ch for ch in str(fuid) if ch.isalnum() or ch in "-_") + ".webp"
    path = os.path.join(GIFT_IMG_DIR, fn)
    if not os.path.exists(path):
        try:
            r = _tg_api("getFile", {"file_id": fid})
            fp = (r.get("result") or {}).get("file_path")
            if not fp:
                return ""
            req = urllib.request.Request("https://api.telegram.org/file/bot" + BOT_TOKEN + "/" + fp,
                                         headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = resp.read()
            if data:
                with open(path, "wb") as f:
                    f.write(data)
        except Exception as e:
            print("gift img error:", e)
            return ""
    return "/api/giftimg?u=" + fn

def refresh_gift_market(force=False):
    try:
        with GIFT_MARKET_LOCK:
            now = time.time()
            if not force and GIFT_MARKET["list"] and now - GIFT_MARKET["ts"] < 600:
                return GIFT_MARKET["list"]
            res = _tg_api("getAvailableGifts")
            if not res.get("ok"):
                raise RuntimeError(str(res.get("description")))
            lst = []
            for g in res.get("result", {}).get("gifts", []) or []:
                try:
                    st = g.get("sticker") or {}
                    th = st.get("thumbnail") or {}
                    lst.append({
                        "id": str(g.get("id")),
                        "tg": int(g.get("star_count", 0)),
                        "left": int(g.get("remaining_count", 0) or 0),
                        "total": int(g.get("total_count", 0) or 0),
                        "price": int(math.ceil(int(g.get("star_count", 0)) * GIFT_MARKUP)),
                        "tfid": th.get("file_id") or "",
                        "tuid": th.get("file_unique_id") or "",
                        "sfid": st.get("file_id") or "",
                        "suid": st.get("file_unique_id") or "",
                    })
                except Exception:
                    continue
            lst.sort(key=lambda x: x["tg"])
            nm = _gift_names()
            for x in lst:
                info = nm.get(x["id"])
                if info:
                    x["name"] = info["name"]
                x["img"] = "https://cdn.jsdelivr.net/gh/ssamy2/TG_Photos@main/webp/by_id/" + x["id"] + ".webp"
            if lst:
                GIFT_MARKET["list"] = lst
                GIFT_MARKET["ts"] = now
            return GIFT_MARKET["list"]
    except Exception as e:
        print("gift market error:", e)
        return GIFT_MARKET["list"]


def send_real_gift(uid, gid):
    try:
        r = _tg_api("sendGift", {"gift_id": gid, "user_chat_id": int(uid),
                                 "text": "От @MishkaRunGame_bot ❤️"})
        return bool(r.get("ok"))
    except Exception as e:
        print("send_gift error:", e)
        return False


ARENA = {"round": None, "last": None, "n": 0}


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, obj):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)
    except Exception as e:
        print("save error:", path, e)


def load_all():
    global PLAYERS, REQUESTS, SEASON, PROMOS
    PLAYERS = load_json(PLAYERS_FILE, {})
    REQUESTS = load_json(REQUESTS_FILE, [])
    SEASON = load_json(SEASON_FILE, {"num": "", "paid": False})
    PROMOS = load_json(PROMOS_FILE, {})
    _ch = False
    if "MISHKAMAX" not in PROMOS:
        PROMOS["MISHKAMAX"] = {"uses": 1, "used": [], "reward": 100}
        PROMOS["MOONBOOST26"] = {"uses": 1, "used": [], "reward": 100}
        PROMOS["BEARPOWER"] = {"uses": 1, "used": [], "reward": 100}
        _ch = True
    if _ch:
        save_json(PROMOS_FILE, PROMOS)
        reset = load_json(RESET_FILE, {"zeroed2": False})
        if not reset.get("zeroed2"):
            for p in PLAYERS.values():
                p["best"] = 0
                p["seasonPts"] = 0
        save_players()
        save_json(RESET_FILE, {"zeroed2": True})
        print("records reset to 0 for all players")


def save_players():
    save_json(PLAYERS_FILE, PLAYERS)


def week_num():
    return time.strftime("%G-%V")


def cr_hash(n):
    h = n & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 3266489917) & 0xFFFFFFFF
    h = (h ^ (h >> 16)) & 0xFFFFFFFF
    return h / 4294967296.0


CRASH_BANDS = [
    (0.78, 1.01, 1.99),
    (0.95, 2.00, 4.99),
    (0.99, 5.00, 7.99),
    (0.998, 8.00, 10.99),
    (1.00, 11.00, 14.00),
]


def cr_mult_of(idx):
    r = cr_hash((idx * 2654435761) % 4294967296)
    prev = 0.0
    for top, lo, hi in CRASH_BANDS:
        if r < top:
            cnt = int(round((hi - lo) * 100)) + 1
            f = (r - prev) / (top - prev) if top > prev else 0.0
            i = min(int(f * cnt), cnt - 1)
            return round(lo + i * 0.01, 2)
        prev = top
    return 14.0


def cr_fly_ms(m):
    if m <= 1.01:
        return 0
    d = m - 1.01
    return int(1000 * (-CRASH_A + math.sqrt(CRASH_A * CRASH_A + 4.0 * CRASH_B * d)) / (2.0 * CRASH_B))


def cr_rate_of(idx):
    return CRASH_B


def cr_round_dur(idx):
    return CRASH_BET_MS + cr_fly_ms(cr_mult_of(idx))


CRASH_ANCHOR = {"idx": None, "start": 0}


def cr_anchor(ms):
    if CRASH_ANCHOR["idx"] is not None and ms >= CRASH_ANCHOR["start"] - 2000:
        idx = CRASH_ANCHOR["idx"]
        start = CRASH_ANCHOR["start"]
    else:
        idx = int((ms - CRASH_EPOCH) / (CRASH_BET_MS + 20000))
        start = CRASH_EPOCH + idx * (CRASH_BET_MS + 20000)
    while start > ms:
        idx -= 1
        start -= cr_round_dur(idx)
    while ms >= start + cr_round_dur(idx):
        start += cr_round_dur(idx)
        idx += 1
    CRASH_ANCHOR["idx"] = idx
    CRASH_ANCHOR["start"] = start
    return idx, start


def cr_phase(ms):
    idx, start = cr_anchor(ms)
    off = ms - start
    fly = cr_fly_ms(cr_mult_of(idx))
    if off < CRASH_BET_MS:
        return idx, "bet", off, CRASH_BET_MS - off, idx
    return idx, "fly", off - CRASH_BET_MS, CRASH_BET_MS + fly - off, idx


def cr_mult_at(ms):
    idx, ph, t, left, _prev = cr_phase(ms)
    if ph == "bet":
        return 1.0
    m = 1.01 + CRASH_A * (t / 1000.0) + CRASH_B * (t / 1000.0) ** 2
    return min(cr_mult_of(idx), math.floor(m * 100) / 100.0)


def cr_auto_cross_ms(idx, auto):
    cap = cr_mult_of(idx)
    if auto is None or auto <= 1.01 or auto >= cap:
        return None
    d = auto - 1.01
    return int(1000 * (-CRASH_A + math.sqrt(CRASH_A * CRASH_A + 4.0 * CRASH_B * d)) / (2.0 * CRASH_B))


def cr_settle_auto(idx, ms):
    with LOCK:
        rd = CRASH_BETS.get(idx)
        if not rd:
            return
        _i, start = cr_anchor(ms)
        t_fly = (ms - start) - CRASH_BET_MS
        if t_fly < 0:
            return
        changed = False
        for uid, b in rd.items():
            if b.get("cash") is not None:
                continue
            auto = b.get("auto")
            if not auto:
                continue
            cross = cr_auto_cross_ms(idx, auto)
            if cross is None:
                continue
            if t_fly >= cross:
                mx = round(auto, 2)
                win = int(b["amt"] * mx)
                p = PLAYERS.get(uid)
                if p:
                    p["stars"] = int(p.get("stars", 0) or 0) + win
                    p["ts"] = time.time()
                b["cash"] = mx
                changed = True
        if changed:
            save_players()


def crash_auto_loop():
    while True:
        try:
            ms = int(time.time() * 1000)
            idx, ph, t, left, _prev = cr_phase(ms)
            if ph == "fly":
                cr_settle_auto(idx, ms)
        except Exception:
            pass
        time.sleep(0.1)


def cr_state_response(user, ms):
    idx, ph, t, left, prev_idx = cr_phase(ms)
    if ph == "fly":
        cr_settle_auto(idx, ms)
        rate = cr_rate_of(idx)
        m = min(cr_mult_of(idx), math.floor((1.01 + CRASH_A * (t / 1000.0) + CRASH_B * (t / 1000.0) ** 2) * 100) / 100.0)
        phase = "fly"
    else:
        phase = "bet"
        m = 1.0
        rate = cr_rate_of(idx)
    _, start = cr_anchor(ms)
    sched = []
    s_idx, s_start = idx, start
    for _ in range(8):
        m2 = cr_mult_of(s_idx)
        fly2 = cr_fly_ms(m2)
        sched.append({"idx": s_idx, "start": s_start, "fly": fly2, "mult": m2})
        s_start += CRASH_BET_MS + fly2
        s_idx += 1
    with LOCK:
        rd = dict(CRASH_BETS.get(idx, {}))
        online = sum(1 for p in PLAYERS.values()
                     if time.time() - float(p.get("ts", 0) or 0) < ONLINE_SEC)
    bets = []
    for uid, b in rd.items():
        p = PLAYERS.get(uid) or {}
        bets.append({"uid": uid, "name": b.get("name") or "Игрок",
                     "avatar": p.get("avatar") or "snow", "lvl": player_level(p),
                     "amt": b["amt"],
                     "cash": bool(b.get("cash")),
                     "mult": float(b["cash"]) if b.get("cash") else (m if ph == "fly" else 0.0)})
    my = None
    my_stars = None
    if user:
        uid = str(user.get("id", ""))
        b = rd.get(uid)
        if b:
            my = {"amt": b["amt"], "auto": b.get("auto"), "cash": bool(b.get("cash")),
                  "mult": float(b["cash"]) if b.get("cash") else (m if ph == "fly" else 0.0)}
        p = PLAYERS.get(uid)
        if p:
            my_stars = int(p.get("stars", 0) or 0)
    hist = [cr_mult_of(idx - 1 - k) for k in range(20) if idx - 1 - k >= 0]
    return {"ok": True, "now": ms, "idx": idx, "phase": phase, "t": t, "left": left,
            "mult": m, "rate": rate, "crashAt": cr_mult_of(idx),
            "nextMs": left, "bets": bets, "me": my, "wallet": my_stars,
            "hist": hist, "online": online,
            "start": start, "schedule": sched}
def mn_positions(seed, n_mines, cells=MINES_CELL):
    arr = list(range(cells))
    pos = []
    k = 0
    while len(pos) < n_mines and arr:
        h = int(hashlib.sha256(f"{seed}:{k}".encode()).hexdigest()[:12], 16)
        c = h % len(arr)
        pos.append(arr.pop(c))
        k += 1
    return pos


def mn_mult_of(mines, picks, cells=MINES_CELL):
    if picks <= 0:
        return 1.0
    m = 0.99
    for j in range(picks):
        m *= (cells - j) / (cells - mines - j)
    m = min(m, float(mines) * 10.0)
    return math.floor(m * 100) / 100.0


def player_level(p):
    return min(50, 1 + int(p.get("best", 0) or 0) // 300)


def ensure_season():
    global SEASON
    wk = week_num()
    with LOCK:
        if SEASON.get("num") == wk:
            return
        prev = SEASON.get("num", "")
        if prev:
            ranked = []
            for uid, p in PLAYERS.items():
                if p.get("seasonNum") == prev:
                    pts = int(p.get("seasonPts", 0) or 0)
                    if pts > 0:
                        ranked.append((uid, pts, p))
            ranked.sort(key=lambda x: x[1], reverse=True)
            if ranked:
                winner = ranked[0][2].get("name") or "игрок"
                for i, (uid, pts, p) in enumerate(ranked[:10]):
                    if i < len(SEASON_PRIZES):
                        p["stars"] = int(p.get("stars", 0) or 0) + SEASON_PRIZES[i]
                save_players()
                try:
                    bot.send_message(ADMIN_ID, f"🏆 Сезон {prev} завершён! Победитель: {winner}. Топ-10 получил звёзды.")
                except Exception:
                    pass
        SEASON = {"num": wk, "paid": True}
        for p in PLAYERS.values():
            p["seasonNum"] = wk
            p["seasonStart"] = int(p.get("best", 0) or 0)
            p["seasonPts"] = 0
        save_json(SEASON_FILE, SEASON)


def validate_init_data(init_data):
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
        given_hash = pairs.pop("hash", None)
        if not given_hash:
            return None
        dcs = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
        secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        calc = hmac.new(secret, dcs.encode(), hashlib.sha256).hexdigest()
        if calc != given_hash:
            return None
        return json.loads(pairs.get("user", "{}"))
    except Exception:
        return None


def display_name(p):
    if p is None:
        return "Игрок"
    if isinstance(p, dict):
        uname = p.get("username")
        fname = p.get("first_name")
    else:
        uname = getattr(p, "username", None)
        fname = getattr(p, "first_name", None)
    if uname:
        return "@" + uname
    return fname or "Игрок"


def esc(s):
    return html.escape(str(s or ""), quote=False)


def add_request(req):
    if not isinstance(req, dict):
        return None
    req["time"] = req.get("time") or int(time.time() * 1000)
    req["id"] = req.get("id") or f"{req.get('uid')}_{req['time']}"
    with LOCK:
        if any(r.get("id") == req["id"] for r in REQUESTS):
            return req["id"]
        REQUESTS.append(req)
        save_json(REQUESTS_FILE, REQUESTS)
    return req["id"]


def remove_request(rid):
    with LOCK:
        REQUESTS[:] = [r for r in REQUESTS if r.get("id") != rid]
        save_json(REQUESTS_FILE, REQUESTS)


def merge_user(user, data):
    uid = str(user.get("id", ""))
    if not uid:
        return None
    wk = week_num()
    with LOCK:
        old = PLAYERS.get(uid, {})
        best_new = max(int(old.get("best", 0) or 0), int(data.get("best", 0) or 0))
        if old.get("seasonNum") == wk:
            season_start = int(old.get("seasonStart", 0) or 0)
        else:
            season_start = best_new
        pts = max(0, best_new - season_start)
        av = data.get("avatar")
        avatar = av if av in AVATAR_IDS else (old.get("avatar") or "snow")
        run = int(data.get("runStars", 0) or 0)
        if run < 0:
            run = 0
        stars = int(old.get("stars", 0) or 0) + run
        inv = list(old.get("inv", []) or [])
        skins = sorted(set(old.get("skins", []) or []) | set(data.get("skins", []) or []))
        rec = {
            "id": uid,
            "username": (user.get("username") or "").lstrip("@"),
            "name": user.get("first_name") or "Игрок",
            "stars": stars,
            "best": best_new,
            "inv": inv,
            "skins": skins,
            "currentSkin": old.get("currentSkin") or "bear",
            "avatar": avatar,
            "boostUntil": int(old.get("boostUntil", 0) or 0),
            "passUntil": int(old.get("passUntil", 0) or 0),
            "seasonNum": wk, "seasonStart": season_start, "seasonPts": pts,
            "ts": time.time(),
        }
        PLAYERS[uid] = rec
        save_players()
        out = dict(rec)
        return out


def grant_or_create(uid, kind, n):
    with LOCK:
        p = PLAYERS.get(uid)
        if not p:
            PLAYERS[uid] = {"id": uid, "username": "", "name": "Игрок",
                            "stars": 0, "best": 0, "inv": [], "skins": [],
                            "currentSkin": "bear", "avatar": "snow",
                            "boostUntil": 0, "passUntil": 0,
                            "seasonNum": week_num(), "seasonStart": 0, "seasonPts": 0, "ts": 0}
            p = PLAYERS[uid]
        if kind == "stars":
            p["stars"] = int(p.get("stars", 0) or 0) + n
        elif kind == "skin":
            if n not in (p.get("skins") or []):
                p.setdefault("skins", []).append(n)
        elif kind == "boost":
            base = int(p.get("boostUntil", 0) or 0)
            p["boostUntil"] = max(base, int(time.time() * 1000)) + n * 86400000
        elif kind == "pass":
            base = int(p.get("passUntil", 0) or 0)
            p["passUntil"] = max(base, int(time.time() * 1000)) + 30 * 86400000
        save_players()
        return True


def grant_to(uid, kind, n):
    with LOCK:
        p = PLAYERS.get(uid)
        if not p:
            return False
        if kind == "stars":
            p["stars"] = int(p.get("stars", 0) or 0) + n
        elif kind == "skin":
            if n not in (p.get("skins") or []):
                p.setdefault("skins", []).append(n)
        elif kind == "gift":
            if n not in (p.get("inv") or []):
                p.setdefault("inv", []).append(n)
        save_players()
        return True


def notify_admin(text):
    try:
        bot.send_message(ADMIN_ID, text, parse_mode="HTML")
    except Exception:
        pass


def notify_admin_request(req):
    try:
        name = esc(req.get("name") or "игрок")
        uid = str(req.get("uid") or "?")
        uname = (req.get("username") or "").strip()
        markup = InlineKeyboardMarkup()
        if uname:
            markup.add(InlineKeyboardButton(f"💬 Написать @{uname}", url=f"https://t.me/{uname}"))
        if req.get("type") == "stars":
            n = req.get("n", 0)
            markup.add(
                InlineKeyboardButton("✅ Отправил", callback_data=f"wd_ok_{uid}_{n}"),
                InlineKeyboardButton("❌ Отклонить", callback_data=f"wd_no_{uid}_{n}"))
            bot.send_message(ADMIN_ID,
                             f"💸💸💸 ВЫВОД ЗВЁЗД!\n\nИгрок: {name}\nID: <code>{uid}</code>\nСумма: {n} ⭐\n\n"
                             f"👉 Переведи игроку {n} звёзд и нажми «Отправил».",
                             parse_mode="HTML", reply_markup=markup)
        elif req.get("type") == "buy":
            gift = esc(req.get("gift", "?"))
            stars = req.get("n", 0)
            markup.add(InlineKeyboardButton("✅ Уведомление получено", callback_data=f"buy_ok_{uid}"))
            bot.send_message(ADMIN_ID,
                             f"🛒🛒🛒 ПОКУПКА ПОДАРКА!\n\nИгрок: {name}\nID: <code>{uid}</code>\n"
                             f"Подарок: {gift}\nСписано: {stars} ⭐\n\n"
                             f"👉 Отправь подарок игроку в Telegram и нажми «Уведомление получено».",
                             parse_mode="HTML", reply_markup=markup)
        else:
            gift = esc(req.get("gift", "?"))
            stars = req.get("stars", 0)
            markup.add(
                InlineKeyboardButton("🎁 Подарить автоматически", callback_data=f"gft_auto_{uid}"),
                InlineKeyboardButton("✅ Отправил", callback_data=f"gft_ok_{uid}"),
                InlineKeyboardButton("❌ Отклонить", callback_data=f"gft_no_{uid}"))
            bot.send_message(ADMIN_ID,
                             f"🔔🔔🔔 ЗАЯВКА НА ВЫВОД ПОДАРКА!\n\nИгрок: {name}\nID: <code>{uid}</code>\nПодарок: {gift} ({stars} ⭐)\n\n"
                             f"👉 Жми «Подарить автоматически», чтобы бот сам выдал подарок.",
                             parse_mode="HTML", reply_markup=markup)
    except Exception as e:
        print("notify_admin_request error:", e)


@bot.message_handler(commands=['data'])
def cmd_data(message):
    if message.from_user.id != ADMIN_ID:
        return
    now = time.time()
    online = sum(1 for p in PLAYERS.values() if now - float(p.get("ts", 0) or 0) < ONLINE_SEC)
    named = sum(1 for p in PLAYERS.values() if p.get("username"))
    txt = (f"📊 <b>Данные сервера</b>\n\n"
           f"Игроков всего: <b>{len(PLAYERS)}</b>\n"
           f"С юзернеймом: <b>{named}</b>\n"
           f"Онлайн (посл. {ONLINE_SEC // 60} мин): <b>{online}</b>\n"
           f"Заявок на вывод: <b>{len(REQUESTS)}</b>\n"
           f"Активных раундов мин: <b>{len(MINES_GAMES)}</b>\n"
           f"Раунд Арены: <b>{'идёт #' + str(ARENA['round']['id']) if ARENA.get('round') else 'нет'}</b>\n"
           f"Сезон: <b>{SEASON.get('num', '—')}</b>")
    bot.send_message(message.chat.id, txt, parse_mode="HTML")


@bot.message_handler(commands=['promocode'])
def cmd_promocode(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) >= 3 and parts[1].lower() == "del":
        code = parts[2].upper()
        with LOCK:
            if code in PROMOS:
                PROMOS.pop(code, None)
                save_json(PROMOS_FILE, PROMOS)
                bot.send_message(message.chat.id, f"🗑 Промокод «{code}» удалён — больше не работает")
            else:
                bot.send_message(message.chat.id, f"Промокода «{code}» нет")
        return
    if len(parts) < 2:
        lines = []
        for c, p in PROMOS.items():
            left = max(0, int(p.get("uses", 0)) - len(p.get("used", []) or []))
            lines.append(f"«{c}» — {p.get('reward', 0)} ⭐, осталось {left}/{p.get('uses', 0)}")
        txt = "🎟 Промокоды:\n" + ("\n".join(lines) if lines else "пока нет")
        bot.send_message(message.chat.id, txt)
        return
    code = parts[1].upper()
    try:
        uses = int(parts[2]) if len(parts) > 2 else 10
    except Exception:
        uses = 10
    try:
        reward = int(parts[3]) if len(parts) > 3 else 50
    except Exception:
        reward = 50
    with LOCK:
        PROMOS[code] = {"uses": uses, "used": [], "reward": reward}
        save_json(PROMOS_FILE, PROMOS)
    bot.send_message(message.chat.id, f"✅ Промокод «{code}» создан: {uses} активаций по {reward} ⭐")


@bot.message_handler(content_types=['successful_payment'])
def got_payment(message):
    payload = message.successful_payment.invoice_payload
    amount = message.successful_payment.total_amount
    uid = str(message.from_user.id)
    name = display_name(message.from_user)

    if payload.startswith("pay_"):
        item_id = payload.split('_', 1)[1]
        if item_id.startswith("boost"):
            days = {"boost1": 1, "boost2": 2, "boost3": 5}.get(item_id, 1)
            grant_or_create(uid, "boost", days)
            text = "✅ Оплата прошла: буст x3!\nОткрой игру — буст активируется автоматически:"
        elif item_id == "pass":
            grant_or_create(uid, "pass", 1)
            text = "✅ Оплата прошла: Пропуск активирован!\nОткрой игру — он включится автоматически:"
        else:
            text = "✅ Оплата прошла!\nОткрой игру:"
        notify_admin(f"💰 ПОКУПКА! Игрок {esc(name)} купил {esc(item_id)}.")
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🎮 Открыть игру",
                                        url=f"https://t.me/{BOT_USERNAME}/{APP_SHORT_NAME}?startapp=menu"))
        bot.send_message(message.chat.id, text, reply_markup=markup)
        return

    grant_or_create(uid, "stars", amount)
    notify_admin(f"💰 ПОПОЛНЕНИЕ! Игрок {esc(name)} купил {amount} звёзд — начислено на сервере.")
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🎮 Открыть игру",
                                    url=f"https://t.me/{BOT_USERNAME}/{APP_SHORT_NAME}?startapp=menu"))
    bot.send_message(message.chat.id,
                     f"✅ Оплата прошла! {amount} ⭐ уже зачислены.\n"
                     "Открой игру — звёзды будут на месте (перезайди, если она уже открыта):",
                     reply_markup=markup)


@bot.callback_query_handler(func=lambda c: c.data.startswith(("wd_ok_", "wd_no_", "gft_ok_", "gft_no_", "gft_auto_", "buy_ok_")))
def cb_requests(c):
    try:
        d = c.data
        if d.startswith("buy_ok_"):
            parts = d.split("_")
            uid = parts[2]
            with LOCK:
                rids = [r["id"] for r in REQUESTS if r.get("uid") == uid and r.get("type") == "buy"]
            for rid in rids:
                remove_request(rid)
            try:
                bot.edit_message_text("🛒 Отмечено: уведомление о покупке получено.", c.message.chat.id, c.message.message_id)
            except Exception:
                pass
            bot.answer_callback_query(c.id)
            return
        if d.startswith("gft_auto_"):
            parts = d.split("_")
            uid = parts[2]
            with LOCK:
                rids = [r["id"] for r in REQUESTS if r.get("uid") == uid and r.get("type") == "gift"]
            for rid in rids:
                req = next((r for r in REQUESTS if r.get("id") == rid), None)
                if req:
                    gid = req.get("id_gift") or req.get("gid")
                    if gid:
                        grant_to(uid, "gift", gid)
                    try:
                        bot.send_message(int(uid), "🎁 Подарок отправлен тебе!\nОт @MishkaRunGame_bot ❤️")
                    except Exception:
                        pass
                    remove_request(rid)
            try:
                bot.edit_message_text("🎁 Подарок выдан автоматически.", c.message.chat.id, c.message.message_id)
            except Exception:
                pass
            bot.answer_callback_query(c.id)
            return
        if d.startswith("wd_ok_") or d.startswith("wd_no_"):
            parts = d.split("_")
            uid, n = parts[2], int(parts[3])
            rid = None
            with LOCK:
                for r in REQUESTS:
                    if r.get("uid") == uid and r.get("type") == "stars" and int(r.get("n", 0)) == n:
                        rid = r["id"]
                        break
            if d.startswith("wd_ok_"):
                if rid:
                    remove_request(rid)
                try:
                    bot.send_message(int(uid), f"✅ Админ перевёл тебе {n} ⭐! Проверь баланс Telegram.")
                except Exception:
                    pass
                try:
                    bot.edit_message_text("✅ Отмечено: звёзды переведены.", c.message.chat.id, c.message.message_id)
                except Exception:
                    pass
            else:
                if rid:
                    remove_request(rid)
                grant_to(uid, "stars", n)
                try:
                    bot.send_message(int(uid), "❌ Твоя заявка на вывод отклонена админом — звёзды вернулись на баланс.")
                except Exception:
                    pass
                try:
                    bot.edit_message_text("❌ Заявка отклонена, звёзды возвращены.", c.message.chat.id, c.message.message_id)
                except Exception:
                    pass
        else:
            parts = d.split("_")
            uid = parts[2]
            with LOCK:
                rids = [r["id"] for r in REQUESTS if r.get("uid") == uid and r.get("type") not in ("stars", "buy")]
            for rid in rids:
                remove_request(rid)
            if d.startswith("gft_ok_"):
                try:
                    bot.send_message(int(uid), "✅ Подарок отправлен! Проверь свои подарки в Telegram.")
                except Exception:
                    pass
                try:
                    bot.edit_message_text("✅ Отмечено: подарок выдан.", c.message.chat.id, c.message.message_id)
                except Exception:
                    pass
            else:
                try:
                    bot.send_message(int(uid), "❌ Твоя заявка на вывод отклонена админом.")
                except Exception:
                    pass
                try:
                    bot.edit_message_text("❌ Заявка отклонена.", c.message.chat.id, c.message.message_id)
                except Exception:
                    pass
        bot.answer_callback_query(c.id)
    except Exception as e:
        print("callback error:", e)
        try:
            bot.answer_callback_query(c.id)
        except Exception:
            pass


# ================= АРЕНА =================

def arena_round_new():
    ARENA["n"] += 1
    seed = f"arena:{int(time.time()*1000)}:{os.urandom(8).hex()}"
    ghash = hashlib.sha256(seed.encode()).hexdigest()
    return {"id": ARENA["n"], "seed": seed, "hash": ghash,
            "created": time.time(), "phase": "countdown",
            "started": None,
            "players": [], "finished": 0,
            "result": None}


def arena_draw(r):
    total = sum(pl["stake"] for pl in r["players"])
    if not r["players"] or total <= 0:
        r["phase"] = "finished"
        r["finished"] = time.time()
        r["result"] = None
        return
    h = int(hashlib.sha256(f"{r['seed']}:draw".encode()).hexdigest()[:12], 16) % total
    acc = 0
    winner = r["players"][0]
    for pl in r["players"]:
        acc += pl["stake"]
        if h < acc:
            winner = pl
            break
    win = int(total * (1 - ARENA_FEE))
    mx = round(win / max(1, winner["stake"]), 2)
    grant_to(winner["uid"], "stars", win)
    lp_event(winner["uid"], "arenaWin", None)
    r["phase"] = "finished"
    r["finished"] = time.time()
    r["result"] = {"uid": winner["uid"], "name": winner["name"],
                   "avatar": winner["avatar"], "mult": mx, "win": win,
                   "chance": round(100.0 * winner["stake"] / total, 2),
                   "hash": r["hash"], "seed": r["seed"],
                   "total": total,
                   "players": [{"name": pl["name"], "uid": pl["uid"],
                                "stake": pl["stake"],
                                "chance": round(100.0 * pl["stake"] / total, 2)}
                               for pl in r["players"]]}
    notify_admin(f"🏟 Арена #{r['id']}: победил {esc(winner['name'])} "
                 f"(ставка {winner['stake']} ⭐ из банка {total} ⭐, икс x{mx})")


def arena_loop():
    while True:
        try:
            with LOCK:
                r = ARENA.get("round")
                if r:
                    now = time.time()
                    if r["phase"] == "countdown":
                        if len(r["players"]) >= 2 and not r.get("started"):
                            r["started"] = now
                        if r.get("started") and now - r["started"] >= ARENA_WAIT:
                            arena_draw(r)
                    elif r["phase"] == "finished" and r["finished"] and now - r["finished"] >= ARENA_SHOW:
                        ARENA["round"] = None
        except Exception:
            pass
        time.sleep(0.1)


def arena_state(user):
    now = time.time()
    with LOCK:
        r = ARENA.get("round")
        uid = str(user.get("id", "")) if user else ""
        my = None
        rnd = None
        if r:
            total = sum(pl["stake"] for pl in r["players"])
            if r["phase"] == "countdown":
                if r.get("started"):
                    left = max(0, int(ARENA_WAIT - (now - r["started"])))
                else:
                    left = None
                phase = "countdown"
            else:
                left = max(0, int(ARENA_SHOW - (now - r["finished"])))
                phase = "finished"
            players = [{"uid": pl["uid"], "name": pl["name"], "avatar": pl["avatar"],
                        "stake": pl["stake"],
                        "chance": round(100.0 * pl["stake"] / total, 2) if total else 0}
                       for pl in r["players"]]
            for pl in players:
                if pl["uid"] == uid:
                    my = {"stake": pl["stake"], "chance": pl["chance"]}
            rnd = {"id": r["id"], "phase": phase, "left": left, "hash": r["hash"],
                   "players": players, "total": total,
                   "result": r["result"] if phase == "finished" else None,
                   "maxp": ARENA_MAXP}
        last = ARENA.get("last")
        p = PLAYERS.get(uid)
        return {"ok": True, "round": rnd, "last": last,
                "stars": int(p.get("stars", 0) or 0) if p else None}
# ================= API =================

class ApiHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _reply(self, code, body, ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def do_OPTIONS(self):
        self._reply(204, b"")

    def do_GET(self):
        try:
            if self.path.startswith("/api/leaderboard"):
                ensure_season()
                now = time.time()
                with LOCK:
                    players = [dict(p) for p in PLAYERS.values()]
                online = sum(1 for p in players if now - p.get("ts", 0) < ONLINE_SEC)
                named = [p for p in players if p.get("username")]
                named.sort(key=lambda p: p.get("best", 0), reverse=True)
                top = [{"id": p["id"], "name": "@" + p["username"], "best": p.get("best", 0),
                        "wallet": p.get("stars", 0),
                        "avatar": p.get("avatar") or "snow", "lvl": player_level(p),
                        "online": (now - p.get("ts", 0)) < ONLINE_SEC} for p in named[:50]]
                self._reply(200, json.dumps({"ok": True, "online": online, "total": len(players),
                                             "top": top}, ensure_ascii=False).encode("utf-8"))
            elif self.path.startswith("/api/requests"):
                with LOCK:
                    lst = list(REQUESTS)
                self._reply(200, json.dumps({"ok": True, "list": lst}, ensure_ascii=False).encode("utf-8"))
            else:
                try:
                    base = os.path.dirname(os.path.abspath(__file__))
                    roots = []
                    for root in (base, os.getcwd(), "/app", "/data", os.path.dirname(base)):
                        if root and os.path.isdir(root) and root not in roots:
                            roots.append(root)
                    idx_path = None
                    for root in roots:
                        try:
                            for dirpath, dirnames, filenames in os.walk(root):
                                if dirpath[len(root):].count(os.sep) > 3:
                                    dirnames[:] = []
                                    continue
                                for fn in filenames:
                                    if fn.lower() in ("index.html", "index.html.txt"):
                                        idx_path = os.path.join(dirpath, fn)
                                        break
                                if idx_path:
                                    break
                        except Exception:
                            pass
                        if idx_path:
                            break
                    if idx_path:
                        with open(idx_path, "rb") as f:
                            self._reply(200, f.read(), "text/html; charset=utf-8")
                    else:
                        listing = []
                        for root in roots:
                            try:
                                listing.append(root + ": " + ", ".join(sorted(os.listdir(root))[:40]))
                            except Exception:
                                pass
                        msg = "no index. files: " + " | ".join(listing)
                        print(msg)
                        self._reply(404, msg.encode("utf-8"), "text/plain")
                except Exception as e:
                    print("serve index error:", e)
                    self._reply(404, b'{"ok": false, "error": "no index"}', "text/plain")
        except Exception as e:
            print("GET error:", e)
            self._reply(500, b'{"ok": false}')

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0) or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                data = json.loads(raw)
            except Exception:
                data = {}

            if self.path.startswith("/api/requests/done"):
                rid = data.get("id")
                cancel = bool(data.get("cancel"))
                mode = data.get("mode") or ""
                req = None
                with LOCK:
                    req = next((r for r in REQUESTS if r.get("id") == rid), None)
                uid = str(req.get("uid") or "") if req else ""
                if req and mode == "auto" and req.get("type") != "stars":
                    gid = req.get("id_gift") or req.get("gid")
                    if gid:
                        grant_to(uid, "gift", gid)
                    try:
                        bot.send_message(int(uid), "🎁 Подарок отправлен тебе!\nОт @MishkaRunGame_bot ❤️")
                    except Exception:
                        pass
                    remove_request(rid)
                    notify_admin(f"🎁 Автоподарок выдан: {esc(req.get('name'))} — {_gift_display_name(gid)}")
                    self._reply(200, b'{"ok": true}')
                    return
                if req and cancel:
                    uid = str(req.get("uid") or "")
                    remove_request(rid)
                    if req.get("type") == "stars":
                        grant_to(uid, "stars", int(req.get("n", 0) or 0))
                        try:
                            bot.send_message(int(uid), "❌ Заявка на вывод отклонена — звёзды вернулись на баланс.")
                        except Exception:
                            pass
                    elif req.get("type") == "gift":
                        gid = req.get("id_gift") or req.get("gid")
                        if gid:
                            grant_to(uid, "gift", gid)
                        try:
                            bot.send_message(int(uid), "❌ Заявка отклонена — подарок вернулся в инвентарь. Открой игру заново.")
                        except Exception:
                            pass
                    elif req.get("type") == "buy":
                        grant_to(uid, "stars", int(req.get("n", 0) or 0))
                        try:
                            bot.send_message(int(uid), f"❌ Заявка отклонена — {req.get('n', 0)} ⭐ возвращены. Открой игру заново.")
                        except Exception:
                            pass
                    notify_admin(f"❌ Заявка отклонена в приложении (игрок {esc(req.get('name'))})")
                elif req:
                    remove_request(rid)
                    uid = str(req.get("uid") or "")
                    if req.get("type") in ("buy", "gift"):
                        try:
                            bot.send_message(int(uid), "✅ Подарок отправлен админом! Проверь чат с ботом.")
                        except Exception:
                            pass
                self._reply(200, b'{"ok": true}')

            elif self.path.startswith("/api/sync"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                uname = (user.get("username") or "").lstrip("@")
                if uname:
                    with LOCK:
                        p = PLAYERS.get(uid)
                        if p and p.get("username") != uname:
                            p["username"] = uname
                            save_players()
                        changed = False
                        for r in REQUESTS:
                            if r.get("uid") == uid and r.get("username") != uname:
                                r["username"] = uname
                                changed = True
                        if changed:
                            save_json(REQUESTS_FILE, REQUESTS)
                rec = merge_user(user, data)
                if not rec:
                    self._reply(400, b'{"ok": false, "error": "bad user"}')
                    return
                if int(data.get("runStars", 0) or 0) > 0:
                    qprog(uid, "run", 1)
                if int(data.get("best", 0) or 0) > 0:
                    qprog(uid, "runbest", int(data.get("best", 0) or 0), mode="max")
                lvl = player_level(rec)
                now = time.time()
                with LOCK:
                    online = sum(1 for p in PLAYERS.values()
                                 if now - float(p.get("ts", 0) or 0) < ONLINE_SEC)
                mg = MINES_GAMES.get(uid)
                mines_active = None
                if mg:
                    mines_active = {"id": uid, "mines": mg["mines"], "bet": mg["bet"],
                                    "picked": mg["picked"], "hash": mg["hash"]}
                payload = {"ok": True,
                           "you": {"id": rec["id"], "name": rec["name"], "stars": rec["stars"],
                                   "best": rec["best"], "inv": rec.get("inv", []),
                                   "skins": rec.get("skins", []), "currentSkin": rec.get("currentSkin"),
                                   "avatar": rec.get("avatar") or "snow",
                                   "boostUntil": rec.get("boostUntil", 0), "level": lvl,
                                   "seasonPts": rec.get("seasonPts", 0)},
                           "minesActive": mines_active,
                           "grant": [],
                           "online": online, "total": len(PLAYERS),
                           "week": SEASON.get("num", "")}
                self._reply(200, json.dumps(payload, ensure_ascii=False).encode("utf-8"))

            elif self.path.startswith("/api/promo"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                code = str(data.get("code", "")).strip().upper()
                reward = 0
                err = None
                if not code:
                    err = "nocode"
                else:
                    with LOCK:
                        pr = PROMOS.get(code)
                        if not pr:
                            err = "nocode"
                        else:
                            used = pr.setdefault("used", [])
                            if uid in used:
                                err = "used"
                            elif len(used) >= int(pr.get("uses", 0)):
                                err = "max"
                            else:
                                used.append(uid)
                                save_json(PROMOS_FILE, PROMOS)
                                reward = int(pr.get("reward", 0))
                if err:
                    self._reply(200, json.dumps({"ok": False, "error": err}).encode("utf-8"))
                    return
                grant_to(uid, "stars", reward)
                try:
                    bot.send_message(int(uid), f"🎟 Промокод {code} активирован! +{reward} ⭐ уже в игре.")
                except Exception:
                    pass
                notify_admin(f"🎟 Промокод {code}: {esc(display_name(user))} (@{(user.get('username') or '').lstrip('@')}, ID {uid}) → +{reward} ⭐")
                self._reply(200, json.dumps({"ok": True, "reward": reward}).encode("utf-8"))

            elif self.path.startswith("/api/buygift"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                gid = str(data.get("gift") or "")
                if gid.startswith("tg_"):
                    mlist = refresh_gift_market()
                    mg = next((x for x in mlist if x["id"] == gid[3:]), None)
                    if not mg:
                        self._reply(200, b'{"ok": false, "error": "nogift"}')
                        return
                    if mg.get("total") and mg.get("left") is not None and mg["left"] <= 0:
                        self._reply(200, b'{"ok": false, "error": "soldout"}')
                        return
                    price = int(mg["price"])
                    with LOCK:
                        me = PLAYERS.get(uid)
                        if not me:
                            self._reply(200, b'{"ok": false, "error": "nouser"}')
                            return
                        if int(me.get("stars", 0) or 0) < price:
                            self._reply(200, b'{"ok": false, "error": "stars"}')
                            return
                        me["stars"] = int(me.get("stars", 0) or 0) - price
                        me["ts"] = time.time()
                        save_players()
                        stars = me["stars"]
                    sent = send_real_gift(uid, mg["id"])
                    if sent:
                        try:
                            bot.send_message(int(uid), "🎁 Настоящий подарок Telegram отправлен тебе!\nПроверь чат с ботом ❤️")
                        except Exception:
                            pass
                        notify_admin(f"🎁 Реальный подарок отправлен: {esc(user.get('username') or uid)} — {_gift_display_name(mg['id'])} ({mg['tg']} ⭐ в TG, продан за {price} ⭐)")
                    else:
                        req = {"uid": uid, "type": "buy",
                               "gift": f"{_gift_display_name(mg['id'])} ({mg['tg']} ⭐)",
                               "n": price, "name": display_name(user),
                               "username": (user.get("username") or "").lstrip("@")}
                        add_request(req)
                        notify_admin_request(req)
                    self._reply(200, json.dumps({"ok": True, "stars": stars, "sent": sent}).encode("utf-8"))
                    return
                g = GIFT_CATALOG.get(gid)
                if not g:
                    self._reply(200, b'{"ok": false, "error": "nogift"}')
                    return
                price = int(g["price"])
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    if int(me.get("stars", 0) or 0) < price:
                        self._reply(200, b'{"ok": false, "error": "stars"}')
                        return
                    me["stars"] = int(me.get("stars", 0) or 0) - price
                    if gid not in (me.get("inv") or []):
                        me.setdefault("inv", []).append(gid)
                    me["ts"] = time.time()
                    save_players()
                    stars = me["stars"]
                self._reply(200, json.dumps({"ok": True, "stars": stars}).encode("utf-8"))

            elif self.path.startswith("/api/gifts"):
                lst = refresh_gift_market()
                self._reply(200, json.dumps({"ok": True, "gifts": lst}, ensure_ascii=False).encode("utf-8"))

            elif self.path.startswith("/api/giftimg"):
                try:
                    u = dict(parse_qsl(self.path.split("?", 1)[1])).get("u", "")
                except Exception:
                    u = ""
                if not u or len(u) > 80 or not u.endswith(".webp") or not u[:-5].isalnum():
                    self._reply(404, b'{"ok": false}')
                    return
                p = os.path.join(GIFT_IMG_DIR, u)
                if not os.path.exists(p):
                    self._reply(404, b'{"ok": false}')
                    return
                try:
                    with open(p, "rb") as f:
                        data = f.read()
                    self.send_response(200)
                    self.send_header("Content-Type", "image/webp")
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Cache-Control", "public, max-age=86400")
                    self.end_headers()
                    self.wfile.write(data)
                except Exception:
                    pass

            elif self.path.startswith("/api/request"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                req = data.get("req") or {}
                req["uid"] = str(user.get("id", "")) or str(req.get("uid", ""))
                req["username"] = (user.get("username") or "").lstrip("@")
                req["name"] = display_name(user)
                if req.get("type") == "gift" and req.get("id"):
                    req["id_gift"] = req.get("id")
                if req.get("type") == "stars":
                    try:
                        n = int(req.get("n", 0) or 0)
                    except Exception:
                        n = 0
                    if n < WD_MIN or n > WD_MAX:
                        self._reply(200, json.dumps({"ok": False, "error": "range"}).encode("utf-8"))
                        return
                    uid = str(user.get("id", ""))
                    with LOCK:
                        me = PLAYERS.get(uid)
                        if not me or int(me.get("stars", 0) or 0) < n:
                            self._reply(200, json.dumps({"ok": False, "error": "stars"}).encode("utf-8"))
                            return
                        me["stars"] = int(me.get("stars", 0) or 0) - n
                        me["ts"] = time.time()
                        save_players()
                    add_request(req)
                    notify_admin_request(req)
                    self._reply(200, json.dumps({"ok": True}).encode("utf-8"))
                    return
                rid = add_request(req)
                if rid:
                    notify_admin_request(req)
                self._reply(200, json.dumps({"ok": True, "id": rid}, ensure_ascii=False).encode("utf-8"))

            elif self.path.startswith("/api/mines/start"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                try:
                    mines = int(data.get("mines") or 0)
                    bet = int(data.get("bet") or 0)
                    grid = str(data.get("grid") or "5")
                except Exception:
                    mines, bet, grid = 0, 0, "5"
                cells, gmax = MINES_GRIDS.get(grid, MINES_GRIDS["5"])
                if not (1 <= mines <= gmax):
                    self._reply(200, b'{"ok": false, "error": "range"}')
                    return
                if bet < MINES_BET_MIN or bet > MINES_BET_MAX:
                    self._reply(200, b'{"ok": false, "error": "range"}')
                    return
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    stale = MINES_GAMES.get(uid)
                    if stale and time.time() - stale.get("created", 0) > 900:
                        me["stars"] = int(me.get("stars", 0) or 0) + int(stale.get("bet", 0) or 0)
                        MINES_GAMES.pop(uid, None)
                        save_players()
                    if uid in MINES_GAMES:
                        self._reply(200, b'{"ok": false, "error": "busy"}')
                        return
                    if int(me.get("stars", 0) or 0) < bet:
                        self._reply(200, b'{"ok": false, "error": "stars"}')
                        return
                    me["stars"] = int(me.get("stars", 0) or 0) - bet
                    me["ts"] = time.time()
                    save_players()
                    stars = me["stars"]
                seed = f"{uid}:{int(time.time() * 1000)}:{os.urandom(8).hex()}"
                ghash = hashlib.sha256(seed.encode()).hexdigest()
                MINES_GAMES[uid] = {"mines": mines, "bet": bet, "seed": seed, "cells": cells,
                                    "hash": ghash, "picked": [], "created": time.time()}
                self._reply(200, json.dumps({"ok": True, "stars": stars,
                                             "game": {"id": uid, "mines": mines, "bet": bet, "cells": cells,
                                                      "hash": ghash}}).encode("utf-8"))

            elif self.path.startswith("/api/mines/pick"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                try:
                    cell = int(data.get("cell", -1))
                except Exception:
                    cell = -1
                with LOCK:
                    g = MINES_GAMES.get(uid)
                    if not g:
                        self._reply(200, b'{"ok": false, "error": "nogame"}')
                        return
                    if cell < 0 or cell >= g.get("cells", MINES_CELL) or cell in g["picked"]:
                        self._reply(200, b'{"ok": false, "error": "bad"}')
                        return
                    mines = mn_positions(g["seed"], g["mines"], g.get("cells", MINES_CELL))
                    me = PLAYERS.get(uid)
                    if me:
                        me["ts"] = time.time()
                        save_players()
                    if cell in mines:
                        seed = g["seed"]
                        ghash = g["hash"]
                        mmines, mbet = g["mines"], g["bet"]
                        MINES_GAMES.pop(uid, None)
                        self._reply(200, json.dumps({"ok": True, "boom": True,
                                                     "seed": seed, "hash": ghash,
                                                     "minesN": mmines, "bet": mbet}).encode("utf-8"))
                        return
                    g["picked"].append(cell)
                    mult = mn_mult_of(g["mines"], len(g["picked"]), g.get("cells", MINES_CELL))
                    self._reply(200, json.dumps({"ok": True, "mult": mult}).encode("utf-8"))
                    return

            elif self.path.startswith("/api/mines/cashout"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                with LOCK:
                    g = MINES_GAMES.get(uid)
                    if not g:
                        self._reply(200, b'{"ok": false, "error": "nogame"}')
                        return
                    if not g["picked"]:
                        self._reply(200, b'{"ok": false, "error": "nopick"}')
                        return
                    mult = mn_mult_of(g["mines"], len(g["picked"]), g.get("cells", MINES_CELL))
                    win = int(g["bet"] * mult)
                    pos = mn_positions(g["seed"], g["mines"], g.get("cells", MINES_CELL))
                    seed, ghash = g["seed"], g["hash"]
                    me = PLAYERS.get(uid)
                    if not me:
                        MINES_GAMES.pop(uid, None)
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    me["stars"] = int(me.get("stars", 0) or 0) + win
                    me["ts"] = time.time()
                    save_players()
                    stars = me["stars"]
                    qprog(uid, "mines", 1)
                    lp_event(uid, "minesWin", g["mines"])
                    MINES_GAMES.pop(uid, None)
                self._reply(200, json.dumps({"ok": True, "win": win, "mult": mult,
                                             "mines": pos, "seed": seed, "hash": ghash,
                                             "stars": stars}).encode("utf-8"))

            elif self.path.startswith("/api/mines/state"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                with LOCK:
                    g = MINES_GAMES.get(uid)
                    if not g:
                        self._reply(200, b'{"ok": false, "game": false}')
                        return
                    out = {"ok": True, "game": {"id": uid, "mines": g["mines"], "bet": g["bet"],
                                                "cells": g.get("cells", MINES_CELL),
                                                "picked": g["picked"], "hash": g["hash"]}}
                self._reply(200, json.dumps(out).encode("utf-8"))

            elif self.path.startswith("/api/arena/state"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                if user:
                    _uid = str(user.get("id", ""))
                    with LOCK:
                        _p = PLAYERS.get(_uid)
                        if _p:
                            _p["ts"] = time.time()
                self._reply(200, json.dumps(arena_state(user), ensure_ascii=False).encode("utf-8"))

            elif self.path.startswith("/api/arena/bet"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                try:
                    stake = int(data.get("stake") or 0)
                except Exception:
                    stake = 0
                if stake < ARENA_MIN or stake > ARENA_MAX:
                    self._reply(200, b'{"ok": false, "error": "range"}')
                    return
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    if int(me.get("stars", 0) or 0) < stake:
                        self._reply(200, b'{"ok": false, "error": "stars"}')
                        return
                    r = ARENA.get("round")
                    if r and r["phase"] != "countdown":
                        self._reply(200, b'{"ok": false, "error": "closed"}')
                        return
                    if r and any(pl["uid"] == uid for pl in r["players"]):
                        self._reply(200, b'{"ok": false, "error": "already"}')
                        return
                    if r and len(r["players"]) >= ARENA_MAXP:
                        self._reply(200, b'{"ok": false, "error": "full"}')
                        return
                    me["stars"] = int(me.get("stars", 0) or 0) - stake
                    me["ts"] = time.time()
                    save_players()
                    stars = me["stars"]
                    if not r:
                        r = arena_round_new()
                        ARENA["round"] = r
                    qprog(uid, "arena", 1)
                    r["players"].append({"uid": uid, "name": display_name(user),
                                         "avatar": me.get("avatar") or "snow", "lvl": player_level(me), "stake": stake})
                self._reply(200, json.dumps({"ok": True, "stars": stars}).encode("utf-8"))

            elif self.path.startswith("/api/arena/cancel"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                with LOCK:
                    r = ARENA.get("round")
                    if not r or r["phase"] != "countdown":
                        self._reply(200, b'{"ok": false, "error": "closed"}')
                        return
                    pl = next((x for x in r["players"] if x["uid"] == uid), None)
                    if not pl:
                        self._reply(200, b'{"ok": false, "error": "nobet"}')
                        return
                    r["players"].remove(pl)
                    me = PLAYERS.get(uid)
                    if me:
                        me["stars"] = int(me.get("stars", 0) or 0) + pl["stake"]
                        save_players()
                    if not r["players"]:
                        ARENA["round"] = None
                self._reply(200, b'{"ok": true}')

            elif self.path.startswith("/api/case/open"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                tier = str(data.get("tier") or "basic")
                price = CASE_PRICES.get(tier)
                if not price:
                    self._reply(200, b'{"ok": false, "error": "tier"}')
                    return
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    if int(me.get("stars", 0) or 0) < price:
                        self._reply(200, b'{"ok": false, "error": "stars"}')
                        return
                    me["stars"] = int(me.get("stars", 0) or 0) - price
                    win = _case_roll(tier)
                    if win:
                        me["stars"] = int(me.get("stars", 0) or 0) + win
                    me["ts"] = time.time()
                    save_players()
                    stars = me["stars"]
                qprog(uid, "case", 1)
                lp_event(uid, "caseWin", win)
                if win >= 500:
                    try:
                        notify_admin(f"📦 Кейс {tier}: {esc(display_name(user))} — джекпот {win} ⭐ (взнос {price} ⭐)")
                    except Exception:
                        pass
                self._reply(200, json.dumps({"ok": True, "win": win, "stars": stars}).encode("utf-8"))
            elif self.path.startswith("/api/quests"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                with LOCK:
                    st = _quests_today(uid)
                    me = PLAYERS.get(uid)
                    stars = int(me.get("stars", 0) or 0) if me else None
                    out = {"ok": True, "qs": st["qs"], "bonus": st.get("bonus", False), "stars": stars}
                self._reply(200, json.dumps(out, ensure_ascii=False).encode("utf-8"))
            elif self.path.startswith("/api/dice"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    try:
                        bet = int(data.get("bet", 0) or 0)
                    except Exception:
                        bet = 0
                    if bet < DICE_MIN or bet > DICE_MAX:
                        self._reply(200, b'{"ok": false, "error": "bet"}')
                        return
                    if int(me.get("stars", 0) or 0) < bet:
                        self._reply(200, b'{"ok": false, "error": "stars"}')
                        return
                    me["stars"] = int(me.get("stars", 0) or 0) - bet
                    me["ts"] = time.time()
                    while True:
                        mine = random.randint(1, 6) + random.randint(1, 6)
                        bots = random.randint(1, 6) + random.randint(1, 6)
                        if mine != bots:
                            break
                    if mine > bots:
                        win = int(bet * DICE_PAYOUT)
                        me["stars"] = int(me.get("stars", 0) or 0) + win
                        res = "win"
                        qprog(uid, "dice", 1)
                    else:
                        win = 0
                        res = "lose"
                    save_players()
                    stars = me["stars"]
                self._reply(200, json.dumps({"ok": True, "you": mine, "bot": bots,
                                             "result": res, "win": win, "stars": stars},
                                            ensure_ascii=False).encode("utf-8"))
            elif self.path.startswith("/api/topup"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                try:
                    n = int(data.get("stars") or 0)
                except Exception:
                    n = 0
                if n < TOPUP_MIN or n > TOPUP_MAX:
                    self._reply(200, b'{"ok": false, "error": "range"}')
                    return
                try:
                    link = bot.create_invoice_link(
                        provider_token="",
                        title=f"Пополнение {n} ⭐",
                        description=f"{n} звёзд для Mishka App",
                        payload=f"topup_{n}",
                        currency="XTR",
                        prices=[LabeledPrice(label=f"{n} ⭐", amount=n)],
                    )
                    self._reply(200, json.dumps({"ok": True, "invoice": link}).encode("utf-8"))
                except Exception as e:
                    print("topup error:", e)
                    self._reply(200, b'{"ok": false}')

            elif self.path.startswith("/api/crash/state"):
                user = validate_init_data(data.get("initData", ""))
                if user:
                    _uid = str(user.get("id", ""))
                    with LOCK:
                        _p = PLAYERS.get(_uid)
                        if _p:
                            _p["ts"] = time.time()
                ms = int(time.time() * 1000)
                cur, _start = cr_anchor(ms)
                with LOCK:
                    for k in [k for k in CRASH_BETS if k < cur]:
                        CRASH_BETS.pop(k, None)
                self._reply(200, json.dumps(cr_state_response(user, ms), ensure_ascii=False).encode("utf-8"))

            elif self.path.startswith("/api/crash/bet"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                ms = int(time.time() * 1000)
                idx, ph, t, left, _prev = cr_phase(ms)
                if ph != "bet":
                    self._reply(200, b'{"ok": false, "error": "closed"}')
                    return
                if left < 300:
                    self._reply(200, b'{"ok": false, "error": "closed"}')
                    return
                try:
                    amt = int(data.get("amount") or 0)
                except Exception:
                    amt = 0
                if amt < CRASH_MIN_AMT or amt > CRASH_MAX_AMT:
                    self._reply(200, b'{"ok": false, "error": "range"}')
                    return
                auto = data.get("auto")
                if auto is not None:
                    try:
                        auto = round(max(1.10, min(CRASH_AUTO_MAX, float(auto))), 2)
                    except Exception:
                        auto = None
                with LOCK:
                    me = PLAYERS.get(uid)
                    if not me:
                        self._reply(200, b'{"ok": false, "error": "nouser"}')
                        return
                    if int(me.get("stars", 0) or 0) < amt:
                        self._reply(200, b'{"ok": false, "error": "stars"}')
                        return
                    rd = CRASH_BETS.setdefault(idx, {})
                    if uid in rd:
                        self._reply(200, b'{"ok": false, "error": "already"}')
                        return
                    me["stars"] = int(me.get("stars", 0) or 0) - amt
                    rd[uid] = {"name": display_name(user), "amt": amt, "auto": auto, "cash": None}
                    qprog(uid, "crash", 1)
                    save_players()
                    stars = me["stars"]
                self._reply(200, json.dumps({"ok": True, "stars": stars}).encode("utf-8"))

            elif self.path.startswith("/api/crash/cashout"):
                user = validate_init_data(data.get("initData", ""))
                if not user:
                    self._reply(401, b'{"ok": false, "error": "auth"}')
                    return
                uid = str(user.get("id", ""))
                ms = int(time.time() * 1000)
                idx, ph, t, left, _prev = cr_phase(ms)
                try:
                    ridx = int(data.get("idx") or 0)
                except Exception:
                    ridx = idx
                if ph != "fly" or ridx != idx:
                    self._reply(200, b'{"ok": false, "error": "closed"}')
                    return
                m = cr_mult_at(ms)
                with LOCK:
                    rd = CRASH_BETS.get(idx)
                    b = rd.get(uid) if rd else None
                    me = PLAYERS.get(uid)
                    if not b or b.get("cash") is not None or not me:
                        self._reply(200, b'{"ok": false, "error": "nobet"}')
                        return
                    mx = m
                    win = int(b["amt"] * mx)
                    me["stars"] = int(me.get("stars", 0) or 0) + win
                    me["ts"] = time.time()
                    b["cash"] = mx
                    save_players()
                    if mx >= 2:
                        lp_event(uid, "crashCash", mx)
                        qprog(uid, "crashx2", 1)
                    stars = me["stars"]
                self._reply(200, json.dumps({"ok": True, "win": win, "mult": mx,
                                             "stars": stars}).encode("utf-8"))

            elif self.path.startswith("/api/lolpop"):
                user = validate_init_data(data.get("initData", ""))
                self._reply(200, json.dumps(lp_state_payload(user), ensure_ascii=False).encode("utf-8"))

            else:
                self._reply(404, b'{"ok": false}')
        except Exception as e:
            print("POST error:", e)
            traceback.print_exc()
            try:
                self._reply(500, b'{"ok": false}')
            except Exception:
                pass

    def log_message(self, *args):
        pass


def run_api():
    ports = []
    try:
        env_port = int(os.environ.get("PORT", 0) or 0)
        if env_port:
            ports.append(env_port)
    except Exception:
        pass
    ports += [8080, 5000, 80]
    for port in ports:
        try:
            ThreadingHTTPServer(("0.0.0.0", port), ApiHandler).serve_forever()
        except Exception as e:
            print("API port", port, "failed:", e)


@bot.message_handler(commands=['start'])
def cmd_start(message):
    ensure_season()
    uid = str(message.from_user.id)
    uname = (message.from_user.username or "").lstrip("@")

    # Обновляем имя пользователя в базе
    with LOCK:
        p = PLAYERS.get(uid)
        if p is not None and uname and p.get("username") != uname:
            p["username"] = uname
            save_players()

        changed = False
        for r in REQUESTS:
            if r.get("uid") == uid and uname and r.get("username") != uname:
                r["username"] = uname
                changed = True
        if changed:
            save_json(REQUESTS_FILE, REQUESTS)

    # Обработка реферальной ссылки
    ref = ""
    try:
        parts = message.text.split(maxsplit=1)
        if len(parts) > 1:
            ref = str(parts[1]).strip()
    except Exception:
        ref = ""

    if ref and ref.isdigit() and ref != uid:
        with LOCK:
            _inv = PLAYERS.get(ref)
        if _inv:
            grant_to(ref, "stars", 10)
            try:
                bot.send_message(
                    int(ref),
                    f"🤝 По твоей ссылке зашёл новый игрок {esc(display_name(message.from_user))}! Начислено +10 ⭐"
                )
            except Exception:
                pass

    # Кнопка
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton(
        "🎮 Открыть игру",
        url=f"https://t.me/{BOT_USERNAME}/{APP_SHORT_NAME}"
    ))

    bot.send_message(
        message.chat.id,
        "Привет! Играй в игру по кнопке ниже 👇\nДля пополнения нажми ⭐ в самой игре",
        reply_markup=markup
    )


# ===== MISHKA UPGRADES · КЕЙСЫ =====
import random

CASE_PRICES = {"basic": 25, "rare": 100, "legend": 500}
CASE_PRIZE_TABLE = {
    "basic": [(0.72, 0), (0.16, 5), (0.07, 10), (0.03, 25), (0.012, 50), (0.004, 100), (0.0025, 250), (0.0015, 500)],
    "rare": [(0.74, 0), (0.14, 25), (0.06, 50), (0.025, 100), (0.012, 250), (0.005, 500), (0.0025, 1000), (0.0005, 2500)],
    "legend": [(0.76, 0), (0.13, 100), (0.055, 250), (0.025, 500), (0.012, 1000), (0.005, 2000), (0.002, 5000), (0.0005, 15000)],
}


def _case_roll(tier):
    r = random.random()
    acc = 0.0
    for w, v in CASE_PRIZE_TABLE[tier]:
        acc += w
        if r <= acc:
            return v
    return 0
# ===== /MISHKA UPGRADES · КЕЙСЫ =====

# ===== MISHKA UPGRADES · ВОЛНА 2 (ЕЖЕДНЕВНЫЕ ЗАДАНИЯ) =====
QUESTS_FILE = "/data/quests.json"
QUEST_POOL = [
    ("run3",    "Сделай 3 забега в раннере",       "run",     3,   3),
    ("run400",  "Набери 400 очков за один забег",  "runbest", 400, 4),
    ("crash3",  "Сделай 3 ставки в краше",         "crash",   3,   3),
    ("crashx2", "Забери x2.00 или выше в краше",   "crashx2", 1,   4),
    ("mines2",  "Забери выигрыш в минах 2 раза",   "mines",   2,   4),
    ("case1",   "Вскрой 1 кейс",                   "case",    1,   3),
    ("arena1",  "Сыграй раунд в арене",            "arena",   1,   3),
    ("dice1",   "Выиграй дуэль в костях",          "dice",    1,   4),
]
QUEST_BONUS = 3
QUESTS_MEM = {}


def _quests_today(uid):
    day = time.strftime("%Y-%m-%d")
    st = QUESTS_MEM.get(uid)
    if st and st.get("day") == day:
        return st
    saved = load_json(QUESTS_FILE, {})
    st = saved.get(uid)
    if st and st.get("day") == day:
        QUESTS_MEM[uid] = st
        return st
    seed = int(hashlib.md5((day + "|" + uid).encode("utf-8")).hexdigest()[:8], 16)
    rnd = random.Random(seed)
    picks = rnd.sample(QUEST_POOL, 3)
    st = {"day": day,
          "qs": [{"id": q[0], "txt": q[1], "kind": q[2], "goal": q[3],
                  "rew": q[4], "prog": 0, "done": False} for q in picks],
          "bonus": False}
    QUESTS_MEM[uid] = st
    return st


def _quests_save(uid, st):
    try:
        saved = load_json(QUESTS_FILE, {})
        saved[uid] = st
        save_json(QUESTS_FILE, saved)
    except Exception:
        pass


def qprog(uid, kind, val=1, mode="inc"):
    try:
        lp_qprog(uid, kind, val)
    except Exception:
        pass
    try:
        uid = str(uid)
        st = _quests_today(uid)
        changed = False
        for q in st["qs"]:
            if q["done"] or q["kind"] != kind:
                continue
            newv = q["prog"] + val if mode == "inc" else max(q["prog"], int(val))
            if newv > q["prog"]:
                q["prog"] = newv
                changed = True
            if q["prog"] >= q["goal"]:
                q["done"] = True
                changed = True
                p = PLAYERS.get(uid)
                if p:
                    p["stars"] = int(p.get("stars", 0) or 0) + q["rew"]
                    p["ts"] = time.time()
        if changed:
            if all(q["done"] for q in st["qs"]) and not st.get("bonus"):
                st["bonus"] = True
                p = PLAYERS.get(uid)
                if p:
                    p["stars"] = int(p.get("stars", 0) or 0) + QUEST_BONUS
            _quests_save(uid, st)
            save_players()
    except Exception as e:
        print("quest error:", e)
# ===== /MISHKA UPGRADES · ВОЛНА 2 =====

DICE_MIN = 1
DICE_MAX = 100
DICE_PAYOUT = 1.75

# ===== MISHKA UPGRADES · РОЗЫГРЫШ NFT LOLPOP =====
LP_QUAL_START = 1796773200   # 09.12 00:00 МСК — окно квалификации
LP_START_TS = 1797205200     # 14.12 00:00 МСК — старт охоты
LP_END_TS = 1797810000       # 21.12 00:00 МСК — розыгрыш
LP_QUAL_NEED = 50
LP_FILE = "/data/lolpop.json"
LP_LOCK = threading.RLock()
LP = {"d": {}, "winner": None, "loaded": False}

# цепочки дней: [вид, цель, описание]
LP_CHAIN = [
    [("runScore", 600, "Забег 600+ очков"), ("crashCash", 3, "Кэшаут в краше x3.00+"), ("minesWin", 8, "Победа в минах (8+ мин)"), ("caseOpen", 2, "Вскрыть 2 кейса")],
    [("runScore", 700, "Забег 700+ очков"), ("crashBet", 3, "Сделать 3 ставки в краше"), ("minesWin", 1, "Победа в минах"), ("diceWin", 1, "Победа в костях")],
    [("runScore", 700, "Забег 700+ очков"), ("arenaPlay", 2, "2 участия в арене"), ("crashCash", 4, "Кэшаут в краше x4.00+"), ("caseWin", 50, "Кейс с выигрышем 50+ ⭐")],
    [("runScore", 800, "Забег 800+ очков"), ("arenaWin", 1, "Победа в арене"), ("minesWin", 10, "Победа в минах (10+ мин)"), ("diceWin", 2, "2 победы в костях")],
    [("runScore", 800, "Забег 800+ очков"), ("crashCash", 5, "Кэшаут в краше x5.00+"), ("minesWin", 1, "Победа в минах"), ("caseOpen", 3, "Вскрыть 3 кейса")],
    [("runScore", 900, "Забег 900+ очков"), ("crashCash", 4, "Кэшаут в краше x4.00+"), ("arenaWin", 1, "Победа в арене"), ("diceWin", 1, "Победа в костях")],
    [("runScore", 900, "Забег 900+ очков"), ("minesWin", 12, "Победа в минах (12+ мин)"), ("crashCash", 3, "Кэшаут в краше x3.00+"), ("caseWin", 100, "Кейс с выигрышем 100+ ⭐")],
]
LP_CHAIN_TICKETS = [2, 2, 2, 3, 3, 3, 3]
LP_MS_INFO = [("all7", "Железная воля", 3), ("arena3", "Король арены", 2),
              ("cash5", "Снайпер", 2), ("mines15", "Сапёр-легенда", 2),
              ("runs25", "Марафонец", 2)]


def lp_load():
    if LP["loaded"]:
        return
    j = load_json(LP_FILE, {})
    LP["d"] = j.get("d", {}) if isinstance(j, dict) else {}
    LP["winner"] = j.get("winner")
    LP["loaded"] = True


def lp_save():
    save_json(LP_FILE, {"d": LP["d"], "winner": LP["winner"]})


def lp_user(uid):
    lp_load()
    return LP["d"].setdefault(str(uid), {"qual": 0, "tickets": 0, "days": {}, "ms": {},
                                         "dayBest": {}, "runSum": 0, "cnt": {}, "qualDay": {}})


def lp_day():
    now = time.time()
    if now < LP_START_TS:
        return -1
    d = int((now - LP_START_TS) // 86400)
    return d if d <= 6 else 7


LP_QMAP = {"run": "crashBet", "crash": "crashBet", "case": "caseOpen",
           "arena": "arenaPlay", "dice": "diceWin"}


def lp_qprog(uid, kind, val):
    try:
        if kind == "runbest":
            return
        k = LP_QMAP.get(kind)
        if k:
            lp_event(uid, k, None)
    except Exception as e:
        print("lp qprog error:", e)


def lp_milestones(uid, u):
    ms = u["ms"]
    for mid, _nm, rew in LP_MS_INFO:
        if ms.get(mid):
            continue
        ok = False
        try:
            if mid == "all7":
                ok = all((u["days"].get(str(i), {}).get("paid")) for i in range(7))
            elif mid == "arena3":
                ok = u["cnt"].get("arenaWin", 0) >= 3
            elif mid == "cash5":
                ok = u["cnt"].get("cash3", 0) >= 5
            elif mid == "mines15":
                ok = u["cnt"].get("mines15", 0) >= 1
            elif mid == "runs25":
                ok = u["cnt"].get("run", 0) >= 25
        except Exception:
            ok = False
        if ok:
            ms[mid] = 1
            u["tickets"] = u.get("tickets", 0) + rew
            try:
                bot.send_message(int(uid), f"🎟 Мильстоун розыгрыша LolPop: +{rew} билет!")
            except Exception:
                pass


def lp_event(uid, kind, val):
    try:
        uid = str(uid)
        now = time.time()
        with LP_LOCK:
            u = lp_user(uid)
            u["ts"] = now
            # — квалификация (до старта события) —
            if now < LP_START_TS:
                qd = u["qualDay"].setdefault(time.strftime("%Y-%m-%d"), {})
                added = False
                if kind == "runScore" and (val or 0) >= 600 and qd.get("run", 0) < 3:
                    qd["run"] = qd.get("run", 0) + 1
                    u["qual"] = u.get("qual", 0) + 5
                    added = True
                elif kind == "crashCash" and (val or 0) >= 3.0 and qd.get("cash", 0) < 2:
                    qd["cash"] = qd.get("cash", 0) + 1
                    u["qual"] = u.get("qual", 0) + 5
                    added = True
                elif kind == "minesWin" and (val or 0) >= 8:
                    u["qual"] = u.get("qual", 0) + 5
                    added = True
                elif kind == "arenaWin" and qd.get("arena", 0) < 1:
                    qd["arena"] = 1
                    u["qual"] = u.get("qual", 0) + 10
                    added = True
                if added:
                    lp_save()
                return
            if now >= LP_END_TS:
                return
            day = lp_day()
            c = u["cnt"]
            c[kind] = c.get(kind, 0) + 1
            if kind == "crashCash" and (val or 0) >= 3.0:
                c["cash3"] = c.get("cash3", 0) + 1
            if kind == "minesWin" and (val or 0) >= 15:
                c["mines15"] = c.get("mines15", 0) + 1
            if kind == "runScore" and (val or 0) > 0:
                dkey = str(day)
                prev = u["dayBest"].get(dkey, 0)
                if (val or 0) > prev:
                    u["dayBest"][dkey] = val
                    u["runSum"] = u.get("runSum", 0) + (val - prev)
                if (val or 0) >= 25:
                    c["run"] = c.get("run", 0) + 1
            # — цепочка дня —
            if 0 <= day <= 6:
                dd = u["days"].setdefault(str(day), {})
                for ti, t in enumerate(LP_CHAIN[day]):
                    tk, need = t[0], t[1]
                    if tk != kind:
                        continue
                    if tk in ("runScore", "crashCash", "minesWin"):
                        if (val or 0) >= need:
                            dd[str(ti)] = 1
                    else:
                        dd["c_" + tk] = dd.get("c_" + tk, 0) + 1
                        if dd["c_" + tk] >= need:
                            dd[str(ti)] = 1
                if all(dd.get(str(i)) for i in range(4)) and not dd.get("paid"):
                    dd["paid"] = 1
                    u["tickets"] = u.get("tickets", 0) + LP_CHAIN_TICKETS[day]
                    try:
                        bot.send_message(int(uid), f"🎟 Дневная цепочка (день {day + 1}) выполнена! +{LP_CHAIN_TICKETS[day]} билет в розыгрыше NFT LolPop!")
                    except Exception:
                        pass
            lp_milestones(uid, u)
            lp_save()
    except Exception as e:
        print("lp event error:", e)


def lp_state_payload(user):
    lp_load()
    now = time.time()
    uid = str(user.get("id", "")) if user else ""
    u = lp_user(uid) if uid else None
    day = lp_day()
    chain_now = None
    if u and 0 <= day <= 6:
        dd = u["days"].get(str(day), {})
        chain_now = []
        for ti, t in enumerate(LP_CHAIN[day]):
            if t[0] in ("runScore", "crashCash", "minesWin"):
                done = bool(dd.get(str(ti)))
            else:
                done = dd.get("c_" + t[0], 0) >= t[1]
            chain_now.append({"txt": t[2], "done": done})
    top = []
    for kid, ud in LP["d"].items():
        t = int(ud.get("tickets", 0) or 0)
        if t > 0:
            p = PLAYERS.get(kid) or {}
            top.append({"name": "@" + (p.get("username") or p.get("name") or "игрок"), "tickets": t})
    top.sort(key=lambda x: -x["tickets"])
    out = {"ok": True, "now": int(now), "start": LP_START_TS, "end": LP_END_TS,
           "qualNeed": LP_QUAL_NEED, "day": day, "winner": LP["winner"], "top": top[:10]}
    if u:
        ms_done = {m[0]: bool(u["ms"].get(m[0])) for m in LP_MS_INFO}
        out["me"] = {"qual": int(u.get("qual", 0)), "tickets": int(u.get("tickets", 0)),
                     "chain": chain_now, "ms": ms_done, "msInfo": LP_MS_INFO}
    return out


def lp_draw():
    with LP_LOCK:
        if LP["winner"]:
            return
        lp_load()
        pool = [(kid, int(ud.get("tickets", 0) or 0)) for kid, ud in LP["d"].items()
                if int(ud.get("tickets", 0) or 0) > 0]
        if not pool:
            LP["winner"] = {"name": "—", "note": "не было участников"}
            lp_save()
            notify_admin("Розыгрыш LolPop: участников с билетами не нашлось.")
            return
        total = sum(t for _, t in pool)
        idx, _s = cr_anchor(LP_END_TS * 1000)
        h = hashlib.sha256(f"lolpop:{idx}".encode()).hexdigest()
        point = int(h[:12], 16) % total
        acc = 0
        win_uid = pool[0][0]
        for kid, t in pool:
            acc += t
            if point < acc:
                win_uid = kid
                break
        p = PLAYERS.get(win_uid) or {}
        LP["winner"] = {"uid": win_uid,
                        "name": "@" + (p.get("username") or p.get("name") or "игрок"),
                        "idx": idx, "total": total, "pool": [[k, t] for k, t in pool]}
        lp_save()
        srt = sorted(pool, key=lambda x: -x[1])
        if len(srt) > 1:
            grant_to(srt[1][0], "gift", "tg100")
        if len(srt) > 2:
            grant_to(srt[2][0], "gift", "tg50")
        try:
            bot.send_message(ADMIN_ID,
                             f"🏆 РОЗЫГРЫШ NFT LOLPOP ЗАВЕРШЁН!\n\nПобедитель: {LP['winner']['name']} (ID {win_uid})\n"
                             f"Билетов в розыгрыше: {total}\nРаунд краша для проверки: {idx}\n"
                             f"👉 Передай победителю NFT LolPop вручную!\n"
                             f"🥈 2-е место получил «Мишка XL», 🥉 3-е — «Ёлочку».")
        except Exception:
            pass
        try:
            bot.send_message(int(win_uid),
                             "🏆🏆🏆 ПОБЕДА! Ты выиграл NFT LolPop в розыгрыше Mishka App!\nАдмин свяжется с тобой и отправит подарок. Поздравляем! 🎉")
        except Exception:
            pass


@bot.message_handler(commands=['nftdraw'])
def cmd_nftdraw(message):
    if message.from_user.id != ADMIN_ID:
        return
    lp_draw()
    w = LP.get("winner") or {}
    bot.send_message(message.chat.id, f"Розыгрыш выполнен. Победитель: {w.get('name')} ({w.get('total', 0)} билетов, раунд {w.get('idx')})")


@bot.message_handler(commands=['nftstat'])
def cmd_nftstat(message):
    if message.from_user.id != ADMIN_ID:
        return
    lp_load()
    lines = []
    for kid, ud in LP["d"].items():
        if int(ud.get("tickets", 0) or 0) > 0:
            p = PLAYERS.get(kid) or {}
            lines.append(f"{'@' + p.get('username', 'игрок')}: {ud.get('tickets', 0)} 🎟 (квал. {ud.get('qual', 0)})")
    bot.send_message(message.chat.id, "🎟 Охота за LolPop:\n" + ("\n".join(lines) if lines else "пока пусто"))


def lp_loop():
    while True:
        try:
            if time.time() >= LP_END_TS and not LP["winner"]:
                lp_draw()
        except Exception as e:
            print("lp loop error:", e)
        time.sleep(15)
# ===== /MISHKA UPGRADES · РОЗЫГРЫШ NFT LOLPOP =====


def run_bot():
    bot.infinity_polling(timeout=25, long_polling_timeout=25)


if __name__ == "__main__":
    load_all()
    ensure_season()
    threading.Thread(target=crash_auto_loop, daemon=True).start()
    threading.Thread(target=arena_loop, daemon=True).start()
    threading.Thread(target=run_api, daemon=True).start()
    threading.Thread(target=lp_loop, daemon=True).start()
    run_bot()
